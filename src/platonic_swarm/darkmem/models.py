"""Reuse 003b single-model residency helpers for 003c."""
from platonic_swarm.dimreduce.models import (
    clear_device_caches,
    load_pinned,
    peak_rss_mb,
    release_model,
    resolve_device,
)

__all__ = [
    "clear_device_caches",
    "load_pinned",
    "peak_rss_mb",
    "release_model",
    "resolve_device",
]
