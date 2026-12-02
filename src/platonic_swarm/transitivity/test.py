"""003a sealed confirmatory runner: checkpointed pairs, analyze, fail-closed gates."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np
import torch

from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.causal.hooks import extract_subject_states_multi
from platonic_swarm.causal.maps import fit_frobenius_alignment, transform_to_torch
from platonic_swarm.causal.runner import _score_with_patch, assign_unrelated, read_checkpoint
from platonic_swarm.causal.scoring import continuation_logprob, two_candidate_margin
from platonic_swarm.transitivity.maps import compose_alignments, shuffled_chain_maps
from platonic_swarm.transitivity.rngutil import (
    CAMPAIGN_SEED,
    SHUFFLE_CHAIN_SEEDS,
    SHUFFLE_DIRECT_SEEDS,
    control_rng,
)
from platonic_swarm.transitivity.runner import _release, load_pinned, resolve_device
from platonic_swarm.transitivity.stats import decide_sealed

DATASET = Path("experiments/003a/entities.jsonl")
FREEZE = Path("experiments/003a/freeze.json")
EXPECTED_SHA = "9e378278eaf005f0f71bf1e012482b1fc7d2d65542fd05f864f04bf6bfa4948b"
FROZEN = {"a_offset": -9, "b_offset": -5, "c_offset": -13}
MAP_CAL_N = 300
SHUFFLE_SEEDS = SHUFFLE_CHAIN_SEEDS


def _deadline(start: float, seconds: int):
    def check():
        if time.monotonic() - start > seconds:
            raise TimeoutError(f"Exceeded {seconds}s sealed-test budget")

    return check


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _extract_cache(model, tokenizer, entities, indices, offsets, device, deadline):
    """Extract only the requested offsets (avoid unused-layer residency)."""
    offsets = tuple(offsets)
    cache = {off: {} for off in offsets}
    for idx in indices:
        deadline()
        ent = entities[idx]
        multi = extract_subject_states_multi(
            model, tokenizer, ent["prompt"], ent["subject"], offsets, device
        )
        for off in offsets:
            cache[off][idx] = multi["vectors"][off].detach().float().cpu()
    return cache


def _atomic_write_json(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str) + "\n")
    tmp.replace(path)


def _margin_with_patch(model, tokenizer, prompt, subject, donor_ans, recip_ans, vector, offset, device):
    dtype = next(model.parameters()).dtype
    if not isinstance(vector, torch.Tensor):
        vector = torch.tensor(np.asarray(vector, dtype=np.float64), dtype=dtype, device=device)
    else:
        vector = vector.to(device=device, dtype=dtype)
    return _score_with_patch(
        model, tokenizer, prompt, subject, donor_ans, recip_ans, vector, offset, device
    )


def build_checkpoint_identity(
    *,
    dataset_sha256: str,
    freeze_sha256: str,
    pins: dict,
    device: str,
    a_off: int,
    b_off: int,
    c_off: int,
    map_cal: list[int],
    test_pairs: list[dict],
    runner_path: Path | None = None,
) -> dict:
    runner_path = runner_path or Path(__file__)
    return {
        "experiment": "003a",
        "dataset_sha256": dataset_sha256,
        "freeze_sha256": freeze_sha256,
        "pins": pins,
        "device": device,
        "seed": 42,
        "a_offset": a_off,
        "b_offset": b_off,
        "c_offset": c_off,
        "scale_convention": "frobenius",
        "map_calibration_n": len(map_cal),
        "map_calibration_indices_sha256": hashlib.sha256(
            json.dumps(map_cal).encode()
        ).hexdigest(),
        "pairs_sha256": hashlib.sha256(
            json.dumps(test_pairs, sort_keys=True).encode()
        ).hexdigest(),
        "n_test_pairs": len(test_pairs),
        "runner_sha256": _sha_file(runner_path),
        "stats_module": "platonic_swarm.transitivity.stats",
    }


def validate_freeze_config(freeze: dict, ds_sha: str) -> dict:
    """Fail closed if frozen transform / hashes disagree with sealed design."""
    errors = []
    if freeze.get("dataset_sha256") != ds_sha:
        errors.append("freeze.dataset_sha256 mismatch vs entities.jsonl")
    if ds_sha != EXPECTED_SHA:
        errors.append(f"dataset sha256 != expected sealed prep hash {EXPECTED_SHA[:12]}…")
    triple = freeze.get("frozen_layer_triple") or {}
    for k, v in FROZEN.items():
        if int(triple.get(k, 10**9)) != v:
            errors.append(f"frozen_layer_triple.{k} != {v}")
    if freeze.get("scale_convention") != "frobenius":
        errors.append("scale_convention != frobenius")
    map_n = freeze.get("map_calibration_n", MAP_CAL_N)
    if int(map_n) != MAP_CAL_N:
        errors.append(f"map_calibration_n != {MAP_CAL_N}")
    if errors:
        raise ValueError("Sealed config validation failed: " + "; ".join(errors))
    return {
        "ok": True,
        "dataset_sha256": ds_sha,
        "frozen_layer_triple": dict(FROZEN),
        "scale_convention": "frobenius",
        "map_calibration_n": MAP_CAL_N,
    }


def analyze_sealed_rows(rows: list[dict], *, n_pairs_expected: int | None = None) -> dict:
    if n_pairs_expected is not None and len(rows) != n_pairs_expected:
        raise ValueError("Cannot analyze incomplete sealed campaign")
    attrition = sum(1 for r in rows if r.get("eligible") and r.get("error"))
    eligible = [r for r in rows if r.get("eligible") and not r.get("error")]
    decision = decide_sealed(eligible, n_pairs_total=len(rows), n_attrition=attrition)
    return {
        "n_rows": len(rows),
        "n_eligible_clean": sum(1 for r in rows if r.get("eligible")),
        "decision": decision,
    }


def run_validate_only(run: Path, args, manifest: dict) -> None:
    """Config/pin/hash checks without model inference."""
    entities, freeze, ds_sha = verify_freeze(DATASET, FREEZE)
    cfg = validate_freeze_config(freeze, ds_sha)
    pins = json.loads(Path("models.lock.json").read_text())
    for alias in ("qwen", "smol", "olmo"):
        if alias not in pins:
            raise SystemExit(f"Missing pin for {alias}")
    map_cal = sorted(freeze["calibration_indices"])[:MAP_CAL_N]
    raw_pairs = list(freeze["pairs"]["test"])
    if raw_pairs and "unrelated_index" not in raw_pairs[0]:
        test_pairs = assign_unrelated(raw_pairs, entities, freeze["test_indices"], seed=43)
    else:
        test_pairs = raw_pairs
    identity = build_checkpoint_identity(
        dataset_sha256=ds_sha,
        freeze_sha256=_sha_file(FREEZE),
        pins={k: pins[k] for k in ("qwen", "smol", "olmo")},
        device="validate-only",
        a_off=FROZEN["a_offset"],
        b_off=FROZEN["b_offset"],
        c_off=FROZEN["c_offset"],
        map_cal=map_cal,
        test_pairs=test_pairs,
    )
    (run / "checkpoint_identity.json").write_text(json.dumps(identity, indent=2) + "\n")
    (run / "eligibility_pending.json").write_text(
        json.dumps(
            {
                "note": "Eligibility computed at sealed run start before patching",
                "n_test_pairs": len(test_pairs),
                "computed": False,
            },
            indent=2,
        )
        + "\n"
    )
    manifest.update(
        {
            "status": "validate_only_complete",
            "validation": cfg,
            "pins": identity["pins"],
            "n_test_pairs": len(test_pairs),
            "map_calibration_n": len(map_cal),
            "real_patched_held_out_inference": False,
        }
    )
    (run / "report.md").write_text(
        "# 003a sealed validate-only\n\n"
        f"Status: validate_only_complete\n"
        f"Dataset: `{ds_sha}`\n"
        f"Layers: {FROZEN}\n"
        f"Test pairs: {len(test_pairs)}\n"
        "No model inference; no patched held-out outcomes.\n"
    )


def run_test(run: Path, args, manifest: dict) -> None:
    if getattr(args, "validate_only", False):
        run_validate_only(run, args, manifest)
        return

    start = time.monotonic()
    deadline = _deadline(start, args.seconds)
    device = resolve_device(args.device)
    manifest["device"] = device

    entities, freeze, ds_sha = verify_freeze(DATASET, FREEZE)
    validate_freeze_config(freeze, ds_sha)
    manifest["dataset_sha256"] = ds_sha
    manifest["freeze_sha256"] = _sha_file(FREEZE)

    a_off, b_off, c_off = FROZEN["a_offset"], FROZEN["b_offset"], FROZEN["c_offset"]
    map_cal = sorted(freeze["calibration_indices"])[:MAP_CAL_N]
    raw_pairs = list(freeze["pairs"]["test"])
    if raw_pairs and "unrelated_index" not in raw_pairs[0]:
        test_pairs = assign_unrelated(raw_pairs, entities, freeze["test_indices"], seed=43)
    else:
        test_pairs = list(raw_pairs)
    manifest["n_test_pairs_eval"] = len(test_pairs)

    # --- state extraction (one model at a time; only needed layers) ---
    needed = set(map_cal)
    for pair in test_pairs:
        for idx in (
            pair["donor_index"],
            pair["recipient_index"],
            pair.get("unrelated_index"),
        ):
            if idx is not None:
                needed.add(int(idx))
    needed = sorted(needed)
    caches = {}
    pins = {}
    extract_plan = (
        ("qwen", (a_off,)),
        ("smol", (b_off,)),
        ("olmo", (c_off,)),
    )
    for alias, offs in extract_plan:
        deadline()
        pin, tok, model = load_pinned(alias, device)
        pins[alias] = pin
        states = _extract_cache(model, tok, entities, needed, offs, device, deadline)
        caches[alias] = {"states": states}
        # Drop caller refs before next load.
        _release(model, tok)
        model = None
        tok = None

    identity = build_checkpoint_identity(
        dataset_sha256=ds_sha,
        freeze_sha256=manifest["freeze_sha256"],
        pins=pins,
        device=device,
        a_off=a_off,
        b_off=b_off,
        c_off=c_off,
        map_cal=map_cal,
        test_pairs=test_pairs,
    )
    identity["campaign_seed"] = CAMPAIGN_SEED
    identity["shuffle_direct_seeds"] = list(SHUFFLE_DIRECT_SEEDS)
    identity["shuffle_chain_seeds"] = list(SHUFFLE_CHAIN_SEEDS)
    meta_path = run / "checkpoint_identity.json"
    rows_path = run / "pairs.jsonl"
    elig_path = run / "eligibility.jsonl"

    if args.resume:
        if json.loads(meta_path.read_text()) != identity:
            raise ValueError("Resume identity mismatch; refusing to mix campaigns")
        completed = read_checkpoint(rows_path)
    else:
        _atomic_write_json(meta_path, identity)
        completed = []
        if rows_path.exists():
            raise ValueError("pairs.jsonl exists without --resume")

    if len(completed) > len(test_pairs) or any(
        row["pair"] != pair for row, pair in zip(completed, test_pairs)
    ):
        raise ValueError("Checkpoint does not match frozen pair prefix")

    def checkpoint(row: dict) -> None:
        with rows_path.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row, allow_nan=False) + "\n")
            out.flush()
            os.fsync(out.fileno())

    def save_manifest() -> None:
        _atomic_write_json(run / "manifest.json", manifest)

    save_manifest()

    # --- maps on calibration only (fixed shuffle seeds; order-independent) ---
    xa = np.stack([caches["qwen"]["states"][a_off][i].numpy() for i in map_cal])
    xb = np.stack([caches["smol"]["states"][b_off][i].numpy() for i in map_cal])
    xc = np.stack([caches["olmo"]["states"][c_off][i].numpy() for i in map_cal])
    ab, _ = fit_frobenius_alignment(xa, xb)
    bc, _ = fit_frobenius_alignment(xb, xc)
    ac, _ = fit_frobenius_alignment(xa, xc)
    composed = compose_alignments(ab, bc)
    shuffle_direct = []
    for s in SHUFFLE_DIRECT_SEEDS:
        rng_s = np.random.default_rng(s)
        perm = rng_s.permutation(len(xa))
        fit_s, _ = fit_frobenius_alignment(xa, xc[perm])
        shuffle_direct.append(fit_s)
    shuffle_chains = [shuffled_chain_maps(xa, xb, xc, seed=s) for s in SHUFFLE_CHAIN_SEEDS]
    mean_c = xc.mean(0)
    manifest["map_fit"] = {
        "n": len(map_cal),
        "ab_scale": ab.scale,
        "bc_scale": bc.scale,
        "ac_scale": ac.scale,
        "composed_scale": composed.scale,
        "shuffle_direct_seeds": list(SHUFFLE_DIRECT_SEEDS),
        "shuffle_chain_seeds": list(SHUFFLE_CHAIN_SEEDS),
    }
    save_manifest()

    # --- eligibility before patching (A then C; no simultaneous residency) ---
    prepared = []
    if not elig_path.exists() or not args.resume:
        elig_path.write_text("")
    existing_elig = read_checkpoint(elig_path) if args.resume and elig_path.exists() else []

    a_ok_by_ord = {}
    need_fresh = any(i >= len(existing_elig) for i in range(len(test_pairs)))
    if need_fresh:
        _pin_a, tok_a, model_a = load_pinned("qwen", device)
        for ordinal, pair in enumerate(test_pairs):
            if ordinal < len(existing_elig):
                continue
            deadline()
            d_ent = entities[pair["donor_index"]]
            r_ent = entities[pair["recipient_index"]]
            donor_ans, recip_ans = d_ent["answer"], r_ent["answer"]
            a_ok_by_ord[ordinal] = continuation_logprob(
                model_a, tok_a, d_ent["prompt"], donor_ans, device
            ) > continuation_logprob(model_a, tok_a, d_ent["prompt"], recip_ans, device)
        _release(model_a, tok_a)
        model_a = tok_a = None

    _pin_c, tok_c, model_c = load_pinned("olmo", device)
    for ordinal, pair in enumerate(test_pairs):
        deadline()
        d_idx, r_idx = pair["donor_index"], pair["recipient_index"]
        d_ent, r_ent = entities[d_idx], entities[r_idx]
        donor_ans, recip_ans = d_ent["answer"], r_ent["answer"]
        if ordinal < len(existing_elig):
            elig_row = existing_elig[ordinal]
            if elig_row["pair"] != pair:
                raise ValueError("Eligibility checkpoint pair mismatch")
            eligible = bool(elig_row["eligible"])
            clean = {
                "margin": elig_row["clean_margin"],
                "prefers_donor": elig_row.get("clean_prefers_donor"),
            }
        else:
            c_ok = continuation_logprob(
                model_c, tok_c, r_ent["prompt"], recip_ans, device
            ) > continuation_logprob(model_c, tok_c, r_ent["prompt"], donor_ans, device)
            clean = two_candidate_margin(
                model_c, tok_c, r_ent["prompt"], donor_ans, recip_ans, device
            )
            eligible = bool(a_ok_by_ord[ordinal] and c_ok)
            if not (np.isfinite(clean["margin"])):
                raise ValueError(f"Nonfinite clean margin at pair ordinal {ordinal}")
            elig_row = {
                "pair": pair,
                "eligible": eligible,
                "clean_margin": clean["margin"],
                "clean_prefers_donor": clean["prefers_donor"],
                "a_ok": bool(a_ok_by_ord[ordinal]),
                "c_ok": bool(c_ok),
            }
            with elig_path.open("a", encoding="utf-8") as out:
                out.write(json.dumps(elig_row, allow_nan=False) + "\n")
                out.flush()
                os.fsync(out.fileno())
        prepared.append(
            {
                "pair": pair,
                "d_idx": d_idx,
                "r_idx": r_idx,
                "d_ent": d_ent,
                "r_ent": r_ent,
                "donor_ans": donor_ans,
                "recip_ans": recip_ans,
                "eligible": eligible,
                "clean": clean,
            }
        )
    manifest["n_eligible_pairs"] = sum(1 for p in prepared if p["eligible"])
    manifest["eligibility_persisted"] = str(elig_path)
    save_manifest()

    dtype_c = next(model_c.parameters()).dtype
    rows = []
    for ordinal, item in enumerate(prepared):
        deadline()
        if ordinal < len(completed):
            row = completed[ordinal]
            if row["pair"] != item["pair"] or bool(row["eligible"]) != bool(item["eligible"]):
                raise ValueError("Checkpoint pair or eligibility mismatch")
            rows.append(row)
            continue

        pair = item["pair"]
        if not item["eligible"]:
            row = {
                "pair": pair,
                "eligible": False,
                "error": None,
                "clean_margin": item["clean"]["margin"],
                "within_c_gain": None,
                "direct_gain": None,
                "composed_gain": None,
                "primary_direct": None,
                "primary_composed": None,
                "paired_diff": None,
                "direct_prefers_donor": None,
                "composed_prefers_donor": None,
                "identity_gain": None,
                "unrelated_gain": None,
                "mean_patch_gain": None,
                "random_norm_gain": None,
                "shuffled_direct_mean": None,
                "shuffled_chain_mean": None,
            }
            rows.append(row)
            checkpoint(row)
            continue

        try:
            d_idx, r_idx = item["d_idx"], item["r_idx"]
            r_ent = item["r_ent"]
            donor_ans, recip_ans = item["donor_ans"], item["recip_ans"]
            clean_m = item["clean"]["margin"]
            donor_a = caches["qwen"]["states"][a_off][d_idx].numpy()
            donor_c = caches["olmo"]["states"][c_off][d_idx]

            within = _margin_with_patch(
                model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                donor_c, c_off, device,
            )
            direct_vec = transform_to_torch(ac, donor_a, dtype=dtype_c, device=device)
            direct = _margin_with_patch(
                model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                direct_vec, c_off, device,
            )
            comp_vec = composed.transform(donor_a)
            composed_m = _margin_with_patch(
                model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                comp_vec, c_off, device,
            )
            sh_direct = []
            for fit_s in shuffle_direct:
                v = transform_to_torch(fit_s, donor_a, dtype=dtype_c, device=device)
                sh = _margin_with_patch(
                    model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                    v, c_off, device,
                )
                sh_direct.append(sh["margin"] - clean_m)
            sh_chain = []
            for chain in shuffle_chains:
                v = chain.transform(donor_a)
                sh = _margin_with_patch(
                    model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                    v, c_off, device,
                )
                sh_chain.append(sh["margin"] - clean_m)

            self_vec = caches["olmo"]["states"][c_off][r_idx]
            identity = _margin_with_patch(
                model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                self_vec, c_off, device,
            )
            unrelated_idx = pair.get("unrelated_index")
            if unrelated_idx is None:
                unrelated_idx = d_idx
            u_ent = entities[unrelated_idx]
            if u_ent["answer"].casefold() == donor_ans.casefold():
                unrelated_gain = None
            else:
                u_vec = caches["qwen"]["states"][a_off][unrelated_idx].numpy()
                u_mapped = transform_to_torch(ac, u_vec, dtype=dtype_c, device=device)
                u_score = _margin_with_patch(
                    model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                    u_mapped, c_off, device,
                )
                unrelated_gain = u_score["margin"] - clean_m
            mean_score = _margin_with_patch(
                model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                mean_c, c_off, device,
            )
            mapped = transform_to_torch(ac, donor_a, dtype=dtype_c, device=device)
            centered = mapped.detach().float().cpu().numpy() - ac.target_mean
            norm = float(np.linalg.norm(centered))
            rng_pair = control_rng(CAMPAIGN_SEED, pair, "random_norm")
            rnd = rng_pair.normal(size=centered.shape)
            rnd = rnd / max(np.linalg.norm(rnd), 1e-12) * norm + ac.target_mean
            rnd_score = _margin_with_patch(
                model_c, tok_c, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                rnd, c_off, device,
            )

            for name, val in (
                ("within", within["margin"]),
                ("direct", direct["margin"]),
                ("composed", composed_m["margin"]),
                ("clean", clean_m),
            ):
                if not np.isfinite(val):
                    raise ValueError(f"Nonfinite {name} margin")

            direct_gain = direct["margin"] - clean_m
            composed_gain = composed_m["margin"] - clean_m
            row = {
                "pair": pair,
                "eligible": True,
                "error": None,
                "clean_margin": clean_m,
                "within_c_gain": within["margin"] - clean_m,
                "direct_gain": direct_gain,
                "composed_gain": composed_gain,
                "shuffled_direct_mean": float(np.mean(sh_direct)),
                "shuffled_chain_mean": float(np.mean(sh_chain)),
                "primary_direct": direct_gain - float(np.mean(sh_direct)),
                "primary_composed": composed_gain - float(np.mean(sh_chain)),
                "paired_diff": composed_gain - direct_gain,
                "direct_prefers_donor": direct["prefers_donor"],
                "composed_prefers_donor": composed_m["prefers_donor"],
                "identity_gain": identity["margin"] - clean_m,
                "unrelated_gain": unrelated_gain,
                "mean_patch_gain": mean_score["margin"] - clean_m,
                "random_norm_gain": rnd_score["margin"] - clean_m,
            }
        except Exception as exc:  # noqa: BLE001 — persist per-pair errors
            row = {
                "pair": pair,
                "eligible": True,
                "error": repr(exc),
                "clean_margin": item["clean"]["margin"],
                "within_c_gain": None,
                "direct_gain": None,
                "composed_gain": None,
                "primary_direct": None,
                "primary_composed": None,
                "paired_diff": None,
                "direct_prefers_donor": None,
                "composed_prefers_donor": None,
                "identity_gain": None,
                "unrelated_gain": None,
                "mean_patch_gain": None,
                "random_norm_gain": None,
                "shuffled_direct_mean": None,
                "shuffled_chain_mean": None,
            }
        rows.append(row)
        checkpoint(row)
        if ordinal % 25 == 0:
            manifest["pair_progress"] = ordinal + 1
            save_manifest()

    _release(model_c, tok_c)
    model_c = tok_c = None
    analysis = analyze_sealed_rows(rows, n_pairs_expected=len(test_pairs))
    manifest["pins"] = pins
    manifest["analysis"] = analysis
    manifest["status"] = "complete"
    manifest["real_patched_held_out_inference"] = True
    decision = analysis["decision"]
    _atomic_write_json(run / "decision.json", decision)
    save_manifest()
    (run / "report.md").write_text(
        "# 003a sealed confirmatory test\n\n"
        f"Status: {decision.get('status')}\n"
        f"Scientific transitivity success: {decision.get('scientific_transitivity_success')}\n"
        f"Rate NI alone: {decision.get('rate_ni_alone')}\n"
        f"Eligible: {decision.get('n_eligible')} / {decision.get('n_pairs_total')}\n"
        f"Reasons: {decision.get('reasons')}\n"
        f"Fragile cluster robustness: {decision.get('fragile_cluster_robustness')}\n"
    )


def write_synthetic_fixture_campaign(run: Path, rows: list[dict], identity: dict | None = None) -> dict:
    """Persist a synthetic sealed campaign for offline analyze / archive tests."""
    run.mkdir(parents=True, exist_ok=True)
    if identity is None:
        identity = {
            "experiment": "003a",
            "synthetic": True,
            "n_test_pairs": len(rows),
            "a_offset": -9,
            "b_offset": -5,
            "c_offset": -13,
            "scale_convention": "frobenius",
        }
    (run / "checkpoint_identity.json").write_text(json.dumps(identity, indent=2) + "\n")
    with (run / "pairs.jsonl").open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, allow_nan=False) + "\n")
    with (run / "eligibility.jsonl").open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(
                json.dumps(
                    {
                        "pair": row["pair"],
                        "eligible": bool(row.get("eligible")),
                        "clean_margin": row.get("clean_margin", 0.0),
                    },
                    allow_nan=False,
                )
                + "\n"
            )
    analysis = analyze_sealed_rows(rows, n_pairs_expected=len(rows))
    manifest = {
        "status": "complete",
        "stage": "test",
        "synthetic": True,
        "real_patched_held_out_inference": False,
        "n_test_pairs_eval": len(rows),
        "dataset_sha256": identity.get("dataset_sha256"),
        "freeze_sha256": identity.get("freeze_sha256"),
        "analysis": analysis,
    }
    (run / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str) + "\n")
    (run / "decision.json").write_text(json.dumps(analysis["decision"], indent=2, default=str) + "\n")
    (run / "report.md").write_text(
        f"# Synthetic sealed fixture\n\nStatus: {analysis['decision']['status']}\n"
    )
    return manifest
