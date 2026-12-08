"""NeoMind rotary, causal, grouped-query attention primitives."""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F


def apply_rope(q, k, seq_len=None, rope_theta=10000.0, rope_scaling=None, position_offset=0):
    """Apply RoPE to (B,H,T,D) tensors, supporting cached position offsets."""
    if q.ndim != 4 or k.ndim != 4:
        raise ValueError("q and k must be rank-four tensors")
    if q.shape[0] != k.shape[0] or q.shape[2:] != k.shape[2:]:
        raise ValueError("q and k must match in batch, sequence, and head dimensions")
    if q.device != k.device or q.shape[-1] % 2:
        raise ValueError("q and k must share a device and use an even head dimension")
    if rope_theta <= 0 or position_offset < 0:
        raise ValueError("rope_theta must be positive and position_offset non-negative")
    _, _, tokens, dim = q.shape
    if seq_len is not None and int(seq_len) != tokens:
        raise ValueError("seq_len must equal the sequence dimension")

    idx = torch.arange(0, dim, 2, device=q.device, dtype=torch.float32)
    inv_freq = 1.0 / (float(rope_theta) ** (idx / dim))
    if rope_scaling is not None:
        if "factor" in rope_scaling:
            factor = torch.as_tensor(rope_scaling["factor"], device=q.device, dtype=torch.float32)
        elif "short_factor" in rope_scaling and "long_factor" in rope_scaling:
            threshold = int(rope_scaling.get("original_max_position_embeddings", tokens))
            factors = rope_scaling["long_factor"] if position_offset + tokens > threshold else rope_scaling["short_factor"]
            factor = torch.as_tensor(factors, device=q.device, dtype=torch.float32)
        else:
            raise ValueError("rope_scaling requires factor or short_factor/long_factor")
        if torch.any(factor <= 0):
            raise ValueError("RoPE scaling factors must be positive")
        if factor.ndim == 0:
            inv_freq = inv_freq / factor
        elif factor.numel() == dim // 2:
            inv_freq = inv_freq / factor.reshape(-1)
        else:
            raise ValueError("RoPE scaling factor must be scalar or have dim // 2 elements")

    positions = torch.arange(position_offset, position_offset + tokens, device=q.device, dtype=torch.float32)
    angles = torch.outer(positions, inv_freq)
    cos = angles.cos().to(q.dtype)[None, None, :, :]
    sin = angles.sin().to(q.dtype)[None, None, :, :]

    def rotate(t):
        even, odd = t[..., 0::2], t[..., 1::2]
        return torch.stack((even * cos - odd * sin, even * sin + odd * cos), dim=-1).flatten(-2)

    return rotate(q), rotate(k)


def _expand_kv_heads(q, k, v):
    if k.shape[1] != v.shape[1] or q.shape[1] % k.shape[1]:
        raise ValueError("query heads must be divisible by matching key/value heads")
    if q.shape[1] != k.shape[1]:
        repeats = q.shape[1] // k.shape[1]
        k = k.repeat_interleave(repeats, dim=1)
        v = v.repeat_interleave(repeats, dim=1)
    return k, v


def _causal_allowed(q, key_length, past_length, window_size, mask):
    query_len = q.shape[2]
    q_pos = past_length + torch.arange(query_len, device=q.device)
    k_pos = torch.arange(key_length, device=q.device)
    allowed = k_pos[None, :] <= q_pos[:, None]
    if window_size is not None:
        if window_size <= 0:
            raise ValueError("window_size must be positive")
        allowed &= k_pos[None, :] > q_pos[:, None] - window_size
    allowed = allowed[None, None, :, :]
    if mask is not None:
        if mask.ndim == 2:
            mask = mask[:, None, None, :]
        elif mask.ndim == 3:
            mask = mask[:, None, :, :]
        allowed = allowed & (mask if mask.dtype == torch.bool else mask != 0)
    return allowed


