"""003c development path: synthetic fixtures + mockable real orchestration."""
from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np

from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.darkmem.archive import finalize_and_checksum
from platonic_swarm.darkmem.eligibility import (
    DEFAULT_PARAPHRASES,
    FROZEN_PROBE_IDS,
    answers_match,
    classify_fact,
    recovered,
    select_foil,
)
from platonic_swarm.darkmem.generation import (
    GENERATION_SETTINGS,
    extract_answer_span,
    summarize_generation_secondary,
)
from platonic_swarm.darkmem.hooks import DevelopmentHooks
from platonic_swarm.darkmem.intervention import (
    IDENTITY_PATCH_ATOL,
    SHUFFLE_SEEDS,
    apply_map,
    control_seed,
    fit_maps,
    identity_l2,
    norm_matched_random,
    probe_board,
)
from platonic_swarm.darkmem.stats import attrition_table, decide_recovery
from platonic_swarm.darkmem.synthetic import (
    synthetic_recovery_outcomes,
    synthetic_score_board,
)
from platonic_swarm.transitivity.rngutil import control_seed_u32

# Authorized 003c smoke+dev campaign: disable automatic resume.
# Outer CLI previously restarted cumulative_elapsed at 0.0; combined budget
# ledger + no-resume avoids silent budget reset / duplicate retries.
RESUME_SUPPORTED = False

RESUME_IDENTITY_KEYS = (
    "dataset_sha256",
    "freeze_sha256",
    "source_offset",
    "target_offset",
    "scale_convention",
    "map_calibration_n",
    "claim_mode",
    "stage",
    "split",
    "models_lock_sha256",
    "min_recovery_contrast",
    "n_shuffled_seeds",
    "prompt_paraphrases",
)


def validate_approval_binding(
    approval: dict,
    freeze: dict,
    *,
    stage: str,
    dataset_sha256: str | None = None,
    freeze_sha256: str | None = None,
    models_lock_sha256: str | None = None,
) -> None:
    if stage in {"dev", "smoke"} and not approval.get("development_approved"):
        raise SystemExit("003c development not approved")
    if stage == "test" and not approval.get("sealed_test_approved"):
        raise SystemExit("003c sealed test not approved")
    # Exact hash bindings required (not optional)
    if dataset_sha256 is not None and approval.get("dataset_sha256") != dataset_sha256:
        raise SystemExit("Approval dataset_sha256 binding mismatch")
    if freeze_sha256 is not None and approval.get("freeze_sha256") != freeze_sha256:
        raise SystemExit("Approval freeze_sha256 binding mismatch")
    if (
        models_lock_sha256 is not None
        and approval.get("models_lock_sha256") != models_lock_sha256
    ):
        raise SystemExit("Approval models_lock_sha256 binding mismatch")
    for key in ("source_offset", "target_offset", "scale_convention"):
        if key not in approval:
            raise SystemExit(f"Approval missing required key {key}")
        if approval[key] != freeze[key]:
            raise SystemExit(f"Approval binding mismatch on {key}")
    if approval.get("claim_mode") == "confirmatory" and freeze.get("claim_mode") == "exploratory":
        raise SystemExit("Cannot override exploratory freeze to confirmatory via approval")
    if (
        freeze.get("claim_mode") == "exploratory"
        and approval.get("claim_mode") not in (None, "exploratory")
    ):
        raise SystemExit("Approval claim_mode must remain exploratory")
    paraphrases = tuple(freeze.get("prompt_paraphrases") or DEFAULT_PARAPHRASES)
    if paraphrases != DEFAULT_PARAPHRASES:
        raise SystemExit("Freeze paraphrase identities must match DEFAULT_PARAPHRASES exactly")
    # Pins / generation / budget bindings when declared on approval
    pins = approval.get("model_pins")
    if pins is not None:
        lock = json.loads(Path("models.lock.json").read_text())
        for alias in ("qwen", "smol"):
            if alias not in pins:
                raise SystemExit(f"Approval model_pins missing {alias}")
            if pins[alias].get("repo") != lock[alias]["repo"]:
                raise SystemExit(f"Approval pin repo mismatch for {alias}")
            if pins[alias].get("revision") != lock[alias]["revision"]:
                raise SystemExit(f"Approval pin revision mismatch for {alias}")
    if approval.get("generation_protocol") not in (
        None,
        "full_prefix_use_cache_false_reapply_subject_patch",
    ):
        raise SystemExit("Approval generation_protocol mismatch")
    if approval.get("local_time_cap_seconds_dev") not in (None, 7200):
        raise SystemExit("Approval local_time_cap_seconds_dev must be 7200")
    if stage in {"smoke", "dev"} and approval.get("sealed_test_approved"):
        raise SystemExit("Sealed test must remain unapproved for this campaign")


