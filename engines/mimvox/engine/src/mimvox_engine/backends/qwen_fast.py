"""Faster Qwen3-TTS decoding: the same model and sampling over static KV caches, one CUDA-graph replay per frame (16
codes, 80 ms of sound). The library runs a nested ``generate`` for every frame: 1.2 s for a second of speech on an RTX
4070, against 0.27 s here."""

from types import SimpleNamespace

import torch
import torch.nn.functional as F

# Prompt + speech frames. Each step attends over the smallest bucket that holds the frames so far.
BUCKETS = (256, 512, 768, 1024, 1536, 2048)
MAX_LEN = BUCKETS[-1]


class Unsupported(Exception):
    """The fast path cannot run this request: use the library's ``generate``."""


def _rotate_half(x):
    half = x.shape[-1] // 2
    return torch.cat((-x[..., half:], x[..., :half]), dim=-1)


class Stack:
    """The layers of one of the model's two transformers over a static KV cache."""

    def __init__(self, model, max_len):
        self.model = model
        cfg, p = model.config, next(model.parameters())
        self.heads, self.kv, self.hd = cfg.num_attention_heads, cfg.num_key_value_heads, cfg.head_dim
        self.k = torch.zeros(cfg.num_hidden_layers, 1, self.kv, max_len, self.hd, device=p.device, dtype=p.dtype)
        self.v = torch.zeros_like(self.k)
        self.ar = torch.arange(max_len, device=p.device)
        freqs = 1.0 / cfg.rope_theta ** (torch.arange(0, self.hd, 2, device=p.device).float() / self.hd)
        angles = torch.outer(self.ar.float(), freqs).repeat(1, 2)
        self.cos, self.sin = angles.cos().to(p.dtype), angles.sin().to(p.dtype)

    def step(self, h, pos, n):
        """``h`` (1, T, D) at the positions ``pos`` (T,), attending over the first ``n``."""
        t, repeat = h.shape[1], self.heads // self.kv
        cos, sin = self.cos[pos][None, None], self.sin[pos][None, None]
        keep = (self.ar[:n][None] <= pos[:, None])[None, None]
        for i, layer in enumerate(self.model.layers):
            attn = layer.self_attn
            x = layer.input_layernorm(h)
            q = attn.q_norm(attn.q_proj(x).view(1, t, self.heads, self.hd)).transpose(1, 2)
            k = attn.k_norm(attn.k_proj(x).view(1, t, self.kv, self.hd)).transpose(1, 2)
            v = attn.v_proj(x).view(1, t, self.kv, self.hd).transpose(1, 2)
            self.k[i].index_copy_(2, pos, k * cos + _rotate_half(k) * sin)
            self.v[i].index_copy_(2, pos, v)
            out = F.scaled_dot_product_attention(
                q * cos + _rotate_half(q) * sin,
                self.k[i][:, :, :n].repeat_interleave(repeat, 1),
                self.v[i][:, :, :n].repeat_interleave(repeat, 1),
                attn_mask=keep,
            )
            h = h + attn.o_proj(out.transpose(1, 2).reshape(1, t, -1))
            h = h + layer.mlp(layer.post_attention_layernorm(h))
        return self.model.norm(h)


def _sample(logits, temperature, top_k):
    value, index = torch.topk(logits / temperature, top_k)
    noise = -torch.log(-torch.log(torch.rand_like(value).clamp(1e-20, 1 - 1e-7)))
    return index.gather(-1, (value + noise).argmax(-1, keepdim=True))[..., 0]


