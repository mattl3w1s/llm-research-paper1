"""Bounded pinned-model readiness smoke on calibration fixtures (not held-out test)."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch

from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.causal.hooks import extract_subject_state, n_blocks, verify_hook_matches_hidden_states
from platonic_swarm.causal.maps import fit_frobenius_alignment
from platonic_swarm.transitivity.maps import compose_alignments, shuffled_chain_maps
from platonic_swarm.transitivity.rngutil import CAMPAIGN_SEED, SHUFFLE_CHAIN_SEEDS, SHUFFLE_DIRECT_SEEDS, control_rng
from platonic_swarm.transitivity.runner import _release, load_pinned, resolve_device
from platonic_swarm.transitivity.test import FROZEN, MAP_CAL_N

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments/003a/readiness_smoke.json"


def main() -> int:
    device = resolve_device("auto")
    entities, freeze, ds_sha = verify_freeze(
        ROOT / "experiments/003a/entities.jsonl", ROOT / "experiments/003a/freeze.json"
    )
    map_cal = sorted(freeze["calibration_indices"])[: min(16, MAP_CAL_N)]
    a_off, b_off, c_off = FROZEN["a_offset"], FROZEN["b_offset"], FROZEN["c_offset"]
    peak = {"rss_mb_samples": []}
    try:
        import resource

        def sample_rss():
            peak["rss_mb_samples"].append(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0)
    except Exception:  # noqa: BLE001
        def sample_rss():
            return None

    t0 = time.monotonic()
    checks = []
    pins = {}
    states = {"qwen": {}, "smol": {}, "olmo": {}}
    for alias, off in (("qwen", a_off), ("smol", b_off), ("olmo", c_off)):
        pin, tok, model = load_pinned(alias, device)
        pins[alias] = {"repo": pin["repo"], "revision": pin["revision"]}
        checks.append({"name": f"{alias}_blocks", "ok": n_blocks(model) >= 4, "n": n_blocks(model)})
        fact = entities[map_cal[0]]
        checks.append(
            {
                "name": f"{alias}_hook",
                "ok": verify_hook_matches_hidden_states(
                    model, tok, fact["prompt"], fact["subject"], off, device
                ),
            }
        )
        for idx in map_cal:
            ent = entities[idx]
            vec = extract_subject_state(model, tok, ent["prompt"], ent["subject"], off, device)["vector"]
            states[alias][idx] = vec.detach().float().cpu().numpy()
            assert np.isfinite(states[alias][idx]).all()
        sample_rss()
        _release(model, tok)
        model = tok = None
        sample_rss()

    xa = np.stack([states["qwen"][i] for i in map_cal])
    xb = np.stack([states["smol"][i] for i in map_cal])
    xc = np.stack([states["olmo"][i] for i in map_cal])
    ab, _ = fit_frobenius_alignment(xa, xb)
    bc, _ = fit_frobenius_alignment(xb, xc)
    ac, _ = fit_frobenius_alignment(xa, xc)
    composed = compose_alignments(ab, bc)
    for s in SHUFFLE_DIRECT_SEEDS:
        rng = np.random.default_rng(s)
        perm = rng.permutation(len(xa))
        fit_frobenius_alignment(xa, xc[perm])
    for s in SHUFFLE_CHAIN_SEEDS:
        shuffled_chain_maps(xa, xb, xc, seed=s)
    # Resume-safe control draw identity
    pair = {"donor_index": map_cal[0], "recipient_index": map_cal[1], "donor_id": "a", "recipient_id": "b"}
    r1 = control_rng(CAMPAIGN_SEED, pair, "random_norm").normal(size=8)
    r2 = control_rng(CAMPAIGN_SEED, pair, "random_norm").normal(size=8)
    checks.append({"name": "control_rng_stable", "ok": bool(np.allclose(r1, r2))})
    checks.append({"name": "compose_finite", "ok": bool(np.isfinite(composed.transform(xa)).all())})
    checks.append({"name": "direct_finite", "ok": bool(np.isfinite(ac.transform(xa)).all())})

    report = {
        "status": "complete" if all(c["ok"] for c in checks) else "failed",
        "device": device,
        "dataset_sha256": ds_sha,
        "n_cal_fixture": len(map_cal),
        "layers": FROZEN,
        "pins": pins,
        "checks": checks,
        "elapsed_seconds": time.monotonic() - t0,
        "peak_rss_mb_max_sample": max(peak["rss_mb_samples"]) if peak["rss_mb_samples"] else None,
        "patched_held_out_outcomes_inspected": False,
        "note": "Calibration-only instrumentation; not confirmatory.",
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"wrote": str(OUT), "status": report["status"], "elapsed": report["elapsed_seconds"]}, indent=2))
    return 0 if report["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
