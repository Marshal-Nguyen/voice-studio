"""Faster dots.tts decoding for its one-round model. Every patch of speech (0.16 s) starts from the same round with no
guidance, so what its three transformers computed for earlier patches stays valid: a patch is one pass over fixed-size
caches, replayed as a CUDA graph on NVIDIA and AMD cards. The library starts over from the first patch each time."""

import torch
import torch.nn.functional as F

SIZES = (256, 512, 1024, 2048, 4096)
# The library's defaults: how sure the model is that the text has ended, and how much it follows the speaker.
STOP, SPEAKER = 0.8, 1.5


class _Packed(torch.nn.Module):
    """A linear layer in 8 bits for the processor. The few largest inputs stay in full precision and every row has its
    own scale: rounded together with them, the rest was lost and the language model ended a sentence after 0.2 s.
    torch's other 8-bit kernel (``_weight_int8pack_mm``) keeps inputs exact, but ran 10 to 48 times slower on AVX2."""

    EXACT = 16

    def __init__(self, linear):
        super().__init__()
        weight = linear.weight.detach().float()
        self.bias = None if linear.bias is None else linear.bias.detach().float()
        self.scale = weight.abs().amax(1).clamp(min=1e-8) / 127
        self.columns = (weight / self.scale[:, None]).round().to(torch.int8).T.contiguous()
        whole = torch.nn.Linear(weight.shape[1], weight.shape[0], bias=False)
        whole.weight = torch.nn.Parameter(weight, requires_grad=False)
        kind = {torch.nn.Linear: torch.ao.quantization.per_channel_dynamic_qconfig}
        self.small = torch.ao.quantization.quantize_dynamic(torch.nn.Sequential(whole), kind)[0]

    def forward(self, x):
        largest = x.abs().amax(0).topk(self.EXACT).indices
        exact = x[:, largest] @ (self.columns[largest].float() * self.scale)
        rest = x.index_fill(1, largest, 0.0)
        size = rest.abs().amax(1, keepdim=True).clamp(min=1e-8)
        out = torch.add(exact, self.small(rest / size) * size)
        return out if self.bias is None else out + self.bias


class _Snake(torch.nn.Module):
    """The vocoder's activation without its spare copies."""

    def __init__(self, snake):
        super().__init__()
        alpha, beta = snake.alpha.detach(), snake.beta.detach()
        if snake.alpha_logscale:
            alpha, beta = alpha.exp(), beta.exp()
        self.alpha, self.part = alpha[:, None], 1 / (beta[:, None] + snake.no_div_by_zero)

    def forward(self, x):
        return (x * self.alpha).sin_().square_().mul_(self.part).add_(x)


def _upsample(layer):
    def forward(x):
        x = F.conv_transpose1d(x, layer.filter * layer.ratio, stride=layer.stride, groups=x.shape[1])
        return x[..., : layer.stride - layer.kernel_size]

    return forward


def shrink(model):
    """For the processor, which reads all the weights for every patch."""
    core = model.core
    if "fbgemm" in torch.backends.quantized.supported_engines:
        torch.backends.quantized.engine = "fbgemm"
        for layers in (core.llm.model.layers, core.velocity_field_predictor.blocks, core.patch_encoder.encoder.layers):
            for part in list(layers.modules()):
                for name, child in list(part.named_children()):
                    if isinstance(child, torch.nn.Linear) and name.isidentifier():
                        setattr(part, name, _Packed(child))
    core.float()
    for part in model.vocoder.decoder.modules():
        kind = type(part).__name__
        if kind == "Activation1d" and type(part.act).__name__ == "SnakeBeta":
            part.act = _Snake(part.act)
        elif kind == "UpSample1d" and part.causal and not part.fixed_filter:
            part.forward = _upsample(part)


class _Cache:
    def __init__(self, layers, heads, width, like, theta):
        self.k = torch.zeros(layers, heads, SIZES[-1], width, device=like.device, dtype=like.dtype)
        self.v = torch.zeros_like(self.k)
        self.freq = theta and theta ** (-torch.arange(0, width, 2, device=like.device).float() / width)
        self.slots = torch.arange(SIZES[-1], device=like.device)

    def turn(self, at):
        if self.freq is None:
            return None
        angle = at.float()[:, None] * self.freq
        angle = torch.cat((angle, angle), -1)
        return angle.cos(), angle.sin()

    def attend(self, layer, q, k, v, at, turn, seen):
        """``q`` [groups, heads per group, rows, width]; ``k``, ``v`` [groups, rows, width]; ``seen`` [rows, slots]."""
        size, (groups, shared, rows, width) = seen.shape[1], q.shape
        self.k[layer].index_copy_(1, at, _turn(k, turn))
        self.v[layer].index_copy_(1, at, v)
        out = F.scaled_dot_product_attention(
            _turn(q, turn).reshape(groups, shared * rows, width),
            self.k[layer, :, :size],
            self.v[layer, :, :size],
            attn_mask=seen.repeat(shared, 1)[None],
        )
        return out.view(groups * shared, rows, width).transpose(0, 1).reshape(rows, -1)


