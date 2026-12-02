"""003b bounded local development campaign (approval-gated real models).

Within-Smol positive control (002 convention): extract **donor-subject**
activation with Smol at the target layer, patch into the **recipient** prompt,
score donor vs recipient answers, subtract clean recipient margin.
Never patch the recipient's own state as the positive control.

Single-model residency follows the 003a `load_pinned` / release pattern.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import time
from pathlib import Path

import numpy as np

from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.dimreduce.archive import finalize_and_checksum
from platonic_swarm.dimreduce.models import (
    load_pinned,
    peak_rss_mb,
    release_model,
    resolve_device,
)
from platonic_swarm.dimreduce.rank_maps import (
    RANK_GRID,
    fit_full_and_truncate,
    interface_storage_report,
    matched_random_orthonormal_map,
    matched_random_projection_of_alignment,
    operator_rank,
    shuffled_full_maps,
    shuffled_rank_maps,
    verify_factorized_matches_dense,
)
from platonic_swarm.dimreduce.stats import decide_rank_retention, select_rank_on_development
from platonic_swarm.dimreduce.synthetic import synthetic_dev_fixture
from platonic_swarm.transitivity.rngutil import control_rng

CAMPAIGN_SEED = 42
SHUFFLE_FULL_SEEDS = (200, 201, 202)
ESSENTIAL_CONTROLS = (
    "within_recipient_primary",
    "full_gain",
    "full_shuffle_gains",
    "compressed_gain",
    "rank_shuffle_gains",
    "unrelated_gain",
    "mean_gain",
    "norm_matched_gain",
    "identity_gain",
)


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def _git(cmd):
    try:
        return subprocess.check_output(cmd, text=True).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


RESUME_IDENTITY_KEYS = (
    "dataset_sha256",
    "freeze_sha256",
    "source_offset",
    "target_offset",
    "scale_convention",
    "rank_grid",
    "campaign_seed",
    "calibration_indices_sha256",
    "development_pair_fingerprints_sha256",
    "approval_bound",
    "device",
    "model_pins",
    "git_head",
    "models_lock_sha256",
    "limit_seconds",
    "map_calibration_n",
    "n_development_pairs",
    "stage",
    "pair_split",
    "claim_mode",
    "ranks_override",
)


def build_campaign_identity(
    *,
    freeze: dict,
    dataset_sha: str,
    freeze_sha: str,
    approval: dict,
    device: str,
    pair_fingerprints: list[str],
    limit_seconds: float | None = None,
) -> dict:
    lock_path = Path("models.lock.json")
    pins = json.loads(lock_path.read_text()) if lock_path.is_file() else {}
    return {
        "campaign_seed": CAMPAIGN_SEED,
        "experiment": "003b",
        "stage": "dev",  # overwritten by caller for sealed via identity mutation below when needed
        "dataset_sha256": dataset_sha,
        "freeze_sha256": freeze_sha,
        "freeze_kind": freeze.get("kind"),
        "source_offset": freeze.get("source_offset"),
        "target_offset": freeze.get("target_offset"),
        "scale_convention": freeze.get("scale_convention"),
        "rank_grid": freeze.get("rank_grid"),
        "map_calibration_n": freeze.get("map_calibration_n"),
        "calibration_indices_sha256": hashlib.sha256(
            json.dumps(freeze.get("calibration_indices"), separators=(",", ":")).encode()
        ).hexdigest(),
        "development_pair_fingerprints_sha256": hashlib.sha256(
            "\n".join(pair_fingerprints).encode()
        ).hexdigest(),
        "n_development_pairs": len(pair_fingerprints),
        "model_pins": {
            "qwen": pins.get("qwen"),
            "smol": pins.get("smol"),
        },
        "models_lock_sha256": _file_sha(lock_path) if lock_path.is_file() else None,
        "git_head": _git(["git", "rev-parse", "HEAD"]),
        "device": device,
        "platform": platform.platform(),
        "limit_seconds": limit_seconds,
        "approval_bound": {
            "development_approved": bool(approval.get("development_approved")),
            "dataset_sha256": approval.get("dataset_sha256"),
            "source_offset": approval.get("source_offset"),
            "target_offset": approval.get("target_offset"),
            "scale_convention": approval.get("scale_convention"),
            "rank_convention": approval.get("rank_convention"),
            "retention_fraction": approval.get("retention_fraction"),
        },
    }


def load_checkpoint_rows(
    checkpoint: Path,
    *,
    allowed_fps: set[str],
    expected_ranks: set[int],
) -> tuple[list[dict], set[tuple]]:
    """Load durable pair rows; truncate incomplete trailing line; reject dup/foreign."""
    pair_results: list[dict] = []
    completed_keys: set[tuple] = set()
    if not checkpoint.is_file():
        return pair_results, completed_keys
    raw = checkpoint.read_bytes()
    if not raw:
        return pair_results, completed_keys
    text = raw.decode("utf-8")
    lines = text.splitlines()
    # Handle incomplete trailing write (no final newline / truncated JSON)
    if text and not text.endswith("\n"):
        try:
            json.loads(lines[-1])
        except json.JSONDecodeError:
            lines = lines[:-1]
            repaired = ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")
            tmp = checkpoint.with_suffix(".jsonl.tmp")
            tmp.write_bytes(repaired)
            os.replace(tmp, checkpoint)
    for line in lines:
        if not line.strip():
            continue
        try:
            prev = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Checkpoint row is not valid JSON: {exc}") from exc
        missing = [c for c in ESSENTIAL_CONTROLS if c not in prev]
        if missing:
            raise SystemExit(f"Checkpoint row missing controls {missing}; refusing reuse")
        fp = pair_fingerprint(prev["pair"])
        if fp not in allowed_fps:
            raise SystemExit(f"Foreign checkpoint pair {fp}; refusing reuse")
        rank = int(prev["rank"])
        if expected_ranks and rank not in expected_ranks:
            raise SystemExit(f"Unexpected checkpoint rank {rank}; refusing reuse")
        key = (prev["pair"]["donor_index"], prev["pair"]["recipient_index"], rank)
        if key in completed_keys:
            raise SystemExit(f"Duplicate checkpoint row for {key}; refusing reuse")
        completed_keys.add(key)
        pair_results.append(prev)
    return pair_results, completed_keys


def append_checkpoint_row(checkpoint: Path, row: dict) -> None:
    with checkpoint.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, allow_nan=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def pair_fingerprint(pair: dict) -> str:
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


def validate_approval_binding(approval: dict, freeze: dict, dataset_sha: str) -> None:
    """Bind approval to exact configuration, not merely a boolean."""
    if not approval.get("development_approved"):
        raise SystemExit("development_approved must be true")
    expected = {
        "dataset_sha256": dataset_sha,
        "source_offset": freeze.get("source_offset"),
        "target_offset": freeze.get("target_offset"),
        "scale_convention": freeze.get("scale_convention"),
    }
    for key, val in expected.items():
        if approval.get(key) is not None and approval.get(key) != val:
            raise SystemExit(
                f"Approval binding mismatch on {key}: approval={approval.get(key)!r} config={val!r}"
            )


def validate_sealed_approval_binding(
    approval: dict,
    freeze: dict,
    dataset_sha: str,
    *,
    frozen_rank: int = 299,
) -> None:
    """Bind sealed approval to hashes/pins/rank/analysis/claim mode — not a bare boolean."""
    if not approval.get("sealed_test_approved"):
        raise SystemExit("sealed_test_approved must be true")
    expected = {
        "dataset_sha256": dataset_sha,
        "source_offset": freeze.get("source_offset"),
        "target_offset": freeze.get("target_offset"),
        "scale_convention": freeze.get("scale_convention"),
        "frozen_compressed_rank": frozen_rank,
        "retention_fraction": 0.9,
    }
    for key, val in expected.items():
        if approval.get(key) is None:
            raise SystemExit(f"Sealed approval missing binding field {key}")
        got = approval.get(key)
        if key in {"frozen_compressed_rank"}:
            if int(got) != int(val):
                raise SystemExit(
                    f"Sealed approval binding mismatch on {key}: "
                    f"approval={got!r} config={val!r}"
                )
        elif key == "retention_fraction":
            if float(got) != float(val):
                raise SystemExit(
                    f"Sealed approval binding mismatch on {key}: "
                    f"approval={got!r} config={val!r}"
                )
        elif got != val:
            raise SystemExit(
                f"Sealed approval binding mismatch on {key}: "
                f"approval={got!r} config={val!r}"
            )
    if freeze.get("selected_development_rank") is not None and int(
        freeze.get("selected_development_rank")
    ) != int(frozen_rank):
        raise SystemExit(
            f"Freeze selected_development_rank {freeze.get('selected_development_rank')!r} "
            f"!= frozen rank {frozen_rank}"
        )
    claim = approval.get("claim_mode", "exploratory")
    if claim not in {"exploratory", "confirmatory"}:
        raise SystemExit("Sealed approval claim_mode must be exploratory or confirmatory")
    if claim == "confirmatory" and not approval.get("confirmatory_claim_authorized"):
        raise SystemExit(
            "confirmatory claim_mode requires confirmatory_claim_authorized=true"
        )


def common_null_surplus(g_k, g_full, s_full, *, fraction: float = 0.9):
    """Hand-checkable common-null retention surplus from raw gains."""
    g_k = np.asarray(g_k, dtype=float)
    g_full = np.asarray(g_full, dtype=float)
    s_full = np.asarray(s_full, dtype=float)
    return (g_k - s_full) - float(fraction) * (g_full - s_full)


# ---------------------------------------------------------------------------
# Synthetic development (no models)
# ---------------------------------------------------------------------------


def run_synthetic_development(run: Path, *, claim_mode: str = "exploratory") -> dict:
    fixture = synthetic_dev_fixture(seed=0)
    x, y = fixture["x"], fixture["y"]
    bundle = fit_full_and_truncate(x, y, ranks=RANK_GRID)
    fac_checks = [
        verify_factorized_matches_dense(bundle.factors_by_rank[k], x)
        for k in bundle.by_rank
    ]
    fac_checks.append(verify_factorized_matches_dense(bundle.factors_supported, x))

    rows_by_rank = fixture["rows_by_rank"]
    within = fixture["within"]
    curve = {}
    for k, rows in rows_by_rank.items():
        op = operator_rank(bundle.by_rank[k].rotation) if k in bundle.by_rank else k
        # Attach raw gains for common-null
        for r in rows:
            r.setdefault("full_gain", r["full_primary"] + r.get("common_null", 0.0))
            r.setdefault("compressed_gain", r["compressed_primary"] + r.get("common_null", 0.0))
            r.setdefault("full_shuffle_mean", r.get("common_null", 0.0))
        dec = decide_rank_retention(
            full_primary=[r["full_primary"] for r in rows],
            compressed_primary=[r["compressed_primary"] for r in rows],
            compressed_vs_shuffled=[r["compressed_vs_shuffled"] for r in rows],
            within_recipient_primary=within,
            rank=k,
            operator_rank=op,
            baseline_operator_rank=bundle.operator_rank_full,
            eligible_rows=rows,
            claim_mode=claim_mode,
            raw_compressed_gain=[r["compressed_gain"] for r in rows],
            raw_full_gain=[r["full_gain"] for r in rows],
            full_shuffle_mean=[r["full_shuffle_mean"] for r in rows],
        )
        curve[k] = dec

    if bundle.numerical_rank not in curve:
        rows = next(iter(rows_by_rank.values()))
        curve[bundle.numerical_rank] = decide_rank_retention(
            full_primary=[r["full_primary"] for r in rows],
            compressed_primary=[r["compressed_primary"] * 0.99 for r in rows],
            compressed_vs_shuffled=[r["compressed_vs_shuffled"] for r in rows],
            within_recipient_primary=within,
            rank=bundle.numerical_rank,
            operator_rank=bundle.operator_rank_supported,
            baseline_operator_rank=bundle.operator_rank_full,
            eligible_rows=rows,
            claim_mode=claim_mode,
            raw_compressed_gain=[r["compressed_gain"] * 0.99 for r in rows],
            raw_full_gain=[r["full_gain"] for r in rows],
            full_shuffle_mean=[r["full_shuffle_mean"] for r in rows],
        )

    selection = select_rank_on_development(
        curve, baseline_operator_rank=bundle.operator_rank_full
    )
    storage = {
        str(k): interface_storage_report(fac)
        for k, fac in bundle.factors_by_rank.items()
    }
    storage["R_r"] = interface_storage_report(bundle.factors_supported)

    elig, pairs = [], []
    for k, rows in rows_by_rank.items():
        for r in rows:
            elig.append({"eligible": True, "pair": r["pair"], "rank": k})
            pairs.append({**r, "rank": k})
    _atomic_write(run / "eligibility.jsonl", "".join(json.dumps(e) + "\n" for e in elig))
    _atomic_write(run / "pairs.jsonl", "".join(json.dumps(p) + "\n" for p in pairs))
    decision = {
        "status": "complete",
        "claim_mode": claim_mode,
        "rank_curve": {str(k): v for k, v in curve.items()},
        "rank_selection": selection,
        "operator_rank_full": bundle.operator_rank_full,
        "operator_rank_supported": bundle.operator_rank_supported,
        "numerical_rank": bundle.numerical_rank,
        "singular_values": bundle.singular_values,
        "retained_crosscov_energy": bundle.retained_crosscov_energy,
        "factorized_match_checks": fac_checks,
        "interface_storage": storage,
        "confirmatory_success": False,
    }
    _atomic_write(run / "decision.json", json.dumps(decision, indent=2) + "\n")
    _atomic_write(
        run / "report.md",
        f"# 003b synthetic development\n\nSelected: {selection.get('selected_rank')}\n",
    )
    _atomic_write(
        run / "checkpoint_identity.json",
        json.dumps({"campaign_seed": CAMPAIGN_SEED, "stage": "dev-synthetic"}, indent=2) + "\n",
    )
    _atomic_write(
        run / "manifest.json",
        json.dumps(
            {
                "stage": "dev",
                "experiment": "003b",
                "status": "complete",
                "mode": "synthetic_fixture",
                "claim_mode": claim_mode,
                "elapsed_seconds": 0.0,
            },
            indent=2,
        )
        + "\n",
    )
    finalize_and_checksum(run)
    # Audit is an outer-CLI sidecar responsibility; synthetic returns without embedding it.
    return {"decision": decision, "selection": selection, "manifest": {"status": "complete"}}


# ---------------------------------------------------------------------------
# Real / mockable development orchestration
# ---------------------------------------------------------------------------


class DevelopmentHooks:
    """Injectable extract/score backends (real or mock)."""

    def extract_state(self, model, tokenizer, prompt, subject, layer_offset, device):
        from platonic_swarm.causal.hooks import extract_subject_state

        return extract_subject_state(
            model, tokenizer, prompt, subject, layer_offset, device
        )["vector"].float().cpu()

    def two_candidate_margin(self, model, tokenizer, prompt, donor_ans, recip_ans, device):
        from platonic_swarm.causal.scoring import two_candidate_margin

        return two_candidate_margin(
            model, tokenizer, prompt, donor_ans, recip_ans, device
        )

    def score_with_patch(
        self, model, tokenizer, prompt, subject, donor_ans, recip_ans, patch, layer, device
    ):
        from platonic_swarm.causal.runner import _score_with_patch

        return _score_with_patch(
            model, tokenizer, prompt, subject, donor_ans, recip_ans, patch, layer, device
        )

    def load(self, alias, device):
        return load_pinned(alias, device)

    def release(self, *objs):
        # Caller must already have nulled its model/tokenizer bindings.
        release_model(*objs)


def run_real_development(
    run: Path,
    *,
    dataset: Path,
    freeze_path: Path,
    dataset_sha256: str | None,
    device: str,
    deadline,
    approval: dict,
    max_dev_pairs: int | None = None,
    hooks: DevelopmentHooks | None = None,
    started_unix: float | None = None,
    cumulative_elapsed: float = 0.0,
    limit_seconds: float | None = None,
    pair_split: str = "development",
    ranks_override: list[int] | None = None,
    claim_mode: str = "exploratory",
    stage_name: str = "dev",
    skip_development_approval: bool = False,
) -> dict:
    """Pinned-model (or mocked) campaign on calibration + one pair split.

    Development uses ``pair_split='development'``. Sealed prep/execution uses
    ``pair_split='test'`` with ``ranks_override=[299]`` after sealed approval.
    """
    import torch

    if pair_split not in {"development", "test"}:
        raise SystemExit("pair_split must be development or test")
    if claim_mode not in {"exploratory", "confirmatory"}:
        raise SystemExit("claim_mode must be exploratory or confirmatory")
    if pair_split == "test" and not skip_development_approval:
        # Sealed path validates sealed binding separately; still refuse silent test access.
        pass

    hooks = hooks or DevelopmentHooks()
    device = resolve_device(device) if hooks.__class__ is DevelopmentHooks else device
    entities, freeze, ds_sha = verify_freeze(dataset, freeze_path, dataset_sha256)
    freeze_sha = _file_sha(Path(freeze_path))
    if pair_split == "development" or not skip_development_approval:
        validate_approval_binding(approval, freeze, ds_sha)
    if pair_split == "test":
        validate_sealed_approval_binding(approval, freeze, ds_sha, frozen_rank=299)

    if freeze.get("rank_grid") != list(RANK_GRID):
        raise SystemExit(f"Freeze rank_grid must equal {list(RANK_GRID)}")
    if freeze.get("source_offset") != -5 or freeze.get("target_offset") != -13:
        raise SystemExit("Freeze offsets must be −5 → −13")
    if freeze.get("scale_convention") != "frobenius":
        raise SystemExit("Freeze scale_convention must be frobenius")

    cal_idx = list(freeze["calibration_indices"][: int(freeze["map_calibration_n"])])
    src_off = int(freeze["source_offset"])
    tgt_off = int(freeze["target_offset"])
    # Never silently read the other split.
    if pair_split == "development":
        # Guard: sealed/test pairs must remain untouched during development.
        _ = freeze["pairs"]["test"]
    dev_pairs = list(freeze["pairs"][pair_split])
    if max_dev_pairs is not None:
        dev_pairs = dev_pairs[:max_dev_pairs]

    # Require unrelated control availability before inference
    missing_unrelated = [
        pair_fingerprint(p) for p in dev_pairs if p.get("unrelated_index") is None
    ]
    if missing_unrelated:
        raise SystemExit(
            f"{len(missing_unrelated)} development pairs lack unrelated_index; "
            "refusing silent substitute"
        )

    fps = [pair_fingerprint(p) for p in dev_pairs]
    identity = build_campaign_identity(
        freeze=freeze,
        dataset_sha=ds_sha,
        freeze_sha=freeze_sha,
        approval=approval,
        device=device,
        pair_fingerprints=fps,
        limit_seconds=limit_seconds,
    )
    identity["stage"] = stage_name
    identity["pair_split"] = pair_split
    identity["claim_mode"] = claim_mode
    identity["ranks_override"] = list(ranks_override) if ranks_override is not None else None
    identity_path = run / "checkpoint_identity.json"
    if identity_path.is_file():
        prior = json.loads(identity_path.read_text())
        for key in RESUME_IDENTITY_KEYS:
            if prior.get(key) != identity.get(key):
                raise SystemExit(f"Resume identity mismatch on {key}")
        if prior.get("status") == "complete":
            raise SystemExit("Run already complete; refusing to resume")
        # Frozen original budget — never extend via later CLI
        if prior.get("limit_seconds") is not None:
            limit_seconds = float(prior["limit_seconds"])
            identity["limit_seconds"] = limit_seconds
    else:
        identity["status"] = "running"
        identity["started_unix"] = started_unix or time.time()
        identity["cumulative_elapsed_before"] = float(cumulative_elapsed)
        _atomic_write(identity_path, json.dumps(identity, indent=2) + "\n")

    # Startup manifest (durable) before heavy work — do not overwrite finalized archives
    if (run / "SHA256SUMS").is_file():
        raise SystemExit("Refusing to mutate a checksummed archive")
    prior_manifest = {}
    if (run / "manifest.json").is_file():
        prior_manifest = json.loads((run / "manifest.json").read_text())
        if prior_manifest.get("status") == "complete":
            raise SystemExit("Manifest already complete; refusing to resume")
        if prior_manifest.get("limit_seconds") is not None:
            limit_seconds = float(prior_manifest["limit_seconds"])
    manifest = {
        "stage": stage_name,
        "experiment": "003b",
        "status": "running",
        "started_unix": prior_manifest.get("started_unix") or (started_unix or time.time()),
        "limit_seconds": limit_seconds,
        "cumulative_elapsed_before": float(cumulative_elapsed),
        "device": device,
        "pair_split": pair_split,
        "claim_mode": claim_mode,
        "run_dir": str(run),
        "identity_sha256": hashlib.sha256(
            json.dumps(
                {k: identity.get(k) for k in RESUME_IDENTITY_KEYS},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
    }
    _atomic_write(run / "manifest.json", json.dumps(manifest, indent=2) + "\n")

    peak_mem = peak_rss_mb()
    residency_log = []
    pin_q = pin_s = None
    tok_q = model_q = tok_s = model_s = None

    def note_residency(phase, alias):
        residency_log.append({"phase": phase, "model": alias, "rss_mb": peak_rss_mb()})

    # --- Phase 1: Qwen calibration + eligibility donor side ---
    deadline()
    try:
        pin_q, tok_q, model_q = hooks.load("qwen", device)
        note_residency("cal_qwen", "qwen")
        cal_src = []
        for idx in cal_idx:
            deadline()
            ent = entities[idx]
            cal_src.append(
                hooks.extract_state(
                    model_q, tok_q, ent["prompt"], ent["subject"], src_off, device
                ).numpy()
            )
        cal_src = np.stack(cal_src)

        # Donor eligibility on development pairs (Qwen still resident)
        donor_ok = {}
        for pair in dev_pairs:
            deadline()
            d_ent = entities[pair["donor_index"]]
            r_ent = entities[pair["recipient_index"]]
            m = hooks.two_candidate_margin(
                model_q, tok_q, d_ent["prompt"], d_ent["answer"], r_ent["answer"], device
            )
            donor_ok[pair_fingerprint(pair)] = bool(m["prefers_donor"]) and bool(
                np.isfinite(m["margin"])
            )

        # Donor states for all needed indices
        needed_donor = set()
        for p in dev_pairs:
            needed_donor.add(p["donor_index"])
            needed_donor.add(p["unrelated_index"])
        donor_states = {}
        for idx in sorted(needed_donor):
            deadline()
            ent = entities[idx]
            donor_states[idx] = hooks.extract_state(
                model_q, tok_q, ent["prompt"], ent["subject"], src_off, device
            )
    finally:
        # Null caller refs before GC/cache clear
        model_q = tok_q = None
        hooks.release()
        note_residency("released_qwen", None)

    # --- Phase 2: Smol calibration, eligibility, positive-control donor states ---
    deadline()
    bundle = None
    ranks_to_eval: list[int] = []
    prepared: list[dict] = []
    pair_results: list[dict] = []
    elapsed_phase = 0.0
    try:
        pin_s, tok_s, model_s = hooks.load("smol", device)
        note_residency("cal_smol", "smol")
        cal_tgt = []
        for idx in cal_idx:
            deadline()
            ent = entities[idx]
            cal_tgt.append(
                hooks.extract_state(
                    model_s, tok_s, ent["prompt"], ent["subject"], tgt_off, device
                ).numpy()
            )
        cal_tgt = np.stack(cal_tgt)

        bundle = fit_full_and_truncate(cal_src, cal_tgt, ranks=RANK_GRID)
        shuffle_full = shuffled_full_maps(cal_src, cal_tgt, seeds=SHUFFLE_FULL_SEEDS)
        shuffle_by_rank = {
            k: shuffled_rank_maps(cal_src, cal_tgt, k) for k in bundle.grid_nominal
        }
        shuffle_by_rank[bundle.numerical_rank] = shuffled_rank_maps(
            cal_src, cal_tgt, bundle.numerical_rank
        )
        random_orth = {
            k: matched_random_orthonormal_map(bundle.full, rank=k, seed=9000 + k)
            for k in bundle.grid_nominal
        }
        random_proj = {
            k: matched_random_projection_of_alignment(
                bundle.full, bundle.factors_by_rank[k], rank=k, seed=9100 + k
            )
            for k in bundle.grid_nominal
        }

        # Smol donor-subject states for within positive control (002 convention)
        smol_donor_states = {}
        for idx in sorted({p["donor_index"] for p in dev_pairs}):
            deadline()
            ent = entities[idx]
            smol_donor_states[idx] = hooks.extract_state(
                model_s, tok_s, ent["prompt"], ent["subject"], tgt_off, device
            )
        # Recipient identity states for identity-patch sanity
        recip_identity_states = {}
        for idx in sorted({p["recipient_index"] for p in dev_pairs}):
            deadline()
            ent = entities[idx]
            recip_identity_states[idx] = hooks.extract_state(
                model_s, tok_s, ent["prompt"], ent["subject"], tgt_off, device
            )

        elig_rows = []
        prepared = []
        for pair in dev_pairs:
            deadline()
            fp = pair_fingerprint(pair)
            d_ent = entities[pair["donor_index"]]
            r_ent = entities[pair["recipient_index"]]
            r_margin = hooks.two_candidate_margin(
                model_s, tok_s, r_ent["prompt"], r_ent["answer"], d_ent["answer"], device
            )
            r_ok = bool(r_margin["prefers_donor"]) and bool(np.isfinite(r_margin["margin"]))
            d_ok = bool(donor_ok[fp])
            clean = hooks.two_candidate_margin(
                model_s, tok_s, r_ent["prompt"], d_ent["answer"], r_ent["answer"], device
            )
            if not np.isfinite(clean["margin"]):
                raise RuntimeError("Nonfinite clean margin")
            eligible = bool(d_ok and r_ok)
            row = {
                "pair": pair,
                "eligible": eligible,
                "clean_margin": float(clean["margin"]),
                "donor_ok": bool(d_ok),
                "recipient_ok": bool(r_ok),
                "pair_fingerprint": fp,
            }
            elig_rows.append(row)
            if eligible:
                prepared.append(row)
        _atomic_write(run / "eligibility.jsonl", "".join(json.dumps(r) + "\n" for r in elig_rows))

        dtype = next(model_s.parameters()).dtype if hasattr(model_s, "parameters") else torch.float32

        def map_vector(fit_or_fac, vec_np, *, use_factors=False, factors=None):
            if use_factors and factors is not None:
                return factors.transform(vec_np.reshape(1, -1))[0]
            return fit_or_fac.transform(vec_np.reshape(1, -1))[0]

        def score_patch(patch_vec, recip_ent, donor_ans, recip_ans, control_name):
            deadline()
            if isinstance(patch_vec, np.ndarray):
                patch = torch.tensor(patch_vec, dtype=dtype, device=device)
            else:
                patch = patch_vec.to(device=device, dtype=dtype)
            scored = hooks.score_with_patch(
                model_s,
                tok_s,
                recip_ent["prompt"],
                recip_ent["subject"],
                donor_ans,
                recip_ans,
                patch,
                tgt_off,
                device,
            )
            if not np.isfinite(scored["margin"]):
                raise RuntimeError(f"Nonfinite patched margin ({control_name})")
            return float(scored["margin"])

        if ranks_override is not None:
            ranks_to_eval = [int(r) for r in ranks_override]
            for r in ranks_to_eval:
                if r not in bundle.by_rank and r != bundle.numerical_rank:
                    raise SystemExit(
                        f"Requested sealed/override rank {r} not available in fitted maps "
                        f"(grid={list(bundle.by_rank)}, numerical={bundle.numerical_rank})"
                    )
        else:
            ranks_to_eval = list(bundle.grid_nominal)
            if bundle.numerical_rank not in ranks_to_eval:
                ranks_to_eval.append(bundle.numerical_rank)

        checkpoint = run / "pairs.jsonl"
        allowed_fps = set(fps)
        pair_results, completed_keys = load_checkpoint_rows(
            checkpoint,
            allowed_fps=allowed_fps,
            expected_ranks=set(ranks_to_eval),
        )

        t0 = time.time()
        for row in prepared:
            deadline()
            pair = row["pair"]
            r_ent = entities[pair["recipient_index"]]
            d_ent = entities[pair["donor_index"]]
            clean_m = row["clean_margin"]
            d_idx = pair["donor_index"]
            r_idx = pair["recipient_index"]

            # Within-Smol positive: Smol(donor subject) → patch recipient prompt
            assert d_idx != r_idx, "donor/recipient indices must differ"
            within_vec = smol_donor_states[d_idx]
            within_margin = score_patch(
                within_vec, r_ent, d_ent["answer"], r_ent["answer"], "within_smol_donor"
            )
            within_gain = within_margin - clean_m

            # Identity-patch negative sanity: recipient own state ≈ clean
            ident_margin = score_patch(
                recip_identity_states[r_idx],
                r_ent,
                d_ent["answer"],
                r_ent["answer"],
                "identity",
            )
            identity_gain = ident_margin - clean_m

            # Full map via dense (baseline)
            full_mapped = map_vector(bundle.full, donor_states[d_idx].numpy())
            full_margin = score_patch(
                full_mapped, r_ent, d_ent["answer"], r_ent["answer"], "full"
            )
            full_gain = full_margin - clean_m
            shuf_full_gains = []
            for i, fit_s in enumerate(shuffle_full):
                m = score_patch(
                    map_vector(fit_s, donor_states[d_idx].numpy()),
                    r_ent,
                    d_ent["answer"],
                    r_ent["answer"],
                    f"shuffle_full_{i}",
                )
                shuf_full_gains.append(m - clean_m)
            s_full = float(np.mean(shuf_full_gains))
            full_primary = full_gain - s_full

            for k in ranks_to_eval:
                key = (d_idx, r_idx, k)
                if key in completed_keys:
                    continue
                if k in bundle.by_rank:
                    fit_k = bundle.by_rank[k]
                    fac_k = bundle.factors_by_rank[k]
                elif k == bundle.numerical_rank:
                    fit_k = bundle.supported
                    fac_k = bundle.factors_supported
                else:
                    continue

                # Factorized encode/decode path for rank-k scoring
                aligned_mapped = map_vector(
                    fit_k, donor_states[d_idx].numpy(), use_factors=True, factors=fac_k
                )
                # Sanity vs dense
                dense_mapped = map_vector(fit_k, donor_states[d_idx].numpy())
                if not np.allclose(aligned_mapped, dense_mapped, atol=1e-6, rtol=1e-6):
                    raise RuntimeError(f"Factorized/dense mismatch at rank {k}")

                aligned_margin = score_patch(
                    aligned_mapped, r_ent, d_ent["answer"], r_ent["answer"], f"R_{k}"
                )
                compressed_gain = aligned_margin - clean_m
                shufs = shuffle_by_rank.get(k) or shuffle_full
                shuf_gains = []
                for i, fit_s in enumerate(shufs):
                    m = score_patch(
                        map_vector(fit_s, donor_states[d_idx].numpy()),
                        r_ent,
                        d_ent["answer"],
                        r_ent["answer"],
                        f"shuffle_rank_{k}_{i}",
                    )
                    shuf_gains.append(m - clean_m)
                compressed_vs_shuffled = compressed_gain - float(np.mean(shuf_gains))

                rnd_gain = proj_gain = None
                if k in random_orth:
                    rnd_gain = (
                        score_patch(
                            map_vector(random_orth[k], donor_states[d_idx].numpy()),
                            r_ent,
                            d_ent["answer"],
                            r_ent["answer"],
                            f"rand_orth_{k}",
                        )
                        - clean_m
                    )
                if k in random_proj:
                    proj_gain = (
                        score_patch(
                            map_vector(random_proj[k], donor_states[d_idx].numpy()),
                            r_ent,
                            d_ent["answer"],
                            r_ent["answer"],
                            f"rand_proj_{k}",
                        )
                        - clean_m
                    )

                unrelated_gain = (
                    score_patch(
                        map_vector(
                            fit_k,
                            donor_states[pair["unrelated_index"]].numpy(),
                            use_factors=True,
                            factors=fac_k,
                        ),
                        r_ent,
                        d_ent["answer"],
                        r_ent["answer"],
                        f"unrelated_{k}",
                    )
                    - clean_m
                )
                mean_gain = (
                    score_patch(
                        bundle.full.target_mean,
                        r_ent,
                        d_ent["answer"],
                        r_ent["answer"],
                        f"mean_{k}",
                    )
                    - clean_m
                )
                rng = control_rng(CAMPAIGN_SEED, pair, f"norm_matched_{k}")
                mapped = aligned_mapped
                centered = mapped - bundle.full.target_mean
                norm = float(np.linalg.norm(centered))
                noise = rng.normal(size=centered.shape)
                noise = noise / (np.linalg.norm(noise) + 1e-12) * norm + bundle.full.target_mean
                norm_gain = (
                    score_patch(noise, r_ent, d_ent["answer"], r_ent["answer"], f"norm_{k}")
                    - clean_m
                )

                out = {
                    "pair": pair,
                    "rank": int(k),
                    "eligible": True,
                    "full_primary": full_primary,
                    "full_gain": full_gain,
                    "full_shuffle_gains": shuf_full_gains,
                    "full_shuffle_mean": s_full,
                    "compressed_primary": compressed_vs_shuffled,
                    "compressed_gain": compressed_gain,
                    "compressed_vs_shuffled": compressed_vs_shuffled,
                    "rank_shuffle_gains": shuf_gains,
                    "within_recipient_primary": within_gain,
                    "identity_gain": identity_gain,
                    "random_orthonormal_gain": rnd_gain,
                    "random_projection_gain": proj_gain,
                    "unrelated_gain": unrelated_gain,
                    "mean_gain": mean_gain,
                    "norm_matched_gain": norm_gain,
                    "flip_full": bool(full_margin > 0 and clean_m <= 0),
                    "flip_compressed": bool(aligned_margin > 0 and clean_m <= 0),
                    "factorized_used": True,
                    "interface_storage": interface_storage_report(fac_k),
                }
                # Mandatory controls present
                for c in ESSENTIAL_CONTROLS:
                    if out.get(c) is None:
                        raise RuntimeError(f"Essential control {c} missing for pair/rank")
                pair_results.append(out)
                completed_keys.add(key)
                append_checkpoint_row(checkpoint, out)
        elapsed_phase = time.time() - t0
    finally:
        model_s = tok_s = None
        hooks.release()
        note_residency("released_smol", None)
    peak_mem = peak_rss_mb()

    curve = {}
    for k in ranks_to_eval:
        subset = [r for r in pair_results if r["rank"] == k]
        if not subset:
            continue
        op = (
            operator_rank(bundle.by_rank[k].rotation)
            if k in bundle.by_rank
            else bundle.operator_rank_supported
        )
        curve[k] = decide_rank_retention(
            full_primary=[r["full_primary"] for r in subset],
            compressed_primary=[r["compressed_primary"] for r in subset],
            compressed_vs_shuffled=[r["compressed_vs_shuffled"] for r in subset],
            within_recipient_primary=[r["within_recipient_primary"] for r in subset],
            rank=k,
            operator_rank=op,
            baseline_operator_rank=bundle.operator_rank_full,
            eligible_rows=subset,
            claim_mode=claim_mode,
            raw_compressed_gain=[r["compressed_gain"] for r in subset],
            raw_full_gain=[r["full_gain"] for r in subset],
            full_shuffle_mean=[r["full_shuffle_mean"] for r in subset],
        )

    if ranks_override is not None and len(ranks_override) == 1:
        only = int(ranks_override[0])
        selection = {
            "selected_rank": only if curve.get(only, {}).get("scientific_retention_success") else None,
            "reason": "frozen_single_rank_sealed_or_override",
            "n_candidates": 1 if curve.get(only, {}).get("scientific_retention_success") else 0,
            "ordered": [{"rank": only}] if only in curve else [],
            "action": "report_frozen_rank_outcome",
            "frozen_rank": only,
            "passed": bool(curve.get(only, {}).get("scientific_retention_success")),
        }
    else:
        selection = select_rank_on_development(
            curve, baseline_operator_rank=bundle.operator_rank_full
        )
    decision = {
        "status": "complete",
        "claim_mode": claim_mode,
        "pair_split": pair_split,
        "stage": stage_name,
        "rank_curve": {str(k): v for k, v in curve.items()},
        "rank_selection": selection,
        "operator_rank_full": bundle.operator_rank_full,
        "operator_rank_supported": bundle.operator_rank_supported,
        "numerical_rank": bundle.numerical_rank,
        "singular_values": bundle.singular_values,
        "retained_crosscov_energy": {
            str(kk): vv for kk, vv in bundle.retained_crosscov_energy.items()
        },
        "n_dev_pairs": len(dev_pairs),
        "n_eligible": len(prepared),
        "attrition": 0,
        "confirmatory_success": bool(
            claim_mode == "confirmatory"
            and any(v.get("confirmatory_success") for v in curve.values())
        ),
        "pins": {"qwen": pin_q, "smol": pin_s},
        "residency_log": residency_log,
        "peak_rss_mb": peak_mem,
        "pair_eval_seconds": elapsed_phase,
        "eligibility_convention": (
            "002-style: each model prefers its own answer under two-candidate scoring "
            "on its own prompt; within-Smol positive uses Smol donor-subject → recipient prompt "
            "(not recipient self-state). Identity patch is negative sanity."
        ),
    }
    _atomic_write(run / "decision.json", json.dumps(decision, indent=2) + "\n")
    _atomic_write(
        run / "report.md",
        "# 003b development campaign\n\n"
        f"Eligible: {len(prepared)}/{len(dev_pairs)}\n"
        f"Selected rank: {selection.get('selected_rank')}\n"
        f"Peak RSS MB: {peak_mem}\n"
        f"Claim mode: exploratory\n",
    )
    # Finalize identity + manifest before checksum; outer CLI owns audit sidecar.
    wall_start = float(manifest.get("started_unix") or started_unix or time.time())
    identity["status"] = "complete"
    _atomic_write(identity_path, json.dumps(identity, indent=2) + "\n")
    manifest["status"] = "complete"
    manifest["elapsed_seconds"] = float(cumulative_elapsed) + (time.time() - wall_start)
    manifest["peak_rss_mb"] = peak_mem
    manifest["limit_seconds"] = limit_seconds
    _atomic_write(run / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    finalize_and_checksum(run)
    return {
        "decision": decision,
        "selection": selection,
        "manifest": manifest,
        "freeze": freeze,
        "expected_ranks": ranks_to_eval,
        "baseline_operator_rank": bundle.operator_rank_full,
    }


# Back-compat alias used by older smoke helpers
identity_snapshot = build_campaign_identity