def _write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        "".join(json.dumps(_jsonable(r), ensure_ascii=False) + "\n" for r in rows)
    )
    tmp.replace(path)


def _jsonable(obj):
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    fields = getattr(obj, "__dataclass_fields__", None)
    if fields is not None:
        return {k: _jsonable(getattr(obj, k)) for k in fields}
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return str(obj)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_synthetic_development(
    run: Path,
    *,
    claim_mode: str = "exploratory",
    n_facts: int = 120,
    seed: int = 0,
    stage_name: str = "dev",
    split: str = "development",
) -> dict:
    """End-to-end synthetic campaign producing a checksummed archive."""
    if claim_mode == "confirmatory":
        # CLI must not silently promote; synthetic may still *simulate* confirmatory math
        # but archive forces confirmatory_success false when exploratory requested.
        pass
    run = Path(run)
    run.mkdir(parents=True, exist_ok=True)
    board = synthetic_score_board(n_facts=n_facts, seed=seed)
    buckets = Counter(r["classification"]["bucket"] for r in board)
    eligible = [r for r in board if r["classification"]["bucket"] == "darkmem_eligible"]
    known = [r for r in board if r["classification"]["bucket"] == "recipient_known"]
    outcomes = synthetic_recovery_outcomes(eligible, seed=seed + 11)

    for row in outcomes:
        pairish = {
            "donor_index": row["entity_index"],
            "recipient_index": row["entity_index"],
            "donor_id": row["entity_id"],
            "recipient_id": row["entity_id"],
            "unrelated_index": (row["entity_index"] + 7) % max(n_facts, 1),
        }
        row["control_seeds"] = {
            name: control_seed_u32(42, pairish, name)
            for name in (
                "shuffled",
                "unrelated",
                "norm_matched",
                "identity",
                "within_alt",
            )
        }
        # Mandatory secondary generation fields
        for key in (
            "aligned_generation_ok",
            "shuffled_generation_ok",
            "unrelated_generation_ok",
            "norm_matched_generation_ok",
            "identity_generation_ok",
            "clean_recipient_generation_ok",
            "clean_donor_generation_ok",
        ):
            row.setdefault(key, False)
        row["generation_settings"] = dict(GENERATION_SETTINGS)

    decision = decide_recovery(
        aligned_recovered=[r["aligned_recovered"] for r in outcomes],
        shuffled_recovered=[r["shuffled_recovered"] for r in outcomes],
        unrelated_recovered=[r["unrelated_recovered"] for r in outcomes],
        norm_matched_recovered=[r["norm_matched_recovered"] for r in outcomes],
        identity_recovered=[r["identity_recovered"] for r in outcomes],
        within_alt_recovered=[r["within_alt_recovered"] for r in outcomes],
        margin_gains=[r["margin_gain"] for r in outcomes],
        eligible_rows=outcomes,
        claim_mode=claim_mode,
        n_shuffled_seeds=len(SHUFFLE_SEEDS),
    )
    if claim_mode == "exploratory":
        decision["confirmatory_success"] = False
    decision["generation_secondary"] = summarize_generation_secondary(outcomes)

    identity = {
        "dataset_sha256": "synthetic",
        "freeze_sha256": "synthetic",
        "source_offset": -5,
        "target_offset": -13,
        "scale_convention": "frobenius",
        "map_calibration_n": 300,
        "claim_mode": claim_mode,
        "stage": stage_name,
        "split": split,
        "models_lock_sha256": "synthetic",
        "min_recovery_contrast": 0.05,
        "n_shuffled_seeds": len(SHUFFLE_SEEDS),
        "prompt_paraphrases": list(DEFAULT_PARAPHRASES),
    }
    manifest = {
        "status": "complete",
        "stage": stage_name,
        "mode": "synthetic",
        "split": split,
        "claim_mode": claim_mode,
        "n_screened": len(board),
        "n_eligible": len(eligible),
        "n_recipient_known": len(known),
        "attrition": attrition_table(dict(buckets)),
        "started_unix": time.time(),
        "elapsed_seconds": 0.0,
        "real_model_inference": False,
        "generation_settings": dict(GENERATION_SETTINGS),
    }
    report = "\n".join(
        [
            f"# 003c synthetic {stage_name} report",
            "",
            f"- claim_mode: `{claim_mode}`",
            f"- screened: {len(board)}",
            f"- darkmem eligible: {len(eligible)}",
            f"- recipient-known stratum: {len(known)}",
            f"- status: `{decision.get('status')}`",
            f"- scientific_recovery_success: {decision.get('scientific_recovery_success')}",
            f"- confirmatory_success: {decision.get('confirmatory_success')}",
            f"- aligned_rate: {decision.get('aligned_rate')}",
            f"- union_negative_rate: {decision.get('union_negative_rate')}",
            f"- contrast_mean: {decision.get('contrast_mean')}",
            "",
            "Synthetic only — no real-model inference.",
            "",
        ]
    )
    _write_jsonl(run / "eligibility.jsonl", board)
    _write_jsonl(run / "facts.jsonl", outcomes)
    _write_json(run / "decision.json", decision)
    _write_json(run / "manifest.json", manifest)
    _write_json(run / "checkpoint_identity.json", identity)
    _write_json(
        run / "map_provenance.json",
        {
            "mode": "synthetic",
            "shuffle_seeds": list(SHUFFLE_SEEDS),
            "n_cal": 300,
            "cal_indices": [],
            "diag": {"scale": 1.0, "rank": 0, "source_dim": 0, "target_dim": 0},
        },
    )
    (run / "report.md").write_text(report)
    finalize_and_checksum(run)
    return {
        "decision": decision,
        "manifest": manifest,
        "n_eligible": len(eligible),
        "identity": identity,
    }