def _turn(x, turn):
    if turn is None:
        return x
    cos, sin = turn
    a, b = x.chunk(2, -1)
    return (x * cos + torch.cat((-b, a), -1) * sin).to(x.dtype)


class Decoder:
    def __init__(self, model):
        self.model, self.core = model, model.core
        core = self.core
        p = core.hidden_proj.weight
        self.device, self.dtype = p.device, p.dtype
        self.llm, llm = core.llm.model, core.llm.config
        self.heads, self.groups = llm.num_attention_heads, llm.num_key_value_heads
        self.frames, self.unit = core.latent_patch_size, core.latent_patch_size + 1
        flow, encoder = core.velocity_field_predictor, core.patch_encoder
        theta = (getattr(llm, "rope_parameters", None) or {}).get("rope_theta") or llm.rope_theta
        self.words = _Cache(len(self.llm.layers), self.groups, llm.hidden_size // self.heads, p, theta)
        self.flow = self._cache(flow.blocks, p)
        self.sound = self._cache(encoder.encoder.layers, p)
        new = {"device": self.device, "dtype": self.dtype}
        self.mods = torch.zeros(len(flow.blocks) * 6 + 2, core.fm_hidden_size, **new)
        self.hidden = torch.zeros(1, llm.hidden_size, **new)
        self.past = torch.zeros(self.unit, core.fm_hidden_size, **new)
        self.tail = torch.zeros(1, core.latent_dim, encoder.ds_proj.left_padding, **new)
        self.noise = torch.zeros(self.frames, core.latent_dim, **new)
        self.patch = torch.zeros_like(self.noise)
        self.stop = torch.zeros((), device=self.device)
        self.at = torch.zeros(3, dtype=torch.long, device=self.device)
        self.move = self.at.new_tensor([1, self.unit, encoder.out_ds_rate])
        # ``io_helper`` copies these from the processor each time, which a graph cannot record.
        zero = torch.zeros(core.latent_dim)
        self.mean = core.io_helper.denormalize(zero).to(self.device).float()
        self.spread = core.io_helper.denormalize(zero + 1).to(self.device).float() - self.mean
        self.graphs = {}

    @staticmethod
    def _cache(layers, like):
        attn = layers[0].attn
        theta = attn.rotary._theta if attn.rotary_bias else None
        return _Cache(len(layers), attn.num_heads, attn.head_dim, like, theta)

    # ---- the three transformers ------------------------------------------------------------------------------------

    def _llm(self, x, at, size):
        cache, rows = self.words, len(x)
        turn, seen = cache.turn(at), cache.slots[:size] <= at[:, None]
        for i, layer in enumerate(self.llm.layers):
            h, a = layer.input_layernorm(x), layer.self_attn
            q = a.q_proj(h).view(rows, self.groups, self.heads // self.groups, -1).permute(1, 2, 0, 3)
            k, v = (proj(h).view(rows, self.groups, -1).transpose(0, 1) for proj in (a.k_proj, a.v_proj))
            x = x + a.o_proj(cache.attend(i, q, k, v, at, turn, seen))
            x = x + layer.mlp(layer.post_attention_layernorm(x))
        return self.llm.norm(x)

    def _own(self, cache, i, a, h, at, turn, seen):
        q, k, v = (proj(h).view(len(h), a.num_heads, -1).transpose(0, 1) for proj in (a.q_proj, a.k_proj, a.v_proj))
        return a.o_proj(cache.attend(i, a.q_norm(q)[:, None], a.k_norm(k), v, at, turn, seen))

    def _flow(self, x, at, seen):
        flow, cache = self.core.velocity_field_predictor, self.flow
        turn, x = cache.turn(at), flow.input_layer(x)
        for i, block in enumerate(flow.blocks):
            move, scale, gate, move2, scale2, gate2 = self.mods[6 * i : 6 * i + 6]
            h = (block.norm1(x.float()) * (1 + scale) + move).to(x.dtype)
            x = x + gate * self._own(cache, i, block.attn, h, at, turn, seen)
            h = (block.norm2(x.float()) * (1 + scale2) + move2).to(x.dtype)
            x = x + gate2 * block.ffn(h)
        move, scale = self.mods[-2:]
        return flow.output_layer.linear((flow.output_layer.norm(x.float()) * (1 + scale) + move).to(x.dtype))

    def _encode(self, latents, at, size):
        """The language model's view of ``latents`` [frames, width], which follow ``tail``."""
        encoder, cache = self.core.patch_encoder, self.sound
        raw = torch.cat((self.tail, latents.T[None]), -1)
        self.tail.copy_(raw[..., -self.tail.shape[-1] :])
        x = encoder.in_proj(F.conv1d(raw, encoder.ds_proj.weight, encoder.ds_proj.bias, encoder.ds_proj.stride)[0].T)
        turn, seen = cache.turn(at), cache.slots[:size] <= at[:, None]
        for i, layer in enumerate(encoder.encoder.layers):
            x = x + self._own(cache, i, layer.attn, layer.attn_norm(x), at, turn, seen)
            x = x + layer.ffn(layer.ffn_norm(x))
        return encoder.out_proj(x.reshape(len(latents) // self.frames, -1))

    # ---- one patch -------------------------------------------------------------------------------------------------

    def _frame(self, sizes):
        core, unit = self.core, self.unit
        word, flow, sound = self.at
        hidden = core.hidden_proj(self.hidden)
        x = torch.cat((self.past, hidden, core.coordinate_proj(self.noise)))
        at = flow + self.flow.slots[: 2 * unit]
        # Finished frames look back only; the new ones also see each other.
        last = torch.cat((at[:unit], at[-1:].expand(unit)))
        patch = self.noise + self._flow(x, at, self.flow.slots[: sizes[1]] <= last[:, None])[-self.frames :]
        self.past.copy_(torch.cat((hidden, core.latent_proj(patch))))
        latents = (patch * self.spread + self.mean).to(self.dtype)
        self.patch.copy_(latents)
        step = core.patch_encoder.out_ds_rate
        hidden = self._llm(self._encode(latents, sound + self.sound.slots[:step], sizes[2]), word[None], sizes[0])
        self.hidden.copy_(hidden)
        self.stop.copy_(core.eos_proj(hidden).float().softmax(-1)[0, 1])
        self.at += self.move

    def frame(self, at):
        ends = (at[0] + 1, at[1] + 2 * self.unit, at[2] + self.core.patch_encoder.out_ds_rate)
        sizes = tuple(next(s for s in SIZES if s >= end) for end in ends)
        if self.device.type != "cuda":
            self._frame(ends)
            return
        if sizes not in self.graphs:
            kept = [(x, x.clone()) for x in (self.hidden, self.past, self.tail, self.at)]
            stream = torch.cuda.Stream()
            stream.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(stream):
                for _ in range(2):
                    self._frame(sizes)
                    for x, old in kept:
                        x.copy_(old)
            torch.cuda.current_stream().wait_stream(stream)
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph):
                self._frame(sizes)
            self.graphs[sizes] = graph
            for x, old in kept:
                x.copy_(old)
        self.graphs[sizes].replay()

    # ---- one take --------------------------------------------------------------------------------------------------

    @torch.no_grad()
    def voice(self, audio, quiet=True):
        """What the model keeps of a recording [1, samples]: its speaker and its sound, in whole patches."""
        model, size = self.model, self.frames * self.model.hop_size
        # The model says the last patch again. Silence there, not a word, keeps the first sound of the new text.
        audio = F.pad(audio, (0, -audio.shape[1] % size + size * quiet))
        speaker = model.xvector_extractor(audio[None])
        sound = model._get_vocoder_inference().extract_latents(audio[None].to(self.device))
        return speaker.to(self.device, self.dtype), sound

    @torch.no_grad()
    def latents(self, ids, voice, most):
        """The text ``ids`` as the vocoder's input [1, frames, width], at most ``most`` patches of it."""
        core, unit = self.core, self.unit
        speaker, sound = voice
        flow = core.velocity_field_predictor
        start = flow.time_embedder
        mood = start.mlp(start.timestep_embedding(torch.zeros(1), start.frequency_embedding_size).to(self.hidden))
        mood = mood + core.xvec_proj(speaker * SPEAKER)
        layers = [block.adaLN_modulation for block in flow.blocks] + [flow.output_layer.adaLN_modulation]
        self.mods.copy_(torch.cat([layer(mood)[0] for layer in layers]).view(len(self.mods), -1))
        known = core.io_helper.sample_from_latent(sound)[0, : -self.frames]
        patches = ((known - self.mean) / self.spread).to(self.dtype).view(-1, self.frames, core.latent_dim)
        count, step = len(patches), core.patch_encoder.out_ds_rate

        self.tail.zero_()
        heard = self._encode(known.to(self.dtype), self.sound.slots[: count * step], count * step)
        x = torch.cat((self.llm.embed_tokens(ids).to(self.dtype), heard))
        hidden = self._llm(x, self.words.slots[: len(x)], len(x))
        units = torch.cat((core.hidden_proj(hidden[len(ids) - 1 : -1])[:, None], core.latent_proj(patches)), 1)
        done = (count - 1) * unit
        slots = self.flow.slots[:done]
        self._flow(units[:-1].flatten(0, 1), slots, slots <= slots[:, None])
        self.past.copy_(units[-1])
        self.hidden.copy_(hidden[-1:])

        at = [len(x), done, count * step]
        self.at.copy_(self.at.new_tensor(at))
        room = min(SIZES[-1] - at[0], (SIZES[-1] - at[1]) // unit - 1, (SIZES[-1] - at[2]) // step)
        out, last = [], False
        while len(out) < min(most, room):
            self.noise.normal_()
            self.frame(at)
            out.append(self.patch.clone())
            at = [at[0] + 1, at[1] + unit, at[2] + step]
            if last:
                break
            last = float(self.stop) > STOP
        return torch.cat(out)[None]

    @torch.no_grad()
    def speak(self, ids, voice, most):
        sound = self.latents(ids, voice, most)
        return self.model._get_vocoder_inference().decode_latents(sound)[0, 0].float().cpu()
