"""Three tiny random models for transitivity smoke (no downloads)."""
from __future__ import annotations

import torch
from transformers import LlamaConfig, LlamaForCausalLM

from platonic_swarm.causal.synthetic import load_cached_tokenizer


def build_tiny_triple(seed: int = 0, device: str = "cpu"):
    """A/B/C tiny LLaMA-like models with distinct hidden widths."""
    tokenizer = load_cached_tokenizer()
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    vocab = len(tokenizer)

    def make(hidden, layers, seed_offset):
        torch.manual_seed(seed + seed_offset)
        cfg = LlamaConfig(
            vocab_size=vocab,
            hidden_size=hidden,
            intermediate_size=max(32, hidden * 2),
            num_hidden_layers=layers,
            num_attention_heads=max(1, hidden // 8),
            num_key_value_heads=max(1, hidden // 8),
            max_position_embeddings=256,
            rms_norm_eps=1e-5,
            use_cache=False,
        )
        return LlamaForCausalLM(cfg).to(device).eval()

    # Distinct widths exercise rectangular A→B, B→C, A→C maps.
    return tokenizer, make(32, 4, 1), make(48, 4, 2), make(40, 4, 3)
