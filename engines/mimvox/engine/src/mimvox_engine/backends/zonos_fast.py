"""Faster ZONOS3-Mini decoding: the model's own weights and sampling rules over fixed-size buffers. The published loop
finds each token's experts in Python and waits for the GPU several times per frame; here a frame is one pass, replayed
as a CUDA graph on NVIDIA and AMD cards."""

import sys

import torch
import torch.nn.functional as F

# Rows of text and speech the attention layers look back over; each step uses the smallest that holds them.
BUCKETS = (256, 512, 1024, 2048)
# The layer output the model's published style directions are added to ("attnres_source" 19).
STYLE_SOURCE = 19


def _rms(x, weight=None, eps=1e-5):
    return F.rms_norm(x, (x.shape[-1],), weight=weight, eps=eps)


class Decoder:
    def __init__(self, model):
        self.model, self.lm, self.c = model, model.lm, model.config.lm
        c, w = self.c, self.lm.multi_output.weight
        self.device, self.dtype = w.device, w.dtype
        self.n = c["n_codebooks"]
        self.gdn_layers = [i for i in range(c["n_layers"]) if (i + 1) % c["gdn_period"] != 0]
        self.kv_layers = [i for i in range(c["n_layers"]) if i not in self.gdn_layers]
        hd, inner = c["gdn_head_dim"], c["gdn_heads"] * c["gdn_head_dim"]
        new = {"device": self.device, "dtype": self.dtype}
        shape = (len(self.kv_layers), BUCKETS[-1], c["n_kv_heads"], c["head_dim"])
        self.k, self.v = torch.zeros(shape, **new), torch.zeros(shape, **new)
        self.state = torch.zeros(len(self.gdn_layers), c["gdn_heads"], hd, hd, device=self.device)
        self.conv = torch.zeros(len(self.gdn_layers), 3 * inner, c["gdn_kernel"] - 1, **new)
        self.ids = torch.zeros(self.n + 1, dtype=torch.long, device=self.device)
        self.pos = torch.zeros(1, dtype=torch.long, device=self.device)
        self.ar = torch.arange(BUCKETS[-1], device=self.device)
        self.logits = torch.zeros(self.n, self.lm.audio_vocab, device=self.device)
        half = c["head_dim"] // 2
        self.freq = c["rope_theta"] ** (-torch.arange(0, half, device=self.device).float() / half)
        self.style = torch.zeros(c["dim"], **new)
        self.recent = torch.full((self.model.config.generation["repetition_window"], self.n), -1, device=self.device)
        self.draw = torch.zeros(self.n, 1, device=self.device)
        self.heat, self.top_p, self.penalty = (torch.ones((), device=self.device) for _ in range(3))
        self.repeated, self.top_k = 0, 1
        bad = torch.arange(self.lm.audio_vocab, device=self.device)
        self.bad = (bad >= c["codebook_size"]) & (bad != c["eoa_id"])
        self.graphs = {}

    # ---- one frame -------------------------------------------------------------------------------------------------

    def _rope(self, x):
        angle = self.pos.float() * self.freq
        a, b = x.float().reshape(*x.shape[:-1], -1, 2).unbind(-1)
        cos, sin = angle.cos(), angle.sin()
        return torch.stack((a * cos - b * sin, a * sin + b * cos), -1).flatten(-2).to(x.dtype)

    def _mix(self, bank, query):
        eps = self.c["norm_eps"]
        score = (_rms(bank, eps=eps) * query).sum(-1, dtype=torch.float32)
        return (bank * score.softmax(0).to(bank.dtype).unsqueeze(-1)).sum(0)

    def _attention(self, x, at, layer, size):
        c, a = self.c, self.lm.layers[layer].attention
        nh, nkv, hd = c["n_heads"], c["n_kv_heads"], c["head_dim"]
        q = _rms(F.linear(x, a.wq.weight).view(nh, hd), eps=1e-6) * a.temp.abs().view(nh, 1)
        k, v = F.linear(x, a.wkv.weight.reshape(2 * nkv * hd, -1)).view(2, nkv, hd).unbind(0)
        self.k[at].index_copy_(0, self.pos, self._rope(_rms(k, eps=1e-6))[None])
        self.v[at].index_copy_(0, self.pos, v[None])
        keys = self.k[at, :size].transpose(0, 1).repeat_interleave(nh // nkv, 0)
        values = self.v[at, :size].transpose(0, 1).repeat_interleave(nh // nkv, 0)
        seen = (self.ar[:size] <= self.pos).view(1, 1, size)
        out = F.scaled_dot_product_attention(self._rope(q)[:, None], keys, values, attn_mask=seen, scale=hd**-0.5)
        gate = F.linear(x, a.gater.weight).sigmoid()
        return F.linear((out[:, 0] * gate[:, None]).reshape(-1), a.wo.weight)

    def _gdn(self, x, at, layer):
        c, a = self.c, self.lm.layers[layer].attention
        heads, hd = c["gdn_heads"], c["gdn_head_dim"]
        inner = heads * hd
        qkv, z, decay, b = F.linear(x, a.in_proj.weight).split((3 * inner, inner, heads, heads), -1)
        seq = torch.cat((self.conv[at], qkv[:, None]), -1)
        mixed = F.silu((seq * a.conv.weight.squeeze(1)).sum(-1))
        self.conv[at].copy_(seq[:, 1:])
        q, k, v = mixed.view(3, heads, hd).float().unbind(0)
        q = q * torch.rsqrt(q.square().sum(-1, keepdim=True) + 1e-6)
        k = k * torch.rsqrt(k.square().sum(-1, keepdim=True) + 1e-6)
        gain = (-a.A_log.float().exp() * F.softplus(decay.float() + a.dt_bias.float())).exp()
        state = self.state[at] * gain[:, None, None]
        delta = (v - torch.bmm(k[:, None], state)[:, 0]) * b.float().sigmoid()[:, None]
        state = state + k[:, :, None] * delta[:, None]
        self.state[at].copy_(state)
        out = torch.bmm((q * hd**-0.5)[:, None], state)[:, 0].to(x.dtype)
        gated = _rms(out, a.out_weight).float() * F.silu(z.view(heads, hd).float())
        return F.linear(gated.to(x.dtype).reshape(-1), a.wo.weight)

    def _feed_forward(self, x, layer):
        c, f = self.c, self.lm.layers[layer].feed_forward
        if layer == 0:
            gate, up = F.linear(x, f.w_in.weight.reshape(2 * c["ffn_hidden"], -1)).chunk(2, -1)
            return F.linear(gate * F.silu(up), f.w_out.weight)
        logits = F.linear(_rms(x, f.router.rmsnorm_eda.weight, c["norm_eps"]), f.router.router_linear.weight).float()
        chosen = torch.topk(logits - f.router.balancing_biases.float(), c["moe_topk"]).indices
        share = logits.index_select(0, chosen).softmax(-1)
        latent = F.linear(x, f.latent_down.weight)
        gate, up = torch.matmul(f.experts.gate_up_proj.index_select(0, chosen), latent).chunk(2, -1)
        out = torch.bmm(f.experts.down_proj.index_select(0, chosen), (F.silu(gate) * up)[..., None])[..., 0]
        return F.linear((out.float() * share[:, None]).to(x.dtype).sum(0), f.latent_up.weight)

    def _step(self, size):
        c, lm = self.c, self.lm
        eps, queries = c["norm_eps"], lm.block_attnres_queries
        x = sum(e.weight.index_select(0, self.ids[i : i + 1])[0] for i, e in enumerate(lm.multi_embedder.embedders))
        sources = [_rms(x, eps=eps)]
        kv = gdn = 0
        for layer, block in enumerate(lm.layers):
            x = _rms(self._mix(torch.stack(sources), queries[2 * layer]), block.attention_norm.weight, eps)
            if layer in self.gdn_layers:
                sources.append(self._gdn(x, gdn, layer))
                gdn += 1
            else:
                sources.append(self._attention(x, kv, layer, size))
                kv += 1
            if len(sources) - 1 == STYLE_SOURCE:
                sources[-1] = sources[-1] + self.style
            x = _rms(self._mix(torch.stack(sources), queries[2 * layer + 1]), block.ffn_norm.weight, eps)
            sources.append(self._feed_forward(x, layer))
        x = _rms(self._mix(torch.stack(sources), queries[-1]), lm.out_norm.weight, eps)
        cap = c["loss_softcap"]
        out = F.linear(x, lm.multi_output.weight).view(self.n, lm.audio_vocab)
        self.logits.copy_(cap * torch.tanh(out / cap))

    def _sample(self):
        """The model's rules (repetition penalty, temperature, top-k, top-p) without a trip to the processor."""
        logits = self.logits.masked_fill(self.bad, float("-inf"))
        size = self.c["codebook_size"]
        recent = self.recent[:, : self.repeated].T
        seen = torch.zeros(self.repeated, logits.shape[1] + 1, device=self.device)
        spare = torch.full_like(recent, logits.shape[1])
        seen.scatter_(1, torch.where((recent >= 0) & (recent < size), recent, spare), 1.0)
        part = logits[: self.repeated]
        cut = torch.where(part > 0, part / self.penalty, part * self.penalty)
        logits = torch.cat((torch.where(seen[:, :-1] > 0, cut, part), logits[self.repeated :]))
        best, ids = torch.topk(logits / self.heat, self.top_k, dim=-1)
        probs = best.softmax(-1)
        probs = probs.masked_fill(probs.cumsum(-1) - probs > self.top_p, 0.0)
        total = probs.cumsum(-1)
        pick = (total <= self.draw * total[:, -1:]).sum(-1, keepdim=True)
        pick = torch.minimum(pick, (probs > 0).sum(-1, keepdim=True) - 1)
        self.ids[: self.n].copy_(ids.gather(1, pick)[:, 0])

    def _frame(self, size):
        self._step(size)
        self._sample()

    def frame(self, pos):
        """The frame after the one in ``ids``, which goes to row ``pos``."""
        self.pos.fill_(pos)
        size = next(b for b in BUCKETS if b > pos)
        if self.device.type != "cuda":
            self._frame(size)
            return
        if size not in self.graphs:
            kept = [(x, x.clone()) for x in (self.state, self.conv, self.ids)]
            stream = torch.cuda.Stream()
            stream.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(stream):
                for _ in range(2):
                    self._frame(size)
            torch.cuda.current_stream().wait_stream(stream)
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph):
                self._frame(size)
            self.graphs[size] = graph
            for x, old in kept:
                x.copy_(old)
        self.graphs[size].replay()

    # ---- one take --------------------------------------------------------------------------------------------------

    def _prefill(self, cond, cache):
        logits = self.lm(
            cond.rows,
            cache,
            speaker_rows=cond.speaker_rows(),
            condition_rows=cond.condition_rows(),
            logits_to_keep=1,
        )
        self.logits.copy_(logits[-1].float())
        for at, layer in enumerate(self.kv_layers):
            k, v = cache.kv[layer]
            self.k[at, : len(k)], self.v[at, : len(v)] = k, v
        for at, layer in enumerate(self.gdn_layers):
            self.state[at].copy_(cache.gdn_state[layer][0])
            self.conv[at].copy_(cache.conv_state[layer])

    @torch.no_grad()
    def generate_rows(self, cond, cache, *, sampling, seed, max_new_frames):
        """What the model's ``generate_rows`` returns: the rows, and the frame where the speech ends."""
        c, at = self.c, len(cond.rows)
        repeated, top_k = sampling.repetition_codebooks, sampling.topk
        if (repeated, top_k) != (self.repeated, self.top_k):
            self.repeated, self.top_k, self.graphs = repeated, top_k, {}
        self.heat.fill_(sampling.temperature)
        self.top_p.fill_(sampling.top_p)
        self.penalty.fill_(sampling.repetition_penalty)
        self.recent.fill_(-1)
        self.ids[self.n] = c["text_vocab"]
        source = torch.Generator(device=self.device).manual_seed(int(seed))
        self._prefill(cond, cache)
        rows, end, left = [], None, None
        self.draw.uniform_(generator=source)
        self._sample()
        while True:
            # In one step, torch 2.11 on Metal hands the int32 bytes to the next copy of ``ids``.
            row = self.ids.to("cpu").to(torch.int32)
            rows.append(row)
            stops = [i for i, code in enumerate(row[: self.n].tolist()) if code == c["eoa_id"]]
            if end is None and stops:
                end, left = max(0, len(rows) - 1 - max(stops)), self.n + 1
            if left is not None:
                left -= 1
            if left == 0 or len(rows) >= max_new_frames or at + len(rows) >= BUCKETS[-1]:
                return rows, end
            self.recent[(len(rows) - 1) % len(self.recent)].copy_(self.ids[: self.n])
            self.draw.uniform_(generator=source)
            self.frame(at + len(rows) - 1)


def speed_up(model):
    """``model.generate`` with its frames from a ``Decoder``; what that cannot run takes the model's own loop."""
    cache = sys.modules[type(model).__module__].Zonos3MiniCache
    decoder, own = Decoder(model), model.generate_rows

    def generate_rows(cond, twin=None, *, cfg_scale=1.0, sampling, seed, max_new_frames):
        prefix = bool((cond.rows[-1, : decoder.n] != model.config.lm["audio_pad_id"]).any())
        if twin is not None or not prefix or sampling.min_p > 0 or len(cond.rows) + 64 > BUCKETS[-1]:
            return own(cond, twin, cfg_scale=cfg_scale, sampling=sampling, seed=seed, max_new_frames=max_new_frames)
        return decoder.generate_rows(cond, cache(), sampling=sampling, seed=seed, max_new_frames=max_new_frames)

    model.generate_rows = generate_rows
    return decoder
