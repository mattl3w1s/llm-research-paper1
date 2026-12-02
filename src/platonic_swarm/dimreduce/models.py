"""Single-model load/release for 003b (003a pattern; never dual-resident)."""
from __future__ import annotations

import gc
import json
from pathlib import Path


def load_pinned(alias: str, device: str):
    """Load exactly one pinned model + tokenizer. Caller must release before next."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    pins = json.loads(Path("models.lock.json").read_text())
    if alias not in pins:
        raise SystemExit(f"Missing pin for {alias}; run models:pin {alias}")
    pin = pins[alias]
    tok = AutoTokenizer.from_pretrained(
        pin["repo"], revision=pin["revision"], local_files_only=True
    )
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    dtype = torch.float32 if device == "cpu" else torch.float16
    model = (
        AutoModelForCausalLM.from_pretrained(
            pin["repo"],
            revision=pin["revision"],
            torch_dtype=dtype,
            local_files_only=True,
        )
        .to(device)
        .eval()
    )
    return pin, tok, model


def clear_device_caches() -> None:
    """GC + accelerator cache clear. Caller must already have dropped model/tokenizer refs."""
    gc.collect()
    try:
        import torch

        if torch.backends.mps.is_available():
            torch.mps.empty_cache()
        elif torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass


def release_model(*objs) -> None:
    """Drop any leftover local bindings, then GC/cache clear.

    Callers must null their own model/tokenizer names *before* calling this so
    references are gone prior to cache clearing (003a ordering). Prefer:

        model = tok = None
        release_model()
    """
    for obj in objs:
        del obj
    clear_device_caches()


def resolve_device(name: str) -> str:
    import torch

    if name != "auto":
        return name
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def peak_rss_mb() -> float | None:
    try:
        import resource
        import sys

        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == "darwin":
            return rss / (1024 * 1024)
        return rss / 1024
    except (OSError, AttributeError, ValueError):
        return None