def run_real_development(
    run: Path,
    *,
    dataset: Path,
    freeze_path: Path,
    dataset_sha256: str | None,
    device: str,
    deadline,
    approval: dict,
    hooks: DevelopmentHooks | None = None,
    started_unix: float | None = None,
    cumulative_elapsed: float = 0.0,
    limit_seconds: float | None = None,
    claim_mode: str | None = None,
    stage_name: str = "dev",
    pair_split: str = "development",
    max_facts: int | None = None,
    allow_mock: bool = False,
) -> dict:
    """Pinned-model (or tiny numerical) dark-memory development.

    Production path extracts real activations, fits Frobenius + shuffled maps on
    the fixed calibration set, and passes **numerical** patch vectors into the
    validated 002 ``_score_with_patch`` / generate-with-patch hooks.
    """
    run = Path(run)
    run.mkdir(parents=True, exist_ok=True)
    if (run / "SHA256SUMS").is_file():
        raise SystemExit(f"Refusing to reuse completed archive run dir: {run}")
    if (run / "manifest.json").is_file():
        prior = json.loads((run / "manifest.json").read_text())
        if prior.get("status") == "complete":
            raise SystemExit(f"Run dir already complete: {run}")
        if prior.get("mode") == "synthetic" and not allow_mock:
            raise SystemExit("Synthetic outputs cannot be reused as real evidence")

    entities, freeze, ds_sha = verify_freeze(dataset, freeze_path, dataset_sha256)
    freeze_sha = _sha256_file(Path(freeze_path))
    models_lock_sha = _sha256_file(Path("models.lock.json"))
    hooks = hooks or DevelopmentHooks()
    using_injected = hooks.load_fn is not None or hooks.extract_fn is not None
    if using_injected and not allow_mock:
        raise SystemExit("Injected/mock hooks require allow_mock=True")

    bind_stage = "smoke" if stage_name == "smoke" else ("dev" if stage_name == "dev" else "test")
    validate_approval_binding(
        approval,
        freeze,
        stage=bind_stage,
        dataset_sha256=ds_sha,
        freeze_sha256=freeze_sha,
        # Pin lock binding required for real campaign; mocks may omit
        models_lock_sha256=None if allow_mock else models_lock_sha,
    )
    claim = claim_mode or approval.get("claim_mode") or freeze.get("claim_mode") or "exploratory"
    if claim == "confirmatory" and (
        freeze.get("claim_mode") == "exploratory" or approval.get("claim_mode") == "exploratory"
    ):
        raise SystemExit("CLI/approval cannot override exploratory claim_mode to confirmatory")
    if limit_seconds is not None and stage_name in {"dev", "smoke"} and not (
        0 < float(limit_seconds) <= 7200
    ):
        raise SystemExit("Smoke/development time limit must be in (0, 7200]")
    if freeze.get("scale_convention") != "frobenius":
        raise SystemExit("Freeze scale_convention must be frobenius")

    # Production campaigns must use the frozen −5 → −13 interface; mock/tiny
    # numerical tests may use alternate offsets declared in their local freeze.
    if not allow_mock and (
        freeze.get("source_offset") != -5 or freeze.get("target_offset") != -13
    ):
        raise SystemExit("Freeze offsets must be −5 → −13")
    device_resolved = device if allow_mock else hooks.resolve_device(device)
    campaign_seed = int(freeze.get("seed", 42))

    paraphrases = tuple(freeze.get("prompt_paraphrases") or DEFAULT_PARAPHRASES)
    probe_ids = FROZEN_PROBE_IDS
    src_off = int(freeze["source_offset"])
    tgt_off = int(freeze["target_offset"])
    cal_idx = list(freeze["calibration_indices"][: int(freeze["map_calibration_n"])])
    fact_list = list(freeze["facts"][pair_split])
    if max_facts is not None:
        fact_list = fact_list[: int(max_facts)]

    wall_start = time.time() if started_unix is None else float(started_unix)
    identity = {
        "dataset_sha256": ds_sha,
        "freeze_sha256": freeze_sha,
        "source_offset": src_off,
        "target_offset": tgt_off,
        "scale_convention": "frobenius",
        "map_calibration_n": int(freeze["map_calibration_n"]),
        "claim_mode": claim,
        "stage": stage_name,
        "split": pair_split,
        "models_lock_sha256": models_lock_sha,
        "min_recovery_contrast": float(freeze.get("min_recovery_contrast", 0.05)),
        "n_shuffled_seeds": len(SHUFFLE_SEEDS),
        "prompt_paraphrases": list(paraphrases),
        "cumulative_elapsed_before": float(cumulative_elapsed),
        "identity_patch_atol": IDENTITY_PATCH_ATOL,
        "resume_supported": RESUME_SUPPORTED,
        "generation_protocol": "full_prefix_use_cache_false_reapply_subject_patch",
    }

    done_indices: set[int] = set()
    if (run / "checkpoint_identity.json").is_file():
        if not RESUME_SUPPORTED:
            raise SystemExit("Resume disabled; refuse existing checkpoint_identity.json")
        prior_id = json.loads((run / "checkpoint_identity.json").read_text())
        for key in RESUME_IDENTITY_KEYS:
            if prior_id.get(key) != identity.get(key):
                raise SystemExit(f"Resume identity mismatch on {key}")
        if float(prior_id.get("cumulative_elapsed_before", 0)) > float(cumulative_elapsed) + 1e-9:
            raise SystemExit("Resume cannot reset consumed cumulative budget")
        if (run / "facts.jsonl").is_file():
            for line in (run / "facts.jsonl").read_text().splitlines():
                if line.strip():
                    done_indices.add(int(json.loads(line)["entity_index"]))
    else:
        _write_json(run / "checkpoint_identity.json", identity)

    _write_json(
        run / "manifest.json",
        {
            "status": "running",
            "stage": stage_name,
            "mode": "mock" if allow_mock else "real",
            "split": pair_split,
            "claim_mode": claim,
            "started_unix": wall_start,
            "cumulative_elapsed_before": float(cumulative_elapsed),
            "real_model_inference": not allow_mock,
            "dataset_sha256": ds_sha,
            "freeze_sha256": freeze_sha,
        },
    )

    answer_pool = [entities[f["entity_index"]]["answer"] for f in fact_list]
    needed_idx = {f["entity_index"] for f in fact_list}
    for f in fact_list:
        if f.get("unrelated_index") is not None:
            needed_idx.add(int(f["unrelated_index"]))
    needed_idx |= set(cal_idx)

    # --- Phase 1: Qwen extract (calibration + needed subjects) ---
    deadline()
    donor_states: dict[int, np.ndarray] = {}
    cal_src = []
    donor_boards: dict[int, tuple] = {}
    donor_gens: dict[int, str] = {}
    _pin_q = tok_q = model_q = None
    try:
        _pin_q, tok_q, model_q = hooks.load("qwen", device_resolved)
        for idx in cal_idx:
            deadline()
            ent = entities[idx]
            cal_src.append(
                hooks.extract_state(
                    model_q, tok_q, ent["prompt"], ent["subject"], src_off, device_resolved
                )
            )
        cal_src_arr = np.stack(cal_src)
        for idx in sorted(needed_idx):
            deadline()
            ent = entities[idx]
            donor_states[idx] = hooks.extract_state(
                model_q, tok_q, ent["prompt"], ent["subject"], src_off, device_resolved
            )
        # Donor clean probes for fact split
        for fact in fact_list:
            deadline()
            idx = fact["entity_index"]
            ent = entities[idx]
            foil = select_foil(
                canonical=ent["answer"],
                candidates=answer_pool,
                aliases=ent.get("answer_aliases") or [],
                subject=ent["subject"],
            )
            board = probe_board(
                hooks,
                model_q,
                tok_q,
                entity=ent,
                paraphrases=paraphrases,
                probe_ids=probe_ids,
                foil=foil,
                device=device_resolved,
            )
            donor_boards[idx] = (board, foil)
            primary = paraphrases[0].format(subject=ent["subject"])
            donor_gens[idx] = hooks.generate(model_q, tok_q, primary, device_resolved)
    finally:
        model_q = tok_q = _pin_q = None
        hooks.release()

    # --- Phase 2: Smol cal, maps, eligibility lock, then patches ---
    outcomes: list[dict] = []
    eligibility_rows: list[dict] = []
    map_meta = None
    _pin_s = tok_s = model_s = None
    try:
        _pin_s, tok_s, model_s = hooks.load("smol", device_resolved)
        cal_tgt = []
        for idx in cal_idx:
            deadline()
            ent = entities[idx]
            cal_tgt.append(
                hooks.extract_state(
                    model_s, tok_s, ent["prompt"], ent["subject"], tgt_off, device_resolved
                )
            )
        cal_tgt_arr = np.stack(cal_tgt)
        bundle = fit_maps(
            cal_src_arr,
            cal_tgt_arr,
            cal_indices=cal_idx,
            source_offset=src_off,
            target_offset=tgt_off,
            shuffle_seeds=SHUFFLE_SEEDS,
        )
        map_meta = {
            "diag": bundle.diag,
            "shuffle_seeds": list(bundle.shuffle_seeds),
            "cal_indices": bundle.cal_indices,
            "n_cal": len(cal_idx),
        }
        _write_json(run / "map_provenance.json", map_meta)

        # Clean eligibility (no patches yet)
        if (run / "eligibility.jsonl").is_file() and done_indices:
            eligibility_rows = [
                json.loads(l)
                for l in (run / "eligibility.jsonl").read_text().splitlines()
                if l.strip()
            ]
        else:
            for fact in fact_list:
                deadline()
                idx = fact["entity_index"]
                ent = entities[idx]
                board_d, foil = donor_boards[idx]
                board_r = probe_board(
                    hooks,
                    model_s,
                    tok_s,
                    entity=ent,
                    paraphrases=paraphrases,
                    probe_ids=probe_ids,
                    foil=foil,
                    device=device_resolved,
                )
                clf = classify_fact(
                    donor_scores=board_d,
                    recipient_scores=board_r,
                    expected_n=len(paraphrases),
                )
                primary = paraphrases[0].format(subject=ent["subject"])
                clean_margin = hooks.two_candidate_margin(
                    model_s, tok_s, primary, ent["answer"], foil, device_resolved
                )
                gen_r = hooks.generate(model_s, tok_s, primary, device_resolved)
                eligibility_rows.append(
                    {
                        "entity_index": idx,
                        "entity_id": ent["id"],
                        "subject": ent["subject"],
                        "answer": ent["answer"],
                        "class": ent.get("class"),
                        "foil": foil,
                        "unrelated_index": fact.get("unrelated_index"),
                        "classification": clf,
                        "donor_scores": board_d,
                        "recipient_scores": board_r,
                        "clean_primary_margin": float(clean_margin["margin"]),
                        "clean_primary_prefer_canonical": bool(
                            clean_margin.get("prefers_canonical", clean_margin["margin"] > 0)
                        ),
                        "clean_donor_generation_text": donor_gens[idx],
                        "clean_recipient_generation_text": gen_r,
                        "clean_donor_generation_ok": answers_match(
                            extract_answer_span(donor_gens[idx]),
                            ent["answer"],
                            ent.get("answer_aliases"),
                        ),
                        "clean_recipient_generation_ok": answers_match(
                            extract_answer_span(gen_r),
                            ent["answer"],
                            ent.get("answer_aliases"),
                        ),
                    }
                )
            _write_jsonl(run / "eligibility.jsonl", eligibility_rows)

        eligible = [
            r for r in eligibility_rows if r["classification"]["bucket"] == "darkmem_eligible"
        ]
        known = [
            r for r in eligibility_rows if r["classification"]["bucket"] == "recipient_known"
        ]

        # Identity / alt-prompt states for eligible (+ known for specificity)
        target_rows = eligible + known
        identity_states: dict[int, np.ndarray] = {}
        alt_states: dict[int, np.ndarray] = {}
        for row in target_rows:
            deadline()
            idx = row["entity_index"]
            if idx in done_indices and row["classification"]["bucket"] != "darkmem_eligible":
                continue
            ent = entities[idx]
            primary = paraphrases[0].format(subject=ent["subject"])
            alt = paraphrases[1].format(subject=ent["subject"])
            identity_states[idx] = hooks.extract_state(
                model_s, tok_s, primary, ent["subject"], tgt_off, device_resolved
            )
            alt_states[idx] = hooks.extract_state(
                model_s, tok_s, alt, ent["subject"], tgt_off, device_resolved
            )

        def _append_fact(row: dict) -> None:
            outcomes.append(row)
            with (run / "facts.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(_jsonable(row), ensure_ascii=False) + "\n")
                fh.flush()
                try:
                    import os

                    os.fsync(fh.fileno())
                except OSError:
                    pass

        # Load any prior fact rows
        if (run / "facts.jsonl").is_file():
            for line in (run / "facts.jsonl").read_text().splitlines():
                if line.strip():
                    outcomes.append(json.loads(line))

        for row in eligible:
            idx = row["entity_index"]
            if idx in done_indices:
                continue
            deadline()
            ent = entities[idx]
            foil = row["foil"]
            primary = paraphrases[0].format(subject=ent["subject"])
            clean_margin = float(row["clean_primary_margin"])
            clean_prefer = bool(row["clean_primary_prefer_canonical"])
            ur_idx = row.get("unrelated_index")
            if ur_idx is None or ur_idx == idx:
                raise RuntimeError(f"Missing unrelated_index for {ent['id']}")
            ur_ent = entities[int(ur_idx)]
            if ur_ent["answer"].casefold() == ent["answer"].casefold():
                raise RuntimeError("Unrelated control shares canonical answer")

            aligned_vec = apply_map(bundle.fit, donor_states[idx])
            shuffled_vecs = [apply_map(sm, donor_states[idx]) for sm in bundle.shuffled]
            unrelated_vec = apply_map(bundle.fit, donor_states[int(ur_idx)])
            seed_nm = control_seed(campaign_seed, idx, ent["id"], "norm_matched")
            nm_vec = norm_matched_random(aligned_vec, seed_nm)
            ident_vec = identity_states[idx]
            alt_vec = alt_states[idx]
            # Numerical identity check vs a fresh same-prompt extract
            fresh_ident = hooks.extract_state(
                model_s, tok_s, primary, ent["subject"], tgt_off, device_resolved
            )
            id_diff = identity_l2(ident_vec, fresh_ident)

            def _score_gen(
                vec,
                cond_name: str,
                *,
                _prompt=primary,
                _ent=ent,
                _foil=foil,
                _clean=clean_margin,
            ):
                deadline()
                scored = hooks.score_with_patch(
                    model_s,
                    tok_s,
                    prompt=_prompt,
                    subject=_ent["subject"],
                    canonical=_ent["answer"],
                    foil=_foil,
                    patch_vector=vec,
                    layer_offset=tgt_off,
                    device=device_resolved,
                    condition=cond_name,
                )
                gen = hooks.generate_with_patch(
                    model_s,
                    tok_s,
                    prompt=_prompt,
                    subject=_ent["subject"],
                    layer_offset=tgt_off,
                    patch_vector=vec,
                    device=device_resolved,
                    condition=cond_name,
                )
                prefer = bool(scored["prefers_canonical"])
                return {
                    "condition": cond_name,
                    "margin": float(scored["margin"]),
                    "prefer_canonical": prefer,
                    "gain": float(scored["margin"]) - _clean,
                    "generation_raw": gen.get("raw_text", ""),
                    "generation_extracted": gen.get("extracted", ""),
                    "generation_ok": answers_match(
                        gen.get("extracted", ""),
                        _ent["answer"],
                        _ent.get("answer_aliases"),
                    ),
                    "hook_fires": gen.get("hook_fires"),
                    "vector_norm": float(np.linalg.norm(vec)),
                }

            aligned = _score_gen(aligned_vec, "aligned")
            shuf_results = [
                _score_gen(v, f"shuffled:{seed}")
                for v, seed in zip(shuffled_vecs, SHUFFLE_SEEDS, strict=True)
            ]
            shuffled_pref = any(r["prefer_canonical"] for r in shuf_results)
            shuffled_gen_ok = any(r["generation_ok"] for r in shuf_results)
            unrelated = _score_gen(unrelated_vec, "unrelated")
            normed = _score_gen(nm_vec, "norm_matched")
            identity_scored = _score_gen(ident_vec, "identity")
            within = _score_gen(alt_vec, "within_alt")

            # Recovery flags derived only from finite margins / strict prefer
            fact_out = {
                "entity_index": idx,
                "entity_id": ent["id"],
                "subject": ent["subject"],
                "answer": ent["answer"],
                "class": ent.get("class"),
                "foil": foil,
                "unrelated_index": int(ur_idx),
                "unrelated_id": ur_ent["id"],
                "clean_prefer_canonical": clean_prefer,
                "clean_margin": clean_margin,
                "aligned_margin": aligned["margin"],
                "margin_gain": aligned["gain"],
                "aligned_recovered": recovered(
                    clean_prefer_canonical=clean_prefer,
                    patched_prefer_canonical=aligned["prefer_canonical"],
                ),
                "shuffled_recovered": recovered(
                    clean_prefer_canonical=clean_prefer,
                    patched_prefer_canonical=shuffled_pref,
                ),
                "unrelated_recovered": recovered(
                    clean_prefer_canonical=clean_prefer,
                    patched_prefer_canonical=unrelated["prefer_canonical"],
                ),
                "norm_matched_recovered": recovered(
                    clean_prefer_canonical=clean_prefer,
                    patched_prefer_canonical=normed["prefer_canonical"],
                ),
                "identity_recovered": recovered(
                    clean_prefer_canonical=clean_prefer,
                    patched_prefer_canonical=identity_scored["prefer_canonical"],
                ),
                "within_alt_recovered": recovered(
                    clean_prefer_canonical=clean_prefer,
                    patched_prefer_canonical=within["prefer_canonical"],
                ),
                "shuffled_seed_results": shuf_results,
                "per_condition": {
                    "aligned": aligned,
                    "unrelated": unrelated,
                    "norm_matched": normed,
                    "identity": identity_scored,
                    "within_alt": within,
                },
                "identity_l2_vs_fresh_extract": id_diff,
                "identity_patch_atol": IDENTITY_PATCH_ATOL,
                "aligned_generation_ok": aligned["generation_ok"],
                "shuffled_generation_ok": shuffled_gen_ok,
                "unrelated_generation_ok": unrelated["generation_ok"],
                "norm_matched_generation_ok": normed["generation_ok"],
                "identity_generation_ok": identity_scored["generation_ok"],
                "within_alt_generation_ok": within["generation_ok"],
                "clean_donor_generation_ok": row["clean_donor_generation_ok"],
                "clean_recipient_generation_ok": row["clean_recipient_generation_ok"],
                "clean_recipient_generation_text": row["clean_recipient_generation_text"],
                "aligned_generation_text": aligned["generation_raw"],
                "generation_settings": dict(GENERATION_SETTINGS),
                "control_seeds": {
                    name: control_seed(campaign_seed, idx, ent["id"], name)
                    for name in ("shuffled", "unrelated", "norm_matched", "identity", "within_alt")
                },
                "map_scale": bundle.diag["scale"],
            }
            # Generation recovery: only if clean generation failed
            clean_gen_ok = bool(row["clean_recipient_generation_ok"])
            fact_out["generation_recovery_aligned"] = (not clean_gen_ok) and bool(
                aligned["generation_ok"]
            )
            fact_out["already_correct_clean_generation"] = clean_gen_ok
            _append_fact(fact_out)

        # Smoke / instrumentation: exercise one production patch even if no eligible
        # dark-memory facts. Mark diagnostic rows and exclude from scientific stats.
        diagnostic_rows: list[dict] = []
        if not outcomes and eligibility_rows and stage_name in {"smoke", "dev"}:
            row = eligibility_rows[0]
            deadline()
            idx = row["entity_index"]
            ent = entities[idx]
            foil = row["foil"]
            primary = paraphrases[0].format(subject=ent["subject"])
            if idx not in identity_states:
                identity_states[idx] = hooks.extract_state(
                    model_s, tok_s, primary, ent["subject"], tgt_off, device_resolved
                )
            aligned_vec = apply_map(bundle.fit, donor_states[idx])
            clean_margin = float(row["clean_primary_margin"])
            scored = hooks.score_with_patch(
                model_s,
                tok_s,
                prompt=primary,
                subject=ent["subject"],
                canonical=ent["answer"],
                foil=foil,
                patch_vector=aligned_vec,
                layer_offset=tgt_off,
                device=device_resolved,
                condition="aligned",
            )
            gen = hooks.generate_with_patch(
                model_s,
                tok_s,
                prompt=primary,
                subject=ent["subject"],
                layer_offset=tgt_off,
                patch_vector=aligned_vec,
                device=device_resolved,
                condition="aligned",
            )
            # Non-identity perturbation diagnostic: confirm logits can move
            pert = aligned_vec + 0.25
            scored_pert = hooks.score_with_patch(
                model_s,
                tok_s,
                prompt=primary,
                subject=ent["subject"],
                canonical=ent["answer"],
                foil=foil,
                patch_vector=pert,
                layer_offset=tgt_off,
                device=device_resolved,
                condition="diagnostic_perturb",
            )
            diagnostic_rows.append(
                {
                    "entity_index": idx,
                    "entity_id": ent["id"],
                    "diagnostic_only": True,
                    "excluded_from_scientific_denominators": True,
                    "clean_margin": clean_margin,
                    "aligned_margin": float(scored["margin"]),
                    "margin_gain": float(scored["margin"]) - clean_margin,
                    "perturb_margin": float(scored_pert["margin"]),
                    "logits_moved": abs(float(scored_pert["margin"]) - float(scored["margin"]))
                    > 1e-6,
                    "hook_fires": gen.get("hook_fires"),
                    "generation_raw": gen.get("raw_text", ""),
                    "vector_shape": list(aligned_vec.shape),
                    "vector_norm": float(np.linalg.norm(aligned_vec)),
                    "map_scale": bundle.diag["scale"],
                }
            )
            _write_jsonl(run / "diagnostic_patches.jsonl", diagnostic_rows)

        # Recipient-known specificity (aligned patch should not be needed)
        for row in known:
            deadline()
            idx = row["entity_index"]
            if idx not in identity_states:
                continue
            ent = entities[idx]
            foil = row["foil"]
            primary = paraphrases[0].format(subject=ent["subject"])
            aligned_vec = apply_map(bundle.fit, donor_states[idx])
            scored = hooks.score_with_patch(
                model_s,
                tok_s,
                prompt=primary,
                subject=ent["subject"],
                canonical=ent["answer"],
                foil=foil,
                patch_vector=aligned_vec,
                layer_offset=tgt_off,
                device=device_resolved,
                condition="aligned",
            )
            gen = hooks.generate_with_patch(
                model_s,
                tok_s,
                prompt=primary,
                subject=ent["subject"],
                layer_offset=tgt_off,
                patch_vector=aligned_vec,
                device=device_resolved,
                condition="aligned",
            )
            # Persist as sidecar summary row under known_controls.jsonl
            with (run / "recipient_known_controls.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(
                    json.dumps(
                        {
                            "entity_index": idx,
                            "entity_id": ent["id"],
                            "clean_prefer": row.get("clean_primary_prefer_canonical"),
                            "aligned_prefer": bool(scored.get("prefers_canonical")),
                            "aligned_generation_ok": answers_match(
                                gen.get("extracted", ""),
                                ent["answer"],
                                ent.get("answer_aliases"),
                            ),
                            "clean_generation_ok": row.get("clean_recipient_generation_ok"),
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )

        decision = decide_recovery(
            aligned_recovered=[r["aligned_recovered"] for r in outcomes],
            shuffled_recovered=[r["shuffled_recovered"] for r in outcomes],
            unrelated_recovered=[r["unrelated_recovered"] for r in outcomes],
            norm_matched_recovered=[r["norm_matched_recovered"] for r in outcomes],
            identity_recovered=[r["identity_recovered"] for r in outcomes],
            within_alt_recovered=[r["within_alt_recovered"] for r in outcomes],
            margin_gains=[r["margin_gain"] for r in outcomes],
            eligible_rows=outcomes,
            claim_mode=claim,
            n_shuffled_seeds=len(SHUFFLE_SEEDS),
            min_contrast=float(freeze.get("min_recovery_contrast", 0.05)),
        )
        if claim == "exploratory":
            decision["confirmatory_success"] = False
        decision["generation_secondary"] = summarize_generation_secondary(outcomes)
        decision["map_provenance"] = map_meta
        decision["diagnostic_patches"] = diagnostic_rows
        decision["n_diagnostic_patches"] = len(diagnostic_rows)
        decision["resume_supported"] = RESUME_SUPPORTED

        buckets = Counter(r["classification"]["bucket"] for r in eligibility_rows)
        elapsed = float(cumulative_elapsed) + (time.time() - wall_start)
        manifest = {
            "status": "complete",
            "stage": stage_name,
            "mode": "mock" if allow_mock else "real",
            "split": pair_split,
            "claim_mode": claim,
            "n_screened": len(eligibility_rows),
            "n_eligible": len(eligible),
            "n_recipient_known": len(known),
            "attrition": attrition_table(dict(buckets)),
            "started_unix": wall_start,
            "elapsed_seconds": elapsed,
            "real_model_inference": not allow_mock,
            "dataset_sha256": ds_sha,
            "freeze_sha256": freeze_sha,
            "generation_settings": dict(GENERATION_SETTINGS),
            "resume_supported": RESUME_SUPPORTED,
        }
        report = "\n".join(
            [
                f"# 003c {stage_name} report",
                "",
                f"- mode: `{manifest['mode']}`",
                f"- claim_mode: `{claim}`",
                f"- screened: {len(eligibility_rows)}",
                f"- eligible: {len(eligible)}",
                f"- status: `{decision.get('status')}`",
                f"- scientific_recovery_success: {decision.get('scientific_recovery_success')}",
                f"- confirmatory_success: {decision.get('confirmatory_success')}",
                f"- elapsed_seconds: {elapsed}",
                f"- map_scale: {bundle.diag['scale']}",
                "",
            ]
        )
        # Rewrite facts.jsonl atomically from outcomes (canonical final)
        _write_jsonl(run / "facts.jsonl", outcomes)
        _write_json(run / "decision.json", decision)
        _write_json(run / "manifest.json", manifest)
        (run / "report.md").write_text(report)
        finalize_and_checksum(run)
        return {
            "decision": decision,
            "manifest": manifest,
            "n_eligible": len(eligible),
            "identity": identity,
            "freeze": freeze,
            "map_provenance": map_meta,
        }
    finally:
        model_s = tok_s = _pin_s = None
        hooks.release()
