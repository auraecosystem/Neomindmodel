import unittest
from types import SimpleNamespace
import torch
from computation import NeoMindAttention, apply_rope, sliding_window_attention


class AttentionTests(unittest.TestCase):
    def config(self, window=3):
        return SimpleNamespace(hidden_size=32, num_attention_heads=4, num_key_value_heads=2,
            sliding_window=window, attention_dropout=0.0, resid_pdrop=0.0,
            rope_theta=10000.0, rope_scaling=None)

    def test_rope_shapes_and_cached_offset(self):
        q, k = torch.randn(1, 4, 3, 8), torch.randn(1, 2, 3, 8)
        qr, kr = apply_rope(q, k, seq_len=3)
        self.assertEqual(qr.shape, q.shape)
        self.assertEqual(kr.shape, k.shape)
        later, _ = apply_rope(q[:, :, :1], k[:, :, :1], position_offset=4)
        self.assertFalse(torch.allclose(qr[:, :, :1], later))

    def test_rope_rejects_odd_dimension(self):
        x = torch.randn(1, 2, 3, 7)
        with self.assertRaises(ValueError):
            apply_rope(x, x)

    def test_local_attention_is_causal_and_windowed(self):
        q = torch.ones(1, 1, 4, 2)
        k = torch.ones(1, 1, 4, 2)
        v = torch.arange(4.0).view(1, 1, 4, 1).expand(-1, -1, -1, 2)
        out = sliding_window_attention(q, k, v, 2)
        self.assertTrue(torch.allclose(out[0, 0, :, 0], torch.tensor([0.0, 0.5, 1.5, 2.5])))

    def test_gqa_expands_kv_heads(self):
        out = sliding_window_attention(torch.randn(1, 4, 3, 8),
            torch.randn(1, 2, 3, 8), torch.randn(1, 2, 3, 8), 3)
        self.assertEqual(out.shape, (1, 4, 3, 8))

    def test_attention_forward_cache_and_gradients(self):
        layer = NeoMindAttention(self.config())
        x = torch.randn(2, 4, 32, requires_grad=True)
        out, cache = layer(x)
        self.assertEqual(out.shape, x.shape)
        self.assertEqual(cache[0].shape, (2, 2, 4, 8))
        out.square().mean().backward()
        self.assertTrue(torch.isfinite(x.grad).all())
        next_out, next_cache = layer(torch.randn(2, 1, 32), past_kv=cache)
        self.assertEqual(next_out.shape, (2, 1, 32))
        self.assertEqual(next_cache[0].shape, (2, 2, 5, 8))

    def test_full_attention_is_causal(self):
        layer = NeoMindAttention(self.config(window=None)).eval()
        x = torch.randn(1, 4, 32)
        original, _ = layer(x)
        changed = x.clone()
        changed[:, 3] += 100
        modified, _ = layer(changed)
        self.assertTrue(torch.allclose(original[:, :3], modified[:, :3], atol=1e-5))

    def test_invalid_heads_fail_fast(self):
        cfg = self.config()
        cfg.num_attention_heads = 3
        with self.assertRaises(ValueError):
            NeoMindAttention(cfg)


if ( __name__ == "__main__" ):
    unittest.main()