def sliding_window_attention(q, k, v, window_size, past_length=0, mask=None, dropout_p=0.0, training=False):
    """Causal local attention; past_length is the number of cached positions."""
    if q.ndim != 4 or k.ndim != 4 or v.ndim != 4 or k.shape != v.shape:
        raise ValueError("q, k, and v must be compatible rank-four tensors")
    if q.shape[0] != k.shape[0] or q.shape[-1] != k.shape[-1]:
        raise ValueError("query, key, and value shapes are incompatible")
    k, v = _expand_kv_heads(q, k, v)
    allowed = _causal_allowed(q, k.shape[2], past_length, window_size, mask)
    scores = torch.matmul(q, k.transpose(-2, -1)) / math.sqrt(q.shape[-1])
    scores = scores.masked_fill(~allowed, torch.finfo(scores.dtype).min)
    probs = F.dropout(F.softmax(scores, dim=-1), p=dropout_p, training=training)
    return torch.matmul(probs, v)


class NeoMindAttention(nn.Module):
    """Causal MHA/GQA with rotary positions and optional sliding-window restriction."""
    def __init__(self, config):
        super().__init__()
        self.num_heads = int(config.num_attention_heads)
        self.num_kv_heads = int(getattr(config, "num_key_value_heads", self.num_heads))
        hidden = int(config.hidden_size)
        if self.num_heads <= 0 or self.num_kv_heads <= 0 or hidden % self.num_heads:
            raise ValueError("invalid hidden size or attention head count")
        if self.num_heads % self.num_kv_heads:
            raise ValueError("query heads must be divisible by key/value heads")
        self.head_dim = hidden // self.num_heads
        if self.head_dim % 2:
            raise ValueError("RoPE requires an even head dimension")
        self.scale = self.head_dim ** -0.5
        self.window_size = getattr(config, "sliding_window", None)
        self.q_proj = nn.Linear(hidden, hidden)
        self.k_proj = nn.Linear(hidden, self.num_kv_heads * self.head_dim)
        self.v_proj = nn.Linear(hidden, self.num_kv_heads * self.head_dim)
        self.out_proj = nn.Linear(hidden, hidden)
        self.attn_dropout = nn.Dropout(float(getattr(config, "attention_dropout", 0.0)))
        self.resid_dropout = nn.Dropout(float(getattr(config, "resid_pdrop", 0.0)))
        self.rope_theta = float(getattr(config, "rope_theta", 10000.0))
        self.rope_scaling = getattr(config, "rope_scaling", None)

    def forward(self, x, mask=None, past_kv=None):
        if x.ndim != 3:
            raise ValueError("x must have shape (batch, sequence, hidden_size)")
        batch, tokens, channels = x.shape
        past_length = 0
        if past_kv is not None:
            if not isinstance(past_kv, (tuple, list)) or len(past_kv) != 2:
                raise ValueError("past_kv must be a key/value pair")
            past_k, past_v = past_kv
            if past_k.ndim != 4 or past_v.shape != past_k.shape:
                raise ValueError("cached key/value tensors have invalid shapes")
            if (past_k.shape[0], past_k.shape[1], past_k.shape[3]) != (batch, self.num_kv_heads, self.head_dim):
                raise ValueError("cached key/value tensors do not match this layer")
            if past_k.device != x.device or past_v.device != x.device:
                raise ValueError("cached key/value tensors must be on the input device")
            past_length = past_k.shape[2]

        q = self.q_proj(x).view(batch, tokens, self.num_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(batch, tokens, self.num_kv_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(batch, tokens, self.num_kv_heads, self.head_dim).transpose(1, 2)
        q, k = apply_rope(q, k, seq_len=tokens, rope_theta=self.rope_theta,
                          rope_scaling=self.rope_scaling, position_offset=past_length)
        if past_kv is not None:
            k, v = torch.cat((past_k, k), dim=2), torch.cat((past_v, v), dim=2)

        expanded_k, expanded_v = _expand_kv_heads(q, k, v)
        allowed = _causal_allowed(q, expanded_k.shape[2], past_length, self.window_size, mask)
        scores = torch.matmul(q, expanded_k.transpose(-2, -1)) * self.scale
        scores = scores.masked_fill(~allowed, torch.finfo(scores.dtype).min)
        probs = self.attn_dropout(F.softmax(scores, dim=-1))
        context = torch.matmul(probs, expanded_v)
        output = context.transpose(1, 2).contiguous().view(batch, tokens, channels)
        return self.resid_dropout(self.out_proj(output)), (k, v)
