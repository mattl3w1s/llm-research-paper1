"""Tiny random models for causal instrumentation smoke tests."""
from __future__ import annotations

import json
from pathlib import Path

import torch
from transformers import AutoTokenizer, LlamaConfig, LlamaForCausalLM


def load_cached_tokenizer():
    """Reuse pinned Qwen tokenizer from local cache only (no download)."""
    pins = json.loads(Path("models.lock.json").read_text())
    pin = pins["qwen"]
    return AutoTokenizer.from_pretrained(
        pin["repo"], revision=pin["revision"], local_files_only=True
    )


def build_tiny_pair(seed: int = 0, device: str = "cpu"):
    """Two tiny LLaMA-like models with different widths; offline tokenizer."""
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

    return tokenizer, make(32, 4, 1), make(48, 4, 2)
