"""003a development: layer-triple search for direct vs composed A→B→C transfer."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch

from platonic_swarm.audit.bootstrap import paired_mean_bootstrap
from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.causal.hooks import extract_subject_states_multi
from platonic_swarm.causal.maps import fit_frobenius_alignment, transform_to_torch
from platonic_swarm.causal.runner import _score_with_patch
from platonic_swarm.causal.scoring import continuation_logprob, two_candidate_margin
from platonic_swarm.transitivity.maps import compose_alignments, shuffled_chain_maps
from platonic_swarm.transitivity.runner import _release, load_pinned, resolve_device

OFFSETS = (-5, -9, -13)


def _deadline(start, seconds):
    def check():
        if time.monotonic() - start > seconds:
            raise TimeoutError(f"Exceeded {seconds}s development budget")

    return check


def _extract_cache(model, tokenizer, entities, indices, offsets, device, deadline):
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


def _margin_with_patch(model, tokenizer, prompt, subject, donor_ans, recip_ans, vector, offset, device):
    dtype = next(model.parameters()).dtype
    if not isinstance(vector, torch.Tensor):
        vector = torch.tensor(np.asarray(vector, dtype=np.float64), dtype=dtype, device=device)
    else:
        vector = vector.to(device=device, dtype=dtype)
    return _score_with_patch(
        model, tokenizer, prompt, subject, donor_ans, recip_ans, vector, offset, device
    )


def run_dev(run: Path, args, manifest: dict) -> None:
    start = time.monotonic()
    deadline = _deadline(start, args.seconds)
    device = resolve_device(args.device)
    manifest["device"] = device

    dataset = Path("experiments/003a/entities.jsonl")
    freeze_path = Path("experiments/003a/freeze.json")
    entities, freeze, ds_sha = verify_freeze(dataset, freeze_path)
    if freeze.get("dataset_sha256") != ds_sha:
        raise ValueError("Freeze hash mismatch")
    manifest["dataset_sha256"] = ds_sha
    manifest["freeze"] = str(freeze_path)

    cal_idx = list(freeze["calibration_indices"])
    # Cap map-fit calibration for wall-clock (deterministic prefix of sorted indices).
    map_cal = sorted(cal_idx)[:300]
    manifest["map_calibration_n"] = len(map_cal)
    manifest["map_calibration_indices"] = map_cal

    max_pairs = int(freeze.get("budget", {}).get("max_dev_pairs_eval", 30))
    pairs = list(freeze["pairs"]["development"][:max_pairs])
    manifest["n_dev_pairs_eval"] = len(pairs)
    pair_entity_ids = sorted(
        {
            i
            for p in pairs
            for i in (p["donor_index"], p["recipient_index"], p.get("unrelated_index"))
            if i is not None
        }
    )

    # Sequential extracts
    caches = {}
    pins = {}
    for alias in ("qwen", "smol", "olmo"):
        deadline()
        pin, tok, model = load_pinned(alias, device)
        pins[alias] = pin
        need = sorted(set(map_cal) | set(pair_entity_ids))
        caches[alias] = {
            "tok": tok,
            "states": _extract_cache(model, tok, entities, need, OFFSETS, device, deadline),
        }
        _release(model)

    manifest["pins"] = pins
    rng = np.random.default_rng(42)

    # Stack calibration matrices per offset
    def mat(alias, offset):
        return np.stack([caches[alias]["states"][offset][i].numpy() for i in map_cal])

    summaries = []
    _pin_c, tok_c, model_c = load_pinned("olmo", device)
    _pin_a, tok_a, model_a = load_pinned("qwen", device)

    # Eligibility / clean margins are layer-independent — compute once.
    prepared = []
    for pair in pairs:
        deadline()
        d_idx, r_idx = pair["donor_index"], pair["recipient_index"]
        d_ent, r_ent = entities[d_idx], entities[r_idx]
        donor_ans, recip_ans = d_ent["answer"], r_ent["answer"]
        a_ok = continuation_logprob(
            model_a, tok_a, d_ent["prompt"], donor_ans, device
        ) > continuation_logprob(model_a, tok_a, d_ent["prompt"], recip_ans, device)
        c_ok = continuation_logprob(
            model_c, tok_c, r_ent["prompt"], recip_ans, device
        ) > continuation_logprob(model_c, tok_c, r_ent["prompt"], donor_ans, device)
        clean = two_candidate_margin(
            model_c, tok_c, r_ent["prompt"], donor_ans, recip_ans, device
        )
        prepared.append(
            {
                "pair": pair,
                "d_idx": d_idx,
                "r_idx": r_idx,
                "d_ent": d_ent,
                "r_ent": r_ent,
                "donor_ans": donor_ans,
                "recip_ans": recip_ans,
                "eligible": bool(a_ok and c_ok),
                "clean": clean,
            }
        )
    manifest["n_eligible_pairs"] = sum(1 for p in prepared if p["eligible"])
    _release(model_a, tok_a)

    # Within-C positive control depends only on c_off.
    within_by_c = {}
    for c_off in OFFSETS:
        deadline()
        gains = {}
        for item in prepared:
            if not item["eligible"]:
                continue
            donor_c = caches["olmo"]["states"][c_off][item["d_idx"]]
            within = _margin_with_patch(
                model_c,
                tok_c,
                item["r_ent"]["prompt"],
                item["r_ent"]["subject"],
                item["donor_ans"],
                item["recip_ans"],
                donor_c,
                c_off,
                device,
            )
            gains[item["d_idx"], item["r_idx"]] = within["margin"] - item["clean"]["margin"]
        within_by_c[c_off] = gains

    dtype_c = next(model_c.parameters()).dtype

    def checkpoint():
        slim = [
            {k: v for k, v in s.items() if k not in {"rows", "eligible_paired_diffs"}}
            for s in summaries
        ]
        manifest["summaries"] = slim
        (run / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str))

    for a_off in OFFSETS:
        for b_off in OFFSETS:
            for c_off in OFFSETS:
                deadline()
                xa, xb, xc = mat("qwen", a_off), mat("smol", b_off), mat("olmo", c_off)
                ab, _ = fit_frobenius_alignment(xa, xb)
                bc, _ = fit_frobenius_alignment(xb, xc)
                ac, _ = fit_frobenius_alignment(xa, xc)
                composed = compose_alignments(ab, bc)
                shuffle_direct = []
                for s in range(3):
                    perm = rng.permutation(len(xa))
                    fit_s, _ = fit_frobenius_alignment(xa, xc[perm])
                    shuffle_direct.append(fit_s)
                shuffle_chains = [shuffled_chain_maps(xa, xb, xc, seed=100 + s) for s in range(3)]

                rows = []
                for item in prepared:
                    deadline()
                    pair = item["pair"]
                    if not item["eligible"]:
                        rows.append(
                            {
                                "pair": pair,
                                "eligible": False,
                                "primary_direct": None,
                                "primary_composed": None,
                                "direct_gain": None,
                                "composed_gain": None,
                                "within_c_gain": None,
                                "paired_diff": None,
                            }
                        )
                        continue

                    d_idx, r_idx = item["d_idx"], item["r_idx"]
                    r_ent = item["r_ent"]
                    donor_ans, recip_ans = item["donor_ans"], item["recip_ans"]
                    clean = item["clean"]
                    donor_a = caches["qwen"]["states"][a_off][d_idx].numpy()

                    direct_vec = transform_to_torch(ac, donor_a, dtype=dtype_c, device=device)
                    direct = _margin_with_patch(
                        model_c,
                        tok_c,
                        r_ent["prompt"],
                        r_ent["subject"],
                        donor_ans,
                        recip_ans,
                        direct_vec,
                        c_off,
                        device,
                    )
                    comp_vec = composed.transform(donor_a)
                    composed_m = _margin_with_patch(
                        model_c,
                        tok_c,
                        r_ent["prompt"],
                        r_ent["subject"],
                        donor_ans,
                        recip_ans,
                        comp_vec,
                        c_off,
                        device,
                    )
                    sh_direct = []
                    for fit_s in shuffle_direct:
                        v = transform_to_torch(fit_s, donor_a, dtype=dtype_c, device=device)
                        sh = _margin_with_patch(
                            model_c,
                            tok_c,
                            r_ent["prompt"],
                            r_ent["subject"],
                            donor_ans,
                            recip_ans,
                            v,
                            c_off,
                            device,
                        )
                        sh_direct.append(sh["margin"] - clean["margin"])
                    sh_chain = []
                    for chain in shuffle_chains:
                        v = chain.transform(donor_a)
                        sh = _margin_with_patch(
                            model_c,
                            tok_c,
                            r_ent["prompt"],
                            r_ent["subject"],
                            donor_ans,
                            recip_ans,
                            v,
                            c_off,
                            device,
                        )
                        sh_chain.append(sh["margin"] - clean["margin"])

                    direct_gain = direct["margin"] - clean["margin"]
                    composed_gain = composed_m["margin"] - clean["margin"]
                    within_gain = within_by_c[c_off][(d_idx, r_idx)]
                    rows.append(
                        {
                            "pair": pair,
                            "eligible": True,
                            "direct_gain": direct_gain,
                            "composed_gain": composed_gain,
                            "within_c_gain": within_gain,
                            "shuffled_direct_mean": float(np.mean(sh_direct)),
                            "shuffled_chain_mean": float(np.mean(sh_chain)),
                            "primary_direct": direct_gain - float(np.mean(sh_direct)),
                            "primary_composed": composed_gain - float(np.mean(sh_chain)),
                            "paired_diff": composed_gain - direct_gain,
                            "direct_prefers_donor": direct["prefers_donor"],
                            "composed_prefers_donor": composed_m["prefers_donor"],
                        }
                    )

                eligible = [r for r in rows if r["eligible"]]
                if not eligible:
                    summaries.append(
                        {
                            "a_off": a_off,
                            "b_off": b_off,
                            "c_off": c_off,
                            "n_eligible": 0,
                            "within_c_pass": False,
                            "direct_mean_pos": False,
                            "primary_composed": None,
                        }
                    )
                    manifest["layer_progress"] = f"{a_off},{b_off},{c_off} elig=0"
                    checkpoint()
                    continue
                within_stats = paired_mean_bootstrap(
                    [r["within_c_gain"] for r in eligible], seed=42, n_resamples=2000
                )
                direct_stats = paired_mean_bootstrap(
                    [r["primary_direct"] for r in eligible], seed=42, n_resamples=2000
                )
                composed_stats = paired_mean_bootstrap(
                    [r["primary_composed"] for r in eligible], seed=42, n_resamples=2000
                )
                diff_stats = paired_mean_bootstrap(
                    [r["paired_diff"] for r in eligible], seed=42, n_resamples=2000
                )
                within_pass = within_stats["mean"] > 0 and within_stats["bootstrap_95"][0] > 0
                summaries.append(
                    {
                        "a_off": a_off,
                        "b_off": b_off,
                        "c_off": c_off,
                        "n_eligible": len(eligible),
                        "within_c": within_stats,
                        "within_c_pass": within_pass,
                        "direct_primary": direct_stats,
                        "composed_primary": composed_stats,
                        "paired_diff": diff_stats,
                        "direct_mean_pos": direct_stats["mean"] > 0,
                        "direct_rate": float(np.mean([r["direct_prefers_donor"] for r in eligible])),
                        "composed_rate": float(
                            np.mean([r["composed_prefers_donor"] for r in eligible])
                        ),
                        "eligible_paired_diffs": [r["paired_diff"] for r in eligible],
                    }
                )
                manifest["layer_progress"] = f"{a_off},{b_off},{c_off} elig={len(eligible)}"
                checkpoint()

    _release(model_c, tok_c)

    qualified = [
        s
        for s in summaries
        if s.get("within_c_pass") and s.get("direct_mean_pos") and s.get("composed_primary")
    ]
    if not qualified:
        decision = {"status": "no_qualifying_triple", "summaries": summaries}
    else:
        qualified.sort(
            key=lambda s: (
                -s["composed_primary"]["mean"],
                s["a_off"],
                s["b_off"],
                s["c_off"],
            )
        )
        best = qualified[0]
        decision = {
            "status": "freeze_candidate",
            "a_offset": best["a_off"],
            "b_offset": best["b_off"],
            "c_offset": best["c_off"],
            "n_eligible": best["n_eligible"],
            "within_c": best["within_c"],
            "direct_primary": best["direct_primary"],
            "composed_primary": best["composed_primary"],
            "paired_diff": best["paired_diff"],
            "direct_rate": best["direct_rate"],
            "composed_rate": best["composed_rate"],
            "eligible_paired_diffs": best["eligible_paired_diffs"],
            "rate_gap": best["composed_rate"] - best["direct_rate"],
        }
        # Persist freeze layers into freeze.json copy under run + experiments
        freeze_out = dict(freeze)
        freeze_out["frozen_layer_triple"] = {
            "a_offset": best["a_off"],
            "b_offset": best["b_off"],
            "c_offset": best["c_off"],
        }
        freeze_out["scale_convention"] = "frobenius"
        freeze_out["direct_primary_definition"] = "direct_gain - mean(shuffled_direct x3)"
        freeze_out["composed_primary_definition"] = "composed_gain - mean(shuffled_chain x3)"
        (run / "freeze_candidate.json").write_text(json.dumps(freeze_out, indent=2) + "\n")
        Path("experiments/003a/freeze.json").write_text(json.dumps(freeze_out, indent=2) + "\n")
        Path("experiments/003a/dev_decision.json").write_text(
            json.dumps({k: v for k, v in decision.items() if k != "eligible_paired_diffs"}, indent=2)
            + "\n"
        )

    # Slim summaries for manifest (drop heavy rows)
    slim = []
    for s in summaries:
        slim.append({k: v for k, v in s.items() if k not in {"rows", "eligible_paired_diffs"}})
    manifest["summaries"] = slim
    manifest["decision"] = {k: v for k, v in decision.items() if k != "eligible_paired_diffs"}
    manifest["status"] = "complete"
    (run / "report.md").write_text(
        "# 003a development\n\n"
        f"Status: {decision.get('status')}\n"
        f"Frozen triple: {decision.get('a_offset')},{decision.get('b_offset')},{decision.get('c_offset')}\n"
        f"Eligible: {decision.get('n_eligible')}\n"
        f"Composed primary: {decision.get('composed_primary')}\n"
        f"Direct primary: {decision.get('direct_primary')}\n"
        f"Paired diff: {decision.get('paired_diff')}\n"
    )
    return decision