class Decoder:
    def __init__(self, talker):
        cfg, p = talker.config, next(talker.parameters())
        self.talker, self.sub = talker, talker.code_predictor
        self.groups, self.eos = cfg.num_code_groups, cfg.codec_eos_token_id
        self.main = Stack(talker.model, MAX_LEN)
        self.inner = Stack(self.sub.model, self.groups + 1)
        self.graphed = p.device.type == "cuda"
        self.hidden = torch.zeros(1, 1, cfg.hidden_size, device=p.device, dtype=p.dtype)
        self.text = torch.zeros_like(self.hidden)
        self.logits = torch.zeros(1, cfg.vocab_size, device=p.device)
        self.seen = torch.zeros(1, cfg.vocab_size, dtype=torch.bool, device=p.device)
        self.pos = torch.zeros(1, dtype=torch.long, device=p.device)
        self.temperature = torch.ones(1, device=p.device)
        self.no_end = torch.zeros(1, dtype=torch.bool, device=p.device)
        self.end = torch.zeros_like(self.seen)
        self.end[0, self.eos] = True
        # The last 1024 of the vocabulary are control codes; only the end of the speech may come out.
        self.banned = torch.zeros_like(self.seen)
        self.banned[0, cfg.vocab_size - 1024 :] = True
        self.banned[0, self.eos] = False
        self.how, self.graphs, self.pool = None, {}, None

    def _frame(self, n):
        penalty, top_k, sub_temperature, sub_top_k = self.how
        again = torch.where(self.logits < 0, self.logits * penalty, self.logits / penalty)
        logits = torch.where(self.seen, again, self.logits)
        logits = logits.masked_fill(self.banned | (self.end & self.no_end), float("-inf"))
        code = _sample(logits, self.temperature, top_k)
        self.seen.scatter_(1, code[:, None], True)
        sub, inner, size = self.sub, self.inner, self.groups + 1
        embed = self.talker.get_input_embeddings()(code[:, None])
        codes, total = [code], embed
        h = inner.step(sub.small_to_mtp_projection(torch.cat((self.hidden, embed), 1)), inner.ar[:2], size)
        for i in range(self.groups - 1):
            if i:
                h = inner.step(sub.small_to_mtp_projection(embed), inner.ar[i + 1 : i + 2], size)
            code = _sample(sub.lm_head[i](h[:, -1]).float(), sub_temperature, sub_top_k)
            embed = sub.get_input_embeddings()[i](code[:, None])
            codes.append(code)
            total = total + embed
        out = self.main.step(total + self.text, self.pos, n)
        self.hidden.copy_(out)
        self.logits.copy_(self.talker.codec_head(out)[:, -1].float())
        return torch.stack(codes, 1)

    def _capture(self, n):
        state = (self.hidden, self.logits, self.seen)
        before = [x.clone() for x in state]
        stream = torch.cuda.Stream()
        stream.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(stream):
            for _ in range(2):
                self._frame(n)
        torch.cuda.current_stream().wait_stream(stream)
        graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph, pool=self.pool):
            codes = self._frame(n)
        self.pool = self.pool or graph.pool()
        for x, was in zip(state, before, strict=True):
            x.copy_(was)
        self.graphs[n] = graph, codes

    def _next(self, n):
        if not self.graphed:
            return self._frame(n)
        if n not in self.graphs:
            self._capture(n)
        graph, codes = self.graphs[n]
        graph.replay()
        return codes.clone()

    @torch.inference_mode()
    def generate(
        self,
        inputs_embeds,
        trailing_text_hidden,
        tts_pad_embed,
        max_new_tokens,
        temperature,
        top_k,
        repetition_penalty,
        subtalker_temperature,
        subtalker_top_k,
        do_sample=True,
        subtalker_dosample=True,
        top_p=1.0,
        subtalker_top_p=1.0,
        **_kw,
    ):
        t = inputs_embeds.shape[1]
        room = MAX_LEN - t
        if inputs_embeds.shape[0] != 1 or room <= 0:
            raise Unsupported(f"a prompt of {tuple(inputs_embeds.shape)}")
        if not do_sample or not subtalker_dosample or top_p < 1 or subtalker_top_p < 1:
            raise Unsupported("another kind of sampling")
        how = repetition_penalty, top_k, subtalker_temperature, subtalker_top_k
        if self.how != how:
            self.how, self.graphs, self.pool = how, {}, None
        self.temperature.fill_(temperature)
        out = self.main.step(inputs_embeds, self.main.ar[:t], next(b for b in BUCKETS if b >= t))[:, -1:]
        self.hidden.copy_(out)
        self.logits.copy_(self.talker.codec_head(out)[:, -1].float())
        self.seen.zero_()
        frames = []
        for i in range(min(room, max_new_tokens)):
            self.no_end.fill_(i < 2)
            self.pos.fill_(t + i)
            self.text.copy_(trailing_text_hidden[:, i : i + 1] if i < trailing_text_hidden.shape[1] else tts_pad_embed)
            codes = self._next(next(b for b in BUCKETS if b > t + i))
            if int(codes[0, 0]) == self.eos:
                return frames
            frames.append(codes)
        if max_new_tokens > room:
            raise Unsupported(f"more than {room} frames")
        return frames


def install(talker):
    """Gives ``talker`` a faster ``generate`` that returns what ``Qwen3TTSForConditionalGeneration`` reads."""
    decoder, library = Decoder(talker), talker.generate

    def generate(**kw):
        try:
            frames = decoder.generate(**kw)
        except Unsupported:
            return library(**kw)
        # The caller drops the last hidden state and looks for the end code in what is left.
        empty = (torch.zeros(1, 1, 1, device=decoder.pos.device),)
        return SimpleNamespace(hidden_states=[(empty, None), *((empty, codes) for codes in frames)])

    talker.generate = generate
