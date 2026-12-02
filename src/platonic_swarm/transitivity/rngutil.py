"""Deterministic per-control RNG streams for sealed 003a (resume-safe)."""
from __future__ import annotations

import hashlib
import json

import numpy as np

CAMPAIGN_SEED = 42
SHUFFLE_DIRECT_SEEDS = (200, 201, 202)
SHUFFLE_CHAIN_SEEDS = (100, 101, 102)


def pair_key(pair: dict) -> str:
    """Stable pair identity independent of list ordinal."""
    return json.dumps(
        {
            "donor_index": pair["donor_index"],
            "recipient_index": pair["recipient_index"],
            "donor_id": pair.get("donor_id"),
            "recipient_id": pair.get("recipient_id"),
            "unrelated_index": pair.get("unrelated_index"),
        },
        sort_keys=True,
        separators=(",", ":"),
    )


def control_rng(campaign_seed: int, pair: dict, control_name: str) -> np.random.Generator:
    """Derive an independent Generator from frozen seed + pair + control name."""
    material = f"{int(campaign_seed)}|{pair_key(pair)}|{control_name}".encode()
    digest = hashlib.sha256(material).digest()
    seed_int = int.from_bytes(digest[:8], "little")
    return np.random.default_rng(seed_int)


def control_seed_u32(campaign_seed: int, pair: dict, control_name: str) -> int:
    material = f"{int(campaign_seed)}|{pair_key(pair)}|{control_name}".encode()
    return int.from_bytes(hashlib.sha256(material).digest()[:4], "little")
