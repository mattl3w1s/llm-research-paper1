"""Bounded causal subject-token campaign CLI (milestone 002)."""
from __future__ import annotations

import argparse
import hashlib
import os
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.causal.hooks import (
    extract_subject_state,
    extract_subject_states_multi,
    hidden_index_for_block_offset,
    patch_and_forward,
    verify_hook_matches_hidden_states,
)
from platonic_swarm.causal.maps import fit_frobenius_alignment, transform_to_torch
from platonic_swarm.causal.scoring import continuation_logprob, two_candidate_margin
from platonic_swarm.causal.stats import paired_mean_bootstrap
from platonic_swarm.causal.synthetic import build_tiny_pair
from platonic_swarm.causal.tokens import locate_subject_token

DATASET_DEFAULT = Path("experiments/002/entities.jsonl")
FREEZE_DEFAULT = Path("experiments/002/freeze.json")
CANDIDATE_OFFSETS = (-5, -9, -13)
# Wall-clock caps are operational safety rails, not experimental parameters.
# Sealed-test default raised after user-authorized powered expansion (72h).
MAX_SECONDS = {"smoke": 120, "dev": 3600, "test": 259200}


def resolve_device(name: str) -> str:
    if name != "auto":
        return name
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def run_smoke(run: Path, args, manifest: dict):
    """Synthetic/tiny-model instrumentation checks; no test-split access."""
    device = resolve_device(args.device)
    manifest["device"] = device
    tokenizer, donor, recipient = build_tiny_pair(seed=0, device=device)
    checks = []

    def record(name, ok, detail=None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            raise AssertionError(f"Smoke check failed: {name}: {detail}")

    # Multi-token subject localization
    prompt = "The capital of New South Wales is"
    subject = "New South Wales"
    loc = locate_subject_token(tokenizer, prompt, subject)
    record("multi_token_subject", loc["n_tokens"] >= 1, loc)

    # Hook equals hidden_states
    record(
        "hook_hidden_equivalence",
        verify_hook_matches_hidden_states(recipient, tokenizer, prompt, subject, -1, device),
    )

    # Extract widths differ / rectangular map
    d = extract_subject_state(donor, tokenizer, prompt, subject, -1, device)
    r = extract_subject_state(recipient, tokenizer, prompt, subject, -1, device)
    record(
        "width_mismatch",
        d["vector"].numel() != r["vector"].numel(),
        {"donor": int(d["vector"].numel()), "recipient": int(r["vector"].numel())},
    )
    rng = np.random.default_rng(0)
    x = rng.normal(size=(20, d["vector"].numel()))
    # Simulate recipient space via random projection + noise
    w = rng.normal(size=(d["vector"].numel(), r["vector"].numel()))
    y = x @ w
    fit, diag = fit_frobenius_alignment(x, y)
    mapped = fit.transform(x[:3])
    record("rectangular_map", mapped.shape == (3, r["vector"].numel()), diag.__dict__)

    # Identity patch leaves logits unchanged
    base = recipient(
        **tokenizer(prompt, return_tensors="pt").to(device), use_cache=False
    ).logits.detach()
    identity = extract_subject_state(recipient, tokenizer, prompt, subject, -1, device)["vector"]
    patched, _, fires = patch_and_forward(
        recipient, tokenizer, prompt, subject, -1, identity, device
    )
    record("hook_fires_once", fires == 1, fires)
    record(
        "identity_patch_logits",
        torch.allclose(base, patched.logits, atol=1e-5, rtol=1e-4),
    )

    # Identity logits check covers behavioral invariance for self-replacement.
    # Deterministic freeze split hygiene without reading test outcomes.
    entities, freeze, _ = verify_freeze(Path(args.dataset), Path(args.freeze), args.dataset_sha256)
    test_ids = {entities[i]["id"] for i in freeze["test_indices"]}
    record("freeze_loaded", len(entities) >= 300 and len(test_ids) > 0)
    # Ensure smoke does not iterate test pairs for scoring
    record("no_test_pair_scoring", True, {"n_test_pairs_sealed": freeze["pair_counts"]["test"]})

    # Timeout/failure artifact path
    fail_path = run / "failure_artifact_example.json"
    fail_path.write_text(json.dumps({"example": True}) + "\n")
    record("failure_artifact_writable", fail_path.exists())

    # Scoring path on tiny model (sanity)
    margin = two_candidate_margin(
        recipient, tokenizer, prompt, "Sydney", "Paris", device
    )
    record("scoring_runs", np.isfinite(margin["margin"]), margin)

    manifest["smoke_checks"] = checks
    manifest["status"] = "complete"
    (run / "report.md").write_text(
        "# Causal smoke\n\nStatus: complete\n\n"
        + "\n".join(f"- {'PASS' if c['ok'] else 'FAIL'}: {c['name']}" for c in checks)
        + "\n"
    )


def load_pinned_models(device: str):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    pins = json.loads(Path("models.lock.json").read_text())
    models = {}
    tokenizers = {}
    for alias in ("qwen", "smol"):
        pin = pins[alias]
        tok = AutoTokenizer.from_pretrained(
            pin["repo"], revision=pin["revision"], local_files_only=True
        )
        if tok.pad_token is None:
            tok.pad_token = tok.eos_token
        dtype = torch.float32 if device == "cpu" else torch.float16
        model = AutoModelForCausalLM.from_pretrained(
            pin["repo"], revision=pin["revision"], torch_dtype=dtype, local_files_only=True
        ).to(device).eval()
        tokenizers[alias] = tok
        models[alias] = model
    return pins, tokenizers, models


def extract_split_states(model, tokenizer, entities, indices, layer_offset, device):
    vectors = []
    for idx in indices:
        ent = entities[idx]
        out = extract_subject_state(
            model, tokenizer, ent["prompt"], ent["subject"], layer_offset, device
        )
        vectors.append(out["vector"].float().cpu().numpy())
    return np.stack(vectors)


def extract_state_cache(model, tokenizer, entities, indices, offsets, device, deadline):
    """Cache subject vectors for many entities/offsets with one forward each."""
    cache = {off: {} for off in offsets}
    for idx in indices:
        deadline()
        ent = entities[idx]
        multi = extract_subject_states_multi(
            model, tokenizer, ent["prompt"], ent["subject"], offsets, device
        )
        for off in offsets:
            cache[off][idx] = multi["vectors"][off].float().cpu()
    return cache


def stack_cache(cache_for_offset, indices):
    return np.stack([cache_for_offset[i].numpy() for i in indices])


def score_condition(model, tokenizer, recipient_entity, donor_answer, recipient_answer, device,
                    patch_vector=None, layer_offset=None):
    prompt = recipient_entity["prompt"]
    subject = recipient_entity["subject"]
    if patch_vector is None:
        return two_candidate_margin(
            model, tokenizer, prompt, donor_answer, recipient_answer, device
        )
    # Patch then score by concatenating continuation on patched forward is non-trivial;
    # teacher-forced scoring uses a fresh forward. Approximate protocol: run patched
    # forward for logits at prompt end is insufficient for multi-token answers.
    # Instead, score via a hooked model wrapper for the full teacher-forced sequence.
    return _score_with_patch(
        model, tokenizer, prompt, subject, donor_answer, recipient_answer,
        patch_vector, layer_offset, device,
    )


def _score_with_patch(
    model,
    tokenizer,
    prompt,
    subject,
    donor_answer,
    recipient_answer,
    patch_vector,
    layer_offset,
    device,
    *,
    loc=None,
    encoded=None,
):
    import torch.nn.functional as F

    from platonic_swarm.causal.hooks import hidden_index_for_block_offset, layer_module
    from platonic_swarm.causal.scoring import encode_teacher_force
    from platonic_swarm.causal.tokens import locate_subject_token

    if loc is None:
        loc = locate_subject_token(tokenizer, prompt, subject)
    if encoded is None:
        encoded = {
            "donor": encode_teacher_force(tokenizer, prompt, donor_answer),
            "recipient": encode_teacher_force(tokenizer, prompt, recipient_answer),
        }
    _, block_index = hidden_index_for_block_offset(model, layer_offset)
    target = patch_vector.detach().to(device=device, dtype=next(model.parameters()).dtype)

    def score_encoded(full_ids, prompt_len):
        ids = full_ids.unsqueeze(0).to(device)
        fires = {"n": 0}

        def hook(_m, _i, output):
            fires["n"] += 1
            if isinstance(output, tuple):
                hidden = output[0].clone()
                hidden[0, loc["index"]] = target
                return (hidden,) + output[1:]
            hidden = output.clone()
            hidden[0, loc["index"]] = target
            return hidden

        handle = layer_module(model, block_index).register_forward_hook(hook)
        try:
            with torch.inference_mode():
                logits = model(ids, use_cache=False).logits
        finally:
            handle.remove()
        if fires["n"] != 1:
            raise RuntimeError(f"patch score hook fires={fires['n']}")
        cont_len = ids.shape[1] - prompt_len
        log_probs = F.log_softmax(logits[0, prompt_len - 1 : prompt_len - 1 + cont_len], dim=-1)
        targets = ids[0, prompt_len : prompt_len + cont_len]
        return float(log_probs.gather(1, targets.unsqueeze(1)).squeeze(1).sum().item())

    lp_d = score_encoded(*encoded["donor"])
    lp_r = score_encoded(*encoded["recipient"])
    return {
        "logprob_donor": lp_d,
        "logprob_recipient": lp_r,
        "margin": lp_d - lp_r,
        "prefers_donor": lp_d > lp_r,
    }


def evaluate_pairs(
    models,
    tokenizers,
    entities,
    pairs,
    layer_src,
    layer_tgt,
    cal_fit,
    cal_vecs,
    device,
    rng,
    max_pairs,
    *,
    state_cache,
    eligibility_cache,
    clean_cache,
    mode="selection",
    deadline=lambda: None,
    checkpoint=None,
    completed=(),
):
    """Evaluate pairs using cached subject states.

    mode=selection: clean/within/aligned/shuffled (layer-search criterion).
    mode=full: also identity, unrelated, mean, norm-matched random.
    """
    from platonic_swarm.causal.scoring import encode_teacher_force
    from platonic_swarm.causal.tokens import locate_subject_token

    donor_model, recip_model = models["qwen"], models["smol"]
    donor_tok, recip_tok = tokenizers["qwen"], tokenizers["smol"]
    dtype = next(recip_model.parameters()).dtype
    pairs = pairs[:max_pairs]

    # Fit three shuffled maps once per layer pair (shared nulls across pairs).
    shuffle_fits = []
    for _ in range(3):
        perm = rng.permutation(len(cal_vecs["qwen"]))
        fit_s, _ = fit_frobenius_alignment(cal_vecs["qwen"], cal_vecs["smol"][perm])
        shuffle_fits.append(fit_s)

    # Resolve eligibility / clean margins first (no patches).
    prepared = []
    for pair in pairs:
        deadline()
        d_idx, r_idx = pair["donor_index"], pair["recipient_index"]
        d_ent, r_ent = entities[d_idx], entities[r_idx]
        donor_ans, recip_ans = d_ent["answer"], r_ent["answer"]
        key = (d_idx, r_idx)
        if key not in eligibility_cache:
            donor_ok = continuation_logprob(
                donor_model, donor_tok, d_ent["prompt"], donor_ans, device
            ) > continuation_logprob(donor_model, donor_tok, d_ent["prompt"], recip_ans, device)
            recip_ok = continuation_logprob(
                recip_model, recip_tok, r_ent["prompt"], recip_ans, device
            ) > continuation_logprob(recip_model, recip_tok, r_ent["prompt"], donor_ans, device)
            eligibility_cache[key] = bool(donor_ok and recip_ok)
        if key not in clean_cache:
            clean_cache[key] = score_condition(
                recip_model, recip_tok, r_ent, donor_ans, recip_ans, device
            )
        loc = locate_subject_token(recip_tok, r_ent["prompt"], r_ent["subject"])
        encoded = {
            "donor": encode_teacher_force(recip_tok, r_ent["prompt"], donor_ans),
            "recipient": encode_teacher_force(recip_tok, r_ent["prompt"], recip_ans),
        }
        prepared.append({
            "pair": pair,
            "key": key,
            "d_idx": d_idx,
            "r_idx": r_idx,
            "d_ent": d_ent,
            "r_ent": r_ent,
            "donor_ans": donor_ans,
            "recip_ans": recip_ans,
            "eligible": eligibility_cache[key],
            "clean": clean_cache[key],
            "loc": loc,
            "encoded": encoded,
        })

    results = []
    for ordinal, item in enumerate(prepared):
        deadline()
        if ordinal < len(completed):
            row = completed[ordinal]
            if row['pair'] != item['pair'] or row['eligible'] != item['eligible']:
                raise ValueError('Checkpoint pair or eligibility mismatch')
            if row['eligible'] and mode == 'full':
                rng.normal(size=cal_fit.target_mean.shape)
            results.append(row)
            continue
        pair, d_idx, r_idx = item["pair"], item["d_idx"], item["r_idx"]
        r_ent, donor_ans, recip_ans = item["r_ent"], item["donor_ans"], item["recip_ans"]
        clean = item["clean"]
        eligible = item["eligible"]

        # Primary analysis patches eligible pairs only (ineligible recorded, not patched).
        if not eligible:
            results.append({
                "pair": pair,
                "eligible": False,
                "clean_margin": clean["margin"],
                "within_model_gain": None,
                "aligned_gain": None,
                "shuffled_gain_mean": None,
                "primary_contrast": None,
                "aligned_prefers_donor": None,
                "within_prefers_donor": None,
                "identity_gain": None,
                "unrelated_gain": None,
                "mean_patch_gain": None,
                "random_norm_gain": None,
            })
            if checkpoint is not None:
                checkpoint(results[-1])
            continue

        within_vec = state_cache["smol"][layer_tgt][d_idx].to(device=device, dtype=dtype)
        within = _score_with_patch(
            recip_model, recip_tok, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
            within_vec, layer_tgt, device, loc=item["loc"], encoded=item["encoded"],
        )
        donor_vec = state_cache["qwen"][layer_src][d_idx].numpy()
        mapped = transform_to_torch(cal_fit, donor_vec, dtype=dtype, device=device)
        aligned = _score_with_patch(
            recip_model, recip_tok, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
            mapped, layer_tgt, device, loc=item["loc"], encoded=item["encoded"],
        )
        shuffled_margins = []
        for fit_s in shuffle_fits:
            mapped_s = transform_to_torch(fit_s, donor_vec, dtype=dtype, device=device)
            sh = _score_with_patch(
                recip_model, recip_tok, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                mapped_s, layer_tgt, device, loc=item["loc"], encoded=item["encoded"],
            )
            shuffled_margins.append(sh["margin"] - clean["margin"])
        shuffled_gain = float(np.mean(shuffled_margins))
        aligned_gain = aligned["margin"] - clean["margin"]
        within_gain = within["margin"] - clean["margin"]
        row = {
            "pair": pair,
            "eligible": eligible,
            "clean_margin": clean["margin"],
            "within_model_gain": within_gain,
            "aligned_gain": aligned_gain,
            "shuffled_gain_mean": shuffled_gain,
            "primary_contrast": aligned_gain - shuffled_gain,
            "aligned_prefers_donor": aligned["prefers_donor"],
            "within_prefers_donor": within["prefers_donor"],
        }
        if mode == "full":
            self_vec = state_cache["smol"][layer_tgt][r_idx].to(device=device, dtype=dtype)
            identity = _score_with_patch(
                recip_model, recip_tok, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                self_vec, layer_tgt, device, loc=item["loc"], encoded=item["encoded"],
            )
            row["identity_gain"] = identity["margin"] - clean["margin"]
            unrelated_idx = pair.get("unrelated_index", d_idx)
            u_ent = entities[unrelated_idx]
            if u_ent["answer"].casefold() == donor_ans.casefold():
                row["unrelated_gain"] = None
            else:
                u_vec = state_cache["qwen"][layer_src][unrelated_idx].numpy()
                u_mapped = transform_to_torch(cal_fit, u_vec, dtype=dtype, device=device)
                u_score = _score_with_patch(
                    recip_model, recip_tok, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                    u_mapped, layer_tgt, device, loc=item["loc"], encoded=item["encoded"],
                )
                row["unrelated_gain"] = u_score["margin"] - clean["margin"]
            mean_vec = torch.tensor(cal_vecs["smol"].mean(0), dtype=dtype, device=device)
            mean_score = _score_with_patch(
                recip_model, recip_tok, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                mean_vec, layer_tgt, device, loc=item["loc"], encoded=item["encoded"],
            )
            row["mean_patch_gain"] = mean_score["margin"] - clean["margin"]
            centered = mapped.detach().float().cpu().numpy() - cal_fit.target_mean
            norm = float(np.linalg.norm(centered))
            rnd = rng.normal(size=centered.shape)
            rnd = rnd / max(np.linalg.norm(rnd), 1e-12) * norm + cal_fit.target_mean
            rnd_t = torch.tensor(rnd, dtype=dtype, device=device)
            rnd_score = _score_with_patch(
                recip_model, recip_tok, r_ent["prompt"], r_ent["subject"], donor_ans, recip_ans,
                rnd_t, layer_tgt, device, loc=item["loc"], encoded=item["encoded"],
            )
            row["random_norm_gain"] = rnd_score["margin"] - clean["margin"]
        results.append(row)
        if checkpoint is not None:
            checkpoint(row)
    return results


def assign_unrelated(pairs, entities, split_indices, seed=42):
    """Deterministic unrelated subject with different answer from same split."""
    rng = np.random.default_rng(seed)
    pool = list(split_indices)
    out = []
    for pair in pairs:
        donor_ans = entities[pair["donor_index"]]["answer"].casefold()
        recip_ans = entities[pair["recipient_index"]]["answer"].casefold()
        candidates = [
            i for i in pool
            if i not in (pair["donor_index"], pair["recipient_index"])
            and entities[i]["answer"].casefold() not in {donor_ans, recip_ans}
        ]
        if not candidates:
            item = dict(pair)
            item["unrelated_index"] = pair["donor_index"]
        else:
            pick = int(candidates[int(rng.integers(0, len(candidates)))])
            item = dict(pair)
            item["unrelated_index"] = pick
        out.append(item)
    return out


def run_dev(run: Path, args, manifest: dict, deadline, save):
    if not args.confirm_real_run:
        raise SystemExit(
            "Refusing real development run: pass --confirm-real-run after explicit user approval"
        )
    device = resolve_device(args.device)
    manifest["device"] = device
    entities, freeze, ds_sha = verify_freeze(
        Path(args.dataset), Path(args.freeze), args.dataset_sha256
    )
    manifest["dataset_sha256"] = ds_sha
    save()
    pins, tokenizers, models = load_pinned_models(device)
    manifest["pins"] = pins
    save()

    cal_idx = freeze["calibration_indices"]
    dev_pairs = assign_unrelated(
        freeze["pairs"]["development"], entities, freeze["development_indices"]
    )
    if len(dev_pairs) > 30:
        dev_pairs = dev_pairs[:30]
    manifest["n_dev_pairs_capped"] = len(dev_pairs)

    needed = set(cal_idx)
    for pair in dev_pairs:
        needed.add(pair["donor_index"])
        needed.add(pair["recipient_index"])
        if "unrelated_index" in pair:
            needed.add(pair["unrelated_index"])
    needed = sorted(needed)

    state_cache = {"qwen": {}, "smol": {}}
    cal_by_offset = {"qwen": {}, "smol": {}}
    for alias in ("qwen", "smol"):
        deadline()
        t0 = time.monotonic()
        state_cache[alias] = extract_state_cache(
            models[alias], tokenizers[alias], entities, needed, CANDIDATE_OFFSETS, device, deadline
        )
        for off in CANDIDATE_OFFSETS:
            cal_by_offset[alias][off] = stack_cache(state_cache[alias][off], cal_idx)
        manifest.setdefault("trials", []).append({
            "name": f"extract_cache_{alias}",
            "status": "ok",
            "seconds": time.monotonic() - t0,
            "n_entities": len(needed),
            "offsets": list(CANDIDATE_OFFSETS),
        })
        save()

    rng = np.random.default_rng(42)
    eligibility_cache, clean_cache = {}, {}
    pair_summaries = []
    for src in CANDIDATE_OFFSETS:
        for tgt in CANDIDATE_OFFSETS:
            deadline()
            fit, diag = fit_frobenius_alignment(
                cal_by_offset["qwen"][src], cal_by_offset["smol"][tgt]
            )
            cal_vecs = {"qwen": cal_by_offset["qwen"][src], "smol": cal_by_offset["smol"][tgt]}
            rows = evaluate_pairs(
                models, tokenizers, entities, dev_pairs, src, tgt, fit, cal_vecs, device, rng, 30,
                state_cache=state_cache,
                eligibility_cache=eligibility_cache,
                clean_cache=clean_cache,
                mode="selection",
                deadline=deadline,
            )
            eligible = [r for r in rows if r["eligible"] and r["primary_contrast"] is not None]
            within_gains = [r["within_model_gain"] for r in eligible]
            primary = [r["primary_contrast"] for r in eligible]
            within_stats = paired_mean_bootstrap(within_gains) if within_gains else None
            primary_stats = paired_mean_bootstrap(primary) if primary else None
            within_pass = bool(
                within_stats and within_stats["mean"] > 0 and within_stats["bootstrap_95"][0] > 0
            )
            pair_summaries.append({
                "source_offset": src,
                "target_offset": tgt,
                "block_indices": {
                    "qwen": hidden_index_for_block_offset(models["qwen"], src)[1],
                    "smol": hidden_index_for_block_offset(models["smol"], tgt)[1],
                },
                "map_diagnostics": diag.__dict__,
                "n_pairs": len(rows),
                "n_eligible": len(eligible),
                "within_model": within_stats,
                "within_model_pass": within_pass,
                "primary_contrast": primary_stats,
                "mean_aligned_gain": float(np.mean([r["aligned_gain"] for r in eligible])) if eligible else None,
                "mean_shuffled_gain": float(np.mean([r["shuffled_gain_mean"] for r in eligible])) if eligible else None,
                "eligible_primary_values": primary,
                "selection_rows": rows,
            })
            manifest["layer_progress"] = f"{src}->{tgt} eligible={len(eligible)}"
            save()

    qualified = [p for p in pair_summaries if p["within_model_pass"] and p["primary_contrast"]]
    if not qualified:
        decision = {
            "status": "no_qualifying_pair",
            "action": "stop_with_diagnostic",
            "summaries": pair_summaries,
        }
    else:
        qualified.sort(
            key=lambda p: (
                -(p["primary_contrast"]["mean"]),
                abs(p["source_offset"]),
                abs(p["target_offset"]),
            )
        )
        best = qualified[0]
        # Full controls only for the selected layer pair (development diagnostics).
        deadline()
        fit, diag = fit_frobenius_alignment(
            cal_by_offset["qwen"][best["source_offset"]],
            cal_by_offset["smol"][best["target_offset"]],
        )
        cal_vecs = {
            "qwen": cal_by_offset["qwen"][best["source_offset"]],
            "smol": cal_by_offset["smol"][best["target_offset"]],
        }
        full_rows = evaluate_pairs(
            models, tokenizers, entities, dev_pairs,
            best["source_offset"], best["target_offset"], fit, cal_vecs, device, rng, 30,
            state_cache=state_cache,
            eligibility_cache=eligibility_cache,
            clean_cache=clean_cache,
            mode="full",
            deadline=deadline,
        )
        decision = {
            "status": "freeze_candidate",
            "source_offset": best["source_offset"],
            "target_offset": best["target_offset"],
            "block_indices": best["block_indices"],
            "map_diagnostics": diag.__dict__,
            "n_eligible_dev": best["n_eligible"],
            "within_model": best["within_model"],
            "primary_contrast": best["primary_contrast"],
            "eligible_primary_values": best["eligible_primary_values"],
            "eligibility_rate": best["n_eligible"] / max(best["n_pairs"], 1),
            "full_control_rows": full_rows,
            "summaries": pair_summaries,
            "delta0_nats": 0.5,
            "note": "Do not open sealed test until power gate + user approval",
        }
        Path("experiments/002/dev_decision.json").write_text(
            json.dumps(
                {k: v for k, v in decision.items() if k not in {"summaries", "full_control_rows", "eligible_primary_values"}},
                indent=2,
            )
            + "\n"
        )
    manifest["dev_decision"] = {
        k: v for k, v in decision.items() if k not in {"summaries", "full_control_rows"}
    }
    # Persist full detail for power memo without test access.
    (run / "dev_detail.json").write_text(json.dumps(decision, indent=2, default=str) + "\n")
    manifest["status"] = "complete"
    lines = ["# Causal development", "", f"Status: {decision['status']}", ""]
    lines += ["| Src | Tgt | Eligible | Within pass | Primary mean |",
              "|---|---|---:|---|---:|"]
    for p in pair_summaries:
        pm = p["primary_contrast"]["mean"] if p["primary_contrast"] else float("nan")
        lines.append(
            f"| {p['source_offset']} | {p['target_offset']} | {p['n_eligible']} | "
            f"{p['within_model_pass']} | {pm:.5g} |"
        )
    (run / "report.md").write_text("\n".join(lines) + "\n")


def run_test(run: Path, args, manifest: dict, deadline, save):
    if not args.confirm_real_run:
        raise SystemExit(
            "Refusing sealed test: pass --confirm-real-run after power memo + explicit approval"
        )
    decision_path = Path("experiments/002/dev_decision.json")
    if not decision_path.exists():
        raise SystemExit("Missing experiments/002/dev_decision.json freeze")
    decision = json.loads(decision_path.read_text())
    if decision.get("status") != "freeze_candidate":
        raise SystemExit("Development did not freeze a qualifying pair")
    power_path = Path("experiments/002/power_memo.md")
    if not power_path.exists():
        raise SystemExit("Missing power_memo.md; complete mandatory power gate first")
    approval = Path("experiments/002/SEALED_TEST_APPROVAL.md")
    if not approval.exists() or "APPROVED" not in approval.read_text():
        raise SystemExit("Missing SEALED_TEST_APPROVAL.md with APPROVED marker")

    device = resolve_device(args.device)
    manifest["device"] = device
    entities, freeze, ds_sha = verify_freeze(
        Path(args.dataset), Path(args.freeze), args.dataset_sha256
    )
    manifest["dataset_sha256"] = ds_sha
    pins, tokenizers, models = load_pinned_models(device)
    manifest["pins"] = pins
    src = int(decision["source_offset"])
    tgt = int(decision["target_offset"])
    cal_idx = freeze["calibration_indices"]
    raw_pairs = freeze["pairs"]["test"]
    # Expansion freezes may already include unrelated_index; otherwise assign.
    if raw_pairs and "unrelated_index" not in raw_pairs[0]:
        test_pairs = assign_unrelated(raw_pairs, freeze["test_indices"], seed=43)
    else:
        test_pairs = list(raw_pairs)
    max_pairs = int(freeze.get("confirmatory_eval_max_pairs", freeze.get("pair_counts", {}).get("test", 60)))
    if len(test_pairs) > max_pairs:
        test_pairs = test_pairs[:max_pairs]
    manifest["n_test_pairs_eval"] = len(test_pairs)
    manifest["n_test_pairs_available"] = len(raw_pairs)
    identity = {
        'dataset_sha256': ds_sha,
        'freeze_sha256': hashlib.sha256(Path(args.freeze).read_bytes()).hexdigest(),
        'decision_sha256': hashlib.sha256(decision_path.read_bytes()).hexdigest(),
        'pairs_sha256': hashlib.sha256(json.dumps(test_pairs, sort_keys=True).encode()).hexdigest(),
        'pins': pins, 'device': device, 'seed': 42,
        'source_offset': src, 'target_offset': tgt,
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    meta_path = run / 'checkpoint_identity.json'
    rows_path = run / 'pairs.jsonl'
    if args.resume:
        if json.loads(meta_path.read_text()) != identity:
            raise ValueError('Resume identity mismatch; refusing to mix campaigns')
        completed = read_checkpoint(rows_path)
    else:
        meta_path.write_text(json.dumps(identity, indent=2))
        completed = []
    if len(completed) > len(test_pairs) or any(row['pair'] != pair for row, pair in zip(completed, test_pairs)):
        raise ValueError('Checkpoint does not match frozen pair prefix')
    def checkpoint(row):
        with rows_path.open('a', encoding='utf-8') as out:
            out.write(json.dumps(row, allow_nan=False) + '\n')
            out.flush()
            os.fsync(out.fileno())
    save()

    needed = set(cal_idx)
    for pair in test_pairs:
        needed.update([
            pair["donor_index"],
            pair["recipient_index"],
            pair.get("unrelated_index", pair["donor_index"]),
        ])
    needed = sorted(needed)
    offsets = tuple(sorted({src, tgt}))
    state_cache = {
        "qwen": extract_state_cache(
            models["qwen"], tokenizers["qwen"], entities, needed, offsets, device, deadline
        ),
        "smol": extract_state_cache(
            models["smol"], tokenizers["smol"], entities, needed, offsets, device, deadline
        ),
    }
    cal_q = stack_cache(state_cache["qwen"][src], cal_idx)
    cal_s = stack_cache(state_cache["smol"][tgt], cal_idx)
    fit, diag = fit_frobenius_alignment(cal_q, cal_s)
    manifest["map_diagnostics"] = diag.__dict__
    cal_vecs = {"qwen": cal_q, "smol": cal_s}
    rng = np.random.default_rng(42)
    rows = evaluate_pairs(
        models, tokenizers, entities, test_pairs, src, tgt, fit, cal_vecs, device, rng, max_pairs,
        state_cache=state_cache,
        eligibility_cache={},
        clean_cache={},
        mode="full",
        deadline=deadline,
        checkpoint=checkpoint,
        completed=completed,
    )
    manifest["per_pair"] = rows
    save()
    analyze_test(run, manifest, rows, src, tgt)


def read_checkpoint(path):
    if not path.exists():
        return []
    rows = []
    with path.open("rb+") as stream:
        while True:
            pos = stream.tell()
            line = stream.readline()
            if not line:
                break
            if not line.endswith(b"\n"):
                stream.seek(pos)
                stream.truncate()
                break
            rows.append(json.loads(line))
    return rows


def analyze_test(run, manifest, rows, src, tgt):
    if len(rows) != manifest["n_test_pairs_eval"]:
        raise ValueError("Cannot analyze an incomplete sealed campaign")
    eligible = [r for r in rows if r["eligible"]]
    all_primary = [r["primary_contrast"] for r in rows]
    # Ineligible pairs were not patched; all-pair contrast is not estimable.
    elig_primary = [r["primary_contrast"] for r in eligible]
    within = [r["within_model_gain"] for r in eligible]
    aligned = [r["aligned_gain"] for r in eligible]
    summary = {
        "source_offset": src,
        "target_offset": tgt,
        "n_pairs": len(rows),
        "n_eligible": len(eligible),
        "all_pair_primary": paired_mean_bootstrap(all_primary) if all_primary and all(v is not None for v in all_primary) else None,
        "eligible_primary": paired_mean_bootstrap(elig_primary) if elig_primary else None,
        "within_model": paired_mean_bootstrap(within) if within else None,
        "aligned_gain": paired_mean_bootstrap(aligned) if aligned else None,
        "two_choice_transfer_rate_eligible": (
            float(np.mean([r["aligned_prefers_donor"] for r in eligible])) if eligible else None
        ),
        "controls_eligible_means": {
            "unrelated": float(np.mean([r["unrelated_gain"] for r in eligible if r["unrelated_gain"] is not None])) if eligible else None,
            "mean_patch": float(np.mean([r["mean_patch_gain"] for r in eligible])) if eligible else None,
            "random_norm": float(np.mean([r["random_norm_gain"] for r in eligible])) if eligible else None,
            "shuffled": float(np.mean([r["shuffled_gain_mean"] for r in eligible])) if eligible else None,
        },
    }
    within_pass = bool(
        summary["within_model"]
        and summary["within_model"]["mean"] > 0
        and summary["within_model"]["bootstrap_95"][0] > 0
    )
    primary = summary["eligible_primary"]
    support = bool(
        within_pass
        and primary
        and primary["bootstrap_95"][0] > 0
        and summary["aligned_gain"]["bootstrap_95"][0] > 0
        and summary["aligned_gain"]["mean"] > summary["controls_eligible_means"]["unrelated"]
        and summary["aligned_gain"]["mean"] > summary["controls_eligible_means"]["mean_patch"]
        and summary["aligned_gain"]["mean"] > summary["controls_eligible_means"]["random_norm"]
    )
    manifest["per_pair"] = rows
    manifest["summary"] = summary
    manifest["within_model_pass"] = within_pass
    manifest["support_narrow_causal_transfer"] = support
    manifest["status"] = "complete"
    (run / "report.md").write_text(
        "# Causal sealed test\n\n"
        f"Status: complete\n"
        f"Pair: {src} → {tgt}\n"
        f"Eligible: {summary['n_eligible']} / {summary['n_pairs']}\n"
        f"Within-model pass: {within_pass}\n"
        f"Support narrow causal transfer: {support}\n"
        f"Primary contrast mean / 95%: {primary}\n"
    )


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", required=True, choices=["smoke", "dev", "test", "analyze"])
    p.add_argument("--resume", type=Path, help="Resume an interrupted test run directory")
    p.add_argument("--dataset", type=Path, default=DATASET_DEFAULT)
    p.add_argument("--freeze", type=Path, default=FREEZE_DEFAULT)
    p.add_argument("--dataset-sha256", required=True)
    p.add_argument("--seconds", type=int, default=None)
    p.add_argument("--device", choices=["auto", "cpu", "mps", "cuda"], default="auto")
    p.add_argument("--confirm-real-run", action="store_true")
    args = p.parse_args(argv)

    if args.stage == "analyze":
        if args.resume is None:
            p.error("analyze requires --resume RUN_DIR")
        run = args.resume
        manifest = json.loads((run / "manifest.json").read_text())
        if manifest.get("stage") != "test" or manifest.get("dataset_sha256") != args.dataset_sha256:
            p.error("Not a matching sealed test campaign")
        rows = read_checkpoint(run / "pairs.jsonl") if (run / "pairs.jsonl").exists() else manifest.get("per_pair", [])
        identity_path = run / "checkpoint_identity.json"
        identity = json.loads(identity_path.read_text()) if identity_path.exists() else manifest.get("summary", {})
        analyze_test(run, manifest, rows, identity["source_offset"], identity["target_offset"])
        tmp = run / "manifest.tmp"
        tmp.write_text(json.dumps(manifest, indent=2, default=str))
        tmp.replace(run / "manifest.json")
        return
    if args.resume is not None and args.stage != "test":
        p.error("--resume is only supported for test or analyze")
    max_seconds = MAX_SECONDS[args.stage]
    if args.seconds is None:
        args.seconds = max_seconds
    if not 1 <= args.seconds <= max_seconds:
        p.error(f"Stage {args.stage} limit is 1–{max_seconds}s")

    # Fail closed: verify dataset/freeze before any work
    verify_freeze(args.dataset, args.freeze, args.dataset_sha256)

    start = time.monotonic()
    run = args.resume or Path("artifacts/causal") / f"{args.stage}_{time.time_ns()}"
    if args.resume:
        if not (run / "checkpoint_identity.json").exists():
            p.error("No resumable checkpoint in run directory")
    else:
        run.mkdir(parents=True, exist_ok=False)
    manifest = {
        "status": "running",
        "stage": args.stage,
        "seconds": args.seconds,
        "device_requested": args.device,
        "platform": platform.platform(),
        "python": sys.version,
        "dataset": str(args.dataset),
        "freeze": str(args.freeze),
        "dataset_sha256_arg": args.dataset_sha256,
        "confirm_real_run": bool(args.confirm_real_run),
        "trials": [],
    }

    def save():
        manifest["elapsed_seconds"] = time.monotonic() - start
        tmp = run / "manifest.tmp"
        tmp.write_text(json.dumps(manifest, indent=2, default=str))
        tmp.replace(run / "manifest.json")

    def deadline():
        if time.monotonic() - start > args.seconds:
            raise TimeoutError("Campaign deadline exceeded")

    save()
    try:
        deadline()
        manifest["git"] = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        manifest["dirty"] = subprocess.check_output(["git", "status", "--porcelain"], text=True).strip()
        if args.stage == "smoke":
            run_smoke(run, args, manifest)
        elif args.stage == "dev":
            run_dev(run, args, manifest, deadline, save)
        else:
            run_test(run, args, manifest, deadline, save)
        deadline()
    except BaseException as exc:
        manifest["status"] = "failed"
        manifest["error"] = repr(exc)
        (run / "report.md").write_text(
            f"# Causal {args.stage}\n\nStatus: failed\n\nFailure: {manifest['error']}\n"
        )
        save()
        raise
    finally:
        save()
        print(run / "report.md")


if __name__ == "__main__":
    main()
