"""Integration tests for run_real_development with deterministic mock hooks."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
import torch

from platonic_swarm.dimreduce.dev import (
    DevelopmentHooks,
    common_null_surplus,
    pair_fingerprint,
    run_real_development,
)
from platonic_swarm.dimreduce.runner import main


class _FakeTensor:
    """Minimal stand-in exposing .float().cpu().numpy() and .to()."""

    def __init__(self, arr):
        self._arr = np.asarray(arr, dtype=np.float64)

    def float(self):
        return self

    def cpu(self):
        return self

    def numpy(self):
        return self._arr.copy()

    def to(self, device=None, dtype=None):
        return torch.tensor(self._arr, dtype=torch.float32)


class MockHooks(DevelopmentHooks):
    def __init__(self, width=32):
        self.width = width
        self.loaded = []
        self.resident = None
        self.max_resident = 0

    def load(self, alias, device):
        if self.resident is not None:
            raise RuntimeError(f"Dual residency attempt: {self.resident} still loaded")
        self.resident = alias
        self.loaded.append(("load", alias))
        self.max_resident = max(self.max_resident, 1)
        pin = {"alias": alias, "revision": "mock"}
        tok = object()

        class M:
            def parameters(self_inner):
                yield torch.zeros(1)

        return pin, tok, M()

    def release(self, *objs):
        self.loaded.append(("release", self.resident))
        self.resident = None
        # Mirror production: caller nulls refs before GC/cache clear.

    def extract_state(self, model, tokenizer, prompt, subject, layer_offset, device):
        # Deterministic vector from subject hash + layer
        rng = np.random.default_rng(abs(hash((subject, layer_offset))) % (2**32))
        return _FakeTensor(rng.normal(size=self.width))

    def two_candidate_margin(self, model, tokenizer, prompt, donor_ans, recip_ans, device):
        # Prefer first answer (donor_ans slot) always → eligible
        return {
            "margin": 1.0,
            "prefers_donor": True,  # plain Python bool
            "logprob_donor": 0.0,
            "logprob_recipient": -1.0,
        }

    def score_with_patch(
        self, model, tokenizer, prompt, subject, donor_ans, recip_ans, patch, layer, device
    ):
        if torch.is_tensor(patch):
            vec = patch.detach().cpu().numpy()
        else:
            vec = np.asarray(patch, dtype=float)
        # Margin depends on patch energy so maps differ
        score = float(np.linalg.norm(vec)) * 0.01 + abs(hash(donor_ans)) % 7 * 0.1
        return {
            "margin": score,
            "prefers_donor": score > 0,
            "logprob_donor": score,
            "logprob_recipient": 0.0,
        }


def _tiny_freeze(tmp_path: Path, n=6, width_pairs=2):
    entities = []
    for i in range(n):
        entities.append(
            {
                "id": f"wikidata_fr_dept:Q{i}",
                "subject": f"Subj{i}",
                "prompt": f"The capital of Subj{i} is",
                "answer": f"Ans{i}",
            }
        )
    ent_path = tmp_path / "entities.jsonl"
    ent_path.write_text("".join(json.dumps(e) + "\n" for e in entities))
    import hashlib

    ds_sha = hashlib.sha256(ent_path.read_bytes()).hexdigest()
    cal = list(range(4))
    dev = list(range(4, 6))
    # one development pair with unrelated
    pairs_dev = [
        {
            "donor_index": 4,
            "recipient_index": 5,
            "donor_id": entities[4]["id"],
            "recipient_id": entities[5]["id"],
            "donor_answer": entities[4]["answer"],
            "recipient_answer": entities[5]["answer"],
            "unrelated_index": 0,
        }
    ]
    freeze = {
        "seed": 42,
        "kind": "003b_v1",
        "dataset_sha256": ds_sha,
        "n_entities": n,
        "calibration_indices": cal,
        "development_indices": dev,
        "test_indices": [],
        "legacy_test_indices_unused": [],
        "pairs": {"calibration": [], "development": pairs_dev, "test": []},
        "pair_counts": {"calibration": 0, "development": 1, "test": 0},
        "source_offset": -5,
        "target_offset": -13,
        "scale_convention": "frobenius",
        "map_calibration_n": 4,
        "rank_grid": [8, 16, 32, 64, 128],
        "development_approved": False,
        "sealed_test_approved": False,
    }
    # Pad entity count coverage: test empty ok if legacy unused covers? verify_freeze needs cover all
    # Put remaining in test_indices empty — cal+dev must cover all
    assert set(cal) | set(dev) == set(range(n))
    freeze_path = tmp_path / "freeze.json"
    freeze_path.write_text(json.dumps(freeze, indent=2) + "\n")
    approval = {
        "development_approved": True,
        "dataset_sha256": ds_sha,
        "source_offset": -5,
        "target_offset": -13,
        "scale_convention": "frobenius",
        "rank_convention": "map_svd",
        "retention_fraction": 0.9,
    }
    return ent_path, freeze_path, ds_sha, approval


def test_common_null_hand_fixture():
    g_k = [2.0, 2.5]
    g_full = [2.2, 2.7]
    s = [0.5, 0.5]
    got = common_null_surplus(g_k, g_full, s, fraction=0.9)
    # (2-0.5) - 0.9*(2.2-0.5) = 1.5 - 0.9*1.7 = 1.5 - 1.53 = -0.03
    assert got[0] == pytest.approx(-0.03)
    assert got[1] == pytest.approx((2.5 - 0.5) - 0.9 * (2.7 - 0.5))


def test_run_real_development_mock_orchestration(tmp_path: Path):
    ent, freeze, ds_sha, approval = _tiny_freeze(tmp_path)
    run = tmp_path / "run1"
    run.mkdir()
    hooks = MockHooks(width=32)
    calls = {"n": 0}

    def deadline():
        calls["n"] += 1

    out = run_real_development(
        run,
        dataset=ent,
        freeze_path=freeze,
        dataset_sha256=ds_sha,
        device="cpu",
        deadline=deadline,
        approval=approval,
        hooks=hooks,
        started_unix=0.0,
        limit_seconds=3600,
    )
    assert hooks.resident is None
    assert hooks.max_resident == 1
    assert ("load", "qwen") in hooks.loaded and ("load", "smol") in hooks.loaded
    # Never two loads without release between
    resident = None
    for op, alias in hooks.loaded:
        if op == "load":
            assert resident is None
            resident = alias
        else:
            resident = None

    pairs = [json.loads(l) for l in (run / "pairs.jsonl").read_text().splitlines() if l.strip()]
    assert pairs
    row = pairs[0]
    # Positive control must use donor index routing — identity gain field present and distinct key
    assert "within_recipient_primary" in row
    assert "identity_gain" in row
    assert row["pair"]["donor_index"] != row["pair"]["recipient_index"]
    assert row["factorized_used"] is True
    assert "full_shuffle_gains" in row and len(row["full_shuffle_gains"]) == 3
    # Inner runner finalizes; outer CLI owns audit sidecar
    assert (run / "SHA256SUMS").is_file()
    assert "audit" not in out
    from platonic_swarm.dimreduce.archive import audit_development_run, verify_archive_checksums

    audit = audit_development_run(
        run,
        claim_mode="exploratory",
        freeze=out.get("freeze"),
        expected_ranks=out.get("expected_ranks"),
        baseline_operator_rank=out.get("baseline_operator_rank"),
    )
    (run / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    assert audit["verdict"] in {"PASS", "FAIL"}
    verify = verify_archive_checksums(run)
    assert verify["ok"], verify
    sums = (run / "SHA256SUMS").read_text()
    assert "audit.json" not in sums
    # Manifest digest stable after audit sidecar write
    man_line = next(ln for ln in sums.splitlines() if ln.endswith("  manifest.json"))
    digest = man_line.split()[0]
    import hashlib

    assert hashlib.sha256((run / "manifest.json").read_bytes()).hexdigest() == digest


def test_resume_equivalence(tmp_path: Path):
    ent, freeze, ds_sha, approval = _tiny_freeze(tmp_path)
    run = tmp_path / "run_resume"
    run.mkdir()
    hooks = MockHooks()

    def deadline():
        pass

    run_real_development(
        run,
        dataset=ent,
        freeze_path=freeze,
        dataset_sha256=ds_sha,
        device="cpu",
        deadline=deadline,
        approval=approval,
        hooks=hooks,
    )
    rows1 = (run / "pairs.jsonl").read_text()
    # Resume after complete must refuse
    with pytest.raises(SystemExit, match="already complete"):
        run_real_development(
            run,
            dataset=ent,
            freeze_path=freeze,
            dataset_sha256=ds_sha,
            device="cpu",
            deadline=deadline,
            approval=approval,
            hooks=MockHooks(),
        )
    assert rows1 == (run / "pairs.jsonl").read_text()


def test_missing_unrelated_refused(tmp_path: Path):
    ent, freeze_path, ds_sha, approval = _tiny_freeze(tmp_path)
    freeze = json.loads(freeze_path.read_text())
    freeze["pairs"]["development"][0]["unrelated_index"] = None
    freeze_path.write_text(json.dumps(freeze, indent=2) + "\n")
    run = tmp_path / "run_bad"
    run.mkdir()
    with pytest.raises(SystemExit, match="unrelated_index"):
        run_real_development(
            run,
            dataset=ent,
            freeze_path=freeze_path,
            dataset_sha256=ds_sha,
            device="cpu",
            deadline=lambda: None,
            approval=approval,
            hooks=MockHooks(),
        )


def test_approval_binding_mismatch(tmp_path: Path):
    ent, freeze, ds_sha, approval = _tiny_freeze(tmp_path)
    approval = dict(approval)
    approval["source_offset"] = -9
    run = tmp_path / "run_bind"
    run.mkdir()
    with pytest.raises(SystemExit, match="Approval binding mismatch"):
        run_real_development(
            run,
            dataset=ent,
            freeze_path=freeze,
            dataset_sha256=ds_sha,
            device="cpu",
            deadline=lambda: None,
            approval=approval,
            hooks=MockHooks(),
        )


def test_tampered_checkpoint_refused(tmp_path: Path):
    ent, freeze, ds_sha, approval = _tiny_freeze(tmp_path)
    run = tmp_path / "run_tamp"
    run.mkdir()
    # Write incomplete checkpoint row
    (run / "pairs.jsonl").write_text(
        json.dumps(
            {
                "pair": {
                    "donor_index": 4,
                    "recipient_index": 5,
                    "donor_id": "a",
                    "recipient_id": "b",
                    "unrelated_index": 0,
                },
                "rank": 8,
            }
        )
        + "\n"
    )
    # Need identity absent so it creates fresh — but pairs exist with missing controls
    with pytest.raises(SystemExit, match="missing controls"):
        run_real_development(
            run,
            dataset=ent,
            freeze_path=freeze,
            dataset_sha256=ds_sha,
            device="cpu",
            deadline=lambda: None,
            approval=approval,
            hooks=MockHooks(),
        )


def test_seconds_cap_and_approval_gates():
    with pytest.raises(SystemExit, match="exceeds stage cap"):
        main(["--stage", "smoke", "--seconds", "999999"])
    approval = json.loads(Path("experiments/003b/APPROVED_FREEZE.json").read_text())
    if not approval.get("sealed_test_approved"):
        with pytest.raises(SystemExit, match="sealed test not approved"):
            main(["--stage", "test", "--confirm-real-run", "--seconds", "30"])
    else:
        # Exploratory sealed may be authorized; confirmatory claim must remain false.
        assert approval.get("confirmatory_claim_authorized") is False
        assert approval.get("claim_mode", "exploratory") == "exploratory"
    if not approval.get("development_approved"):
        with pytest.raises(SystemExit, match="development not approved"):
            main(["--stage", "dev", "--confirm-real-run", "--synthetic-dev", "--seconds", "30"])


def test_pair_fingerprint_stable():
    p = {
        "donor_index": 1,
        "recipient_index": 2,
        "donor_id": "a",
        "recipient_id": "b",
        "unrelated_index": 3,
    }
    assert pair_fingerprint(p) == pair_fingerprint(dict(p))


def test_trailing_checkpoint_repair_and_duplicate_reject(tmp_path: Path):
    from platonic_swarm.dimreduce.dev import load_checkpoint_rows, pair_fingerprint
    _ent, freeze, _ds_sha, _approval = _tiny_freeze(tmp_path)
    freeze_obj = json.loads(freeze.read_text())
    fp = pair_fingerprint(freeze_obj["pairs"]["development"][0])
    run = tmp_path / "run_trail"
    run.mkdir()
    # Truncated trailing line should be discarded
    bad = run / "pairs.jsonl"
    bad.write_bytes(
        b'{"pair": {"donor_index": 4, "recipient_index": 5, "donor_id": "a", "recipient_id": "b", "unrelated_index": 0}, "rank": 8, "within_recipient_primary": 1'
    )
    rows, keys = load_checkpoint_rows(bad, allowed_fps={fp}, expected_ranks={8, 16, 32, 64, 128})
    assert rows == [] and keys == set()
    # Duplicate keys refused
    good = {
        "pair": freeze_obj["pairs"]["development"][0],
        "rank": 8,
        "within_recipient_primary": 1.0,
        "full_gain": 1.0,
        "full_shuffle_gains": [0.1, 0.1, 0.1],
        "compressed_gain": 1.0,
        "rank_shuffle_gains": [0.1, 0.1, 0.1],
        "unrelated_gain": 0.0,
        "mean_gain": 0.0,
        "norm_matched_gain": 0.0,
        "identity_gain": 0.0,
    }
    bad.write_text(json.dumps(good) + "\n" + json.dumps(good) + "\n")
    with pytest.raises(SystemExit, match="Duplicate checkpoint"):
        load_checkpoint_rows(bad, allowed_fps={fp}, expected_ranks={8, 16, 32, 64, 128})


def test_resume_identity_device_mismatch(tmp_path: Path):
    ent, freeze, ds_sha, approval = _tiny_freeze(tmp_path)
    run = tmp_path / "run_dev_mismatch"
    run.mkdir()
    out = run_real_development(
        run,
        dataset=ent,
        freeze_path=freeze,
        dataset_sha256=ds_sha,
        device="cpu",
        deadline=lambda: None,
        approval=approval,
        hooks=MockHooks(),
        limit_seconds=100,
    )
    assert out["manifest"]["status"] == "complete"
    # Strip checksums and mark incomplete to attempt resume with different device
    (run / "SHA256SUMS").unlink()
    ident = json.loads((run / "checkpoint_identity.json").read_text())
    ident["status"] = "running"
    (run / "checkpoint_identity.json").write_text(json.dumps(ident) + "\n")
    man = json.loads((run / "manifest.json").read_text())
    man["status"] = "running"
    del man["elapsed_seconds"]
    (run / "manifest.json").write_text(json.dumps(man) + "\n")
    with pytest.raises(SystemExit, match="Resume identity mismatch on device"):
        run_real_development(
            run,
            dataset=ent,
            freeze_path=freeze,
            dataset_sha256=ds_sha,
            device="cuda",
            deadline=lambda: None,
            approval=approval,
            hooks=MockHooks(),
            limit_seconds=100,
        )


def test_cli_resume_elapsed_not_double_counted(tmp_path: Path, monkeypatch):
    from platonic_swarm.dimreduce import runner as R

    run = tmp_path / "artifacts" / "dimreduce" / "resume_elapsed"
    run.mkdir(parents=True)
    (run / "manifest.json").write_text(
        json.dumps(
            {
                "stage": "dev",
                "status": "running",
                "elapsed_seconds": 100.0,
                "cumulative_elapsed_before": 40.0,
                "limit_seconds": 500,
            }
        )
        + "\n"
    )
    assert R._resume_elapsed(json.loads((run / "manifest.json").read_text())) == 100.0


def test_release_nulls_before_cache_clear(tmp_path: Path):
    """Exception during Smol phase still releases residency."""
    ent, freeze, ds_sha, approval = _tiny_freeze(tmp_path)
    run = tmp_path / "run_exc"
    run.mkdir()

    class Boom(MockHooks):
        def score_with_patch(self, *a, **k):
            raise RuntimeError("boom")

    boom = Boom()
    with pytest.raises(RuntimeError, match="boom"):
        run_real_development(
            run,
            dataset=ent,
            freeze_path=freeze,
            dataset_sha256=ds_sha,
            device="cpu",
            deadline=lambda: None,
            approval=approval,
            hooks=boom,
            limit_seconds=100,
        )
    assert boom.resident is None


def test_sealed_fail_closed_and_binding(tmp_path: Path):
    from platonic_swarm.dimreduce.dev import validate_sealed_approval_binding
    from platonic_swarm.dimreduce.test import FROZEN_RANK, run_synthetic_sealed

    # Fail closed without sealed approval via CLI when not authorized in repo freeze.
    live = json.loads(Path("experiments/003b/APPROVED_FREEZE.json").read_text())
    if not live.get("sealed_test_approved"):
        with pytest.raises(SystemExit, match="sealed test not approved"):
            main(["--stage", "test", "--confirm-real-run", "--seconds", "30"])

    _ent, freeze, ds_sha, _approval = _tiny_freeze(tmp_path)
    freeze_obj = json.loads(freeze.read_text())
    freeze_obj["selected_development_rank"] = FROZEN_RANK
    freeze_obj["operator_rank_full"] = 64
    freeze.write_text(json.dumps(freeze_obj, indent=2) + "\n")
    sealed = {
        "sealed_test_approved": True,
        "dataset_sha256": ds_sha,
        "source_offset": -5,
        "target_offset": -13,
        "scale_convention": "frobenius",
        "frozen_compressed_rank": FROZEN_RANK,
        "retention_fraction": 0.9,
        "claim_mode": "exploratory",
    }
    validate_sealed_approval_binding(sealed, freeze_obj, ds_sha, frozen_rank=FROZEN_RANK)
    sealed_bad = dict(sealed)
    sealed_bad["frozen_compressed_rank"] = 128
    with pytest.raises(SystemExit, match="frozen_compressed_rank"):
        validate_sealed_approval_binding(sealed_bad, freeze_obj, ds_sha, frozen_rank=FROZEN_RANK)

    run = tmp_path / "syn_sealed"
    run.mkdir()
    out = run_synthetic_sealed(run, claim_mode="exploratory")
    assert out["decision"]["claim_mode"] == "exploratory"
    assert out["decision"].get("confirmatory_success") is False
    assert (run / "SHA256SUMS").is_file()


def test_mock_sealed_single_rank(tmp_path: Path):
    from platonic_swarm.dimreduce.test import FROZEN_RANK, run_sealed_test

    ent, freeze, ds_sha, _approval = _tiny_freeze(tmp_path)
    freeze_obj = json.loads(freeze.read_text())
    # Put the development pair into test split for sealed mock
    freeze_obj["pairs"]["test"] = list(freeze_obj["pairs"]["development"])
    freeze_obj["pairs"]["development"] = []
    freeze_obj["selected_development_rank"] = FROZEN_RANK
    freeze_obj["operator_rank_full"] = 1536
    freeze.write_text(json.dumps(freeze_obj, indent=2) + "\n")
    sealed = {
        "sealed_test_approved": True,
        "development_approved": True,
        "dataset_sha256": ds_sha,
        "source_offset": -5,
        "target_offset": -13,
        "scale_convention": "frobenius",
        "frozen_compressed_rank": FROZEN_RANK,
        "retention_fraction": 0.9,
        "claim_mode": "exploratory",
    }
    run = tmp_path / "sealed_mock"
    run.mkdir()
    # Numerical rank from tiny width won't be 299 — expect SystemExit on override
    with pytest.raises(SystemExit, match="not available in fitted maps"):
        run_sealed_test(
            run,
            dataset=ent,
            freeze_path=freeze,
            dataset_sha256=ds_sha,
            device="cpu",
            deadline=lambda: None,
            approval=sealed,
            hooks=MockHooks(width=32),
            limit_seconds=100,
        )
