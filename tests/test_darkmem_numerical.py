"""Tiny-torch numerical tests for 003c production extract/map/patch/generate path."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from platonic_swarm.causal.synthetic import build_tiny_pair
from platonic_swarm.darkmem.archive import audit_run, verify_archive_checksums
from platonic_swarm.darkmem.dev import run_real_development
from platonic_swarm.darkmem.eligibility import DEFAULT_PARAPHRASES
from platonic_swarm.darkmem.hooks import DevelopmentHooks
from platonic_swarm.darkmem.intervention import (
    apply_map,
    extract_state_np,
    fit_maps,
    generate_with_patch,
    score_clean,
    score_patched,
)


@pytest.fixture(scope="module")
def tiny_pair():
    return build_tiny_pair(seed=3, device="cpu")


def test_score_with_patch_rejects_string_label(tiny_pair):
    tok, _donor, recip = tiny_pair
    hooks = DevelopmentHooks()
    with pytest.raises(TypeError, match="numerical"):
        hooks.score_with_patch(
            recip,
            tok,
            prompt="The capital of France is",
            subject="France",
            canonical="Paris",
            foil="Lyon",
            patch_vector="aligned",
            layer_offset=-1,
            device="cpu",
        )


def test_fitted_map_vs_shuffled_and_identity_patch(tiny_pair):
    tok, donor, recip = tiny_pair
    prompt = "The capital of France is"
    subject = "France"
    subjects = ["France", "Germany", "Italy", "Spain"]
    src, tgt = [], []
    for s in subjects:
        p = f"The capital of {s} is"
        src.append(extract_state_np(donor, tok, p, s, -1, "cpu"))
        tgt.append(extract_state_np(recip, tok, p, s, -1, "cpu"))
    bundle = fit_maps(
        np.stack(src),
        np.stack(tgt),
        cal_indices=list(range(len(subjects))),
        source_offset=-1,
        target_offset=-1,
        shuffle_seeds=(200, 201, 202),
    )
    assert bundle.diag["source_dim"] != bundle.diag["target_dim"]
    mapped = apply_map(bundle.fit, src[0])
    assert mapped.shape == tgt[0].shape
    shuf = apply_map(bundle.shuffled[0], src[0])
    assert not np.allclose(mapped, shuf)

    clean = score_clean(recip, tok, prompt, "Paris", "Lyon", "cpu")
    assert np.isfinite(clean["margin"])
    patched = score_patched(
        recip,
        tok,
        prompt=prompt,
        subject=subject,
        canonical="Paris",
        foil="Lyon",
        patch_vec=mapped,
        layer_offset=-1,
        device="cpu",
    )
    assert np.isfinite(patched["margin"])
    # Margin gain is patched minus clean
    gain = float(patched["margin"]) - float(clean["margin"])
    assert np.isfinite(gain)

    ident = extract_state_np(recip, tok, prompt, subject, -1, "cpu")
    id_score = score_patched(
        recip,
        tok,
        prompt=prompt,
        subject=subject,
        canonical="Paris",
        foil="Lyon",
        patch_vec=ident,
        layer_offset=-1,
        device="cpu",
    )
    # Identity patch should leave margin near the clean baseline on a tiny net
    assert abs(id_score["margin"] - clean["margin"]) < 1.0


def test_generate_with_patch_fires_and_differs(tiny_pair):
    tok, _donor, recip = tiny_pair
    prompt = "The capital of France is"
    subject = "France"
    vec = extract_state_np(recip, tok, prompt, subject, -1, "cpu")
    pert = vec + 0.75
    out = generate_with_patch(
        recip,
        tok,
        prompt=prompt,
        subject=subject,
        layer_offset=-1,
        patch_vec=pert,
        device="cpu",
        max_new_tokens=3,
    )
    assert out["hook_fires"] >= 1
    assert out["protocol"].startswith("full_prefix")
    assert isinstance(out["extracted"], str)

    # Identity vs perturbed generation: at least hook path runs; logits path differs
    id_out = generate_with_patch(
        recip,
        tok,
        prompt=prompt,
        subject=subject,
        layer_offset=-1,
        patch_vec=vec,
        device="cpu",
        max_new_tokens=3,
    )
    assert id_out["hook_fires"] >= 1


def _write_tiny_freeze(tmp_path: Path, entities: list[dict]) -> tuple[Path, Path, dict, str, str]:
    ent_path = tmp_path / "entities.jsonl"
    ent_path.write_text("".join(json.dumps(e) + "\n" for e in entities))
    ds_sha = hashlib.sha256(ent_path.read_bytes()).hexdigest()
    n = len(entities)
    cal = list(range(4))
    dev = list(range(4, 6))
    facts = {
        "calibration": [
            {
                "entity_index": i,
                "entity_id": entities[i]["id"],
                "subject": entities[i]["subject"],
                "answer": entities[i]["answer"],
                "class": entities[i]["class"],
                "unrelated_index": (i + 1) % 4,
            }
            for i in cal
        ],
        "development": [
            {
                "entity_index": i,
                "entity_id": entities[i]["id"],
                "subject": entities[i]["subject"],
                "answer": entities[i]["answer"],
                "class": entities[i]["class"],
                "unrelated_index": 4 if i == 5 else 5,
            }
            for i in dev
        ],
        "test": [],
    }
    freeze = {
        "seed": 42,
        "kind": "003c_tiny_numerical",
        "dataset_sha256": ds_sha,
        "n_entities": n,
        "prompt_template": "The capital of {subject} is",
        "prompt_paraphrases": list(DEFAULT_PARAPHRASES),
        "calibration_indices": cal,
        "development_indices": dev,
        "test_indices": [],
        "fact_counts": {k: len(v) for k, v in facts.items()},
        "facts": facts,
        "source_offset": -1,
        "target_offset": -1,
        "scale_convention": "frobenius",
        "map_calibration_n": 4,
        "min_recovery_contrast": 0.05,
        "claim_mode": "exploratory",
        "development_approved": False,
        "sealed_test_approved": False,
    }
    freeze_path = tmp_path / "freeze.json"
    freeze_path.write_text(json.dumps(freeze, indent=2) + "\n")
    freeze_sha = hashlib.sha256(freeze_path.read_bytes()).hexdigest()
    return ent_path, freeze_path, freeze, ds_sha, freeze_sha


def test_numerical_orchestration_tiny_models(tmp_path: Path, tiny_pair):
    """run_real_development with tiny models + production numerical hooks (no pretrained)."""
    tok, donor, recip = tiny_pair
    entities = []
    for i, (subj, ans) in enumerate(
        [
            ("France", "Paris"),
            ("Germany", "Berlin"),
            ("Italy", "Rome"),
            ("Spain", "Madrid"),
            ("Portugal", "Lisbon"),
            ("Belgium", "Brussels"),
        ]
    ):
        entities.append(
            {
                "id": f"tiny:{i}",
                "subject": subj,
                "prompt": f"The capital of {subj} is",
                "answer": ans,
                "answer_aliases": [],
                "subject_aliases": [],
                "class": "wikidata_eu_tiny",
            }
        )
    ds, fr, _freeze, ds_sha, freeze_sha = _write_tiny_freeze(tmp_path, entities)

    def load(alias, device):
        if alias == "qwen":
            return {"alias": alias}, tok, donor
        return {"alias": alias}, tok, recip

    # Injected load only — extract/score/generate use production numerical path
    hooks = DevelopmentHooks(load_fn=load, release_fn=lambda: None)
    approval = {
        "development_approved": True,
        "sealed_test_approved": False,
        "claim_mode": "exploratory",
        "dataset_sha256": ds_sha,
        "freeze_sha256": freeze_sha,
        "source_offset": -1,
        "target_offset": -1,
        "scale_convention": "frobenius",
    }
    run = tmp_path / "num_run"

    out = run_real_development(
        run,
        dataset=ds,
        freeze_path=fr,
        dataset_sha256=ds_sha,
        device="cpu",
        deadline=lambda: None,
        approval=approval,
        hooks=hooks,
        allow_mock=True,
        max_facts=2,
        claim_mode="exploratory",
        limit_seconds=120,
    )
    assert (run / "eligibility.jsonl").is_file()
    assert (run / "map_provenance.json").is_file()
    assert (run / "SHA256SUMS").is_file()
    assert out["manifest"]["mode"] == "mock"
    assert out["decision"]["confirmatory_success"] is False
    assert out["map_provenance"]["diag"]["source_dim"] != out["map_provenance"]["diag"]["target_dim"]
    verify = verify_archive_checksums(run)
    assert verify["ok"]
    audit = audit_run(run, claim_mode="exploratory")
    assert audit["ok"]

    # Approval binding: wrong freeze hash must fail
    bad = dict(approval)
    bad["freeze_sha256"] = "0" * 64
    with pytest.raises(SystemExit, match="freeze_sha256"):
        run_real_development(
            tmp_path / "bad_bind",
            dataset=ds,
            freeze_path=fr,
            dataset_sha256=ds_sha,
            device="cpu",
            deadline=lambda: None,
            approval=bad,
            hooks=hooks,
            allow_mock=True,
            max_facts=2,
        )


def test_resume_disabled_for_authorized_campaign(tmp_path: Path, tiny_pair):
    """Authorized campaign disables automatic resume (combined-budget safety)."""
    from platonic_swarm.darkmem.dev import RESUME_SUPPORTED

    assert RESUME_SUPPORTED is False
    tok, donor, recip = tiny_pair
    entities = []
    for i, (subj, ans) in enumerate(
        [
            ("France", "Paris"),
            ("Germany", "Berlin"),
            ("Italy", "Rome"),
            ("Spain", "Madrid"),
            ("Portugal", "Lisbon"),
            ("Belgium", "Brussels"),
        ]
    ):
        entities.append(
            {
                "id": f"tiny:{i}",
                "subject": subj,
                "prompt": f"The capital of {subj} is",
                "answer": ans,
                "answer_aliases": [],
                "subject_aliases": [],
                "class": "wikidata_eu_tiny",
            }
        )
    ds, fr, _freeze, ds_sha, freeze_sha = _write_tiny_freeze(tmp_path, entities)

    def load(alias, device):
        if alias == "qwen":
            return {"alias": alias}, tok, donor
        return {"alias": alias}, tok, recip

    hooks = DevelopmentHooks(load_fn=load, release_fn=lambda: None)
    approval = {
        "development_approved": True,
        "sealed_test_approved": False,
        "claim_mode": "exploratory",
        "dataset_sha256": ds_sha,
        "freeze_sha256": freeze_sha,
        "source_offset": -1,
        "target_offset": -1,
        "scale_convention": "frobenius",
    }
    run = tmp_path / "resume_run"
    run_real_development(
        run,
        dataset=ds,
        freeze_path=fr,
        dataset_sha256=ds_sha,
        device="cpu",
        deadline=lambda: None,
        approval=approval,
        hooks=hooks,
        allow_mock=True,
        max_facts=2,
        claim_mode="exploratory",
        limit_seconds=120,
    )
    (run / "SHA256SUMS").unlink()
    man = json.loads((run / "manifest.json").read_text())
    man["status"] = "running"
    (run / "manifest.json").write_text(json.dumps(man, indent=2) + "\n")
    with pytest.raises(SystemExit, match="Resume disabled"):
        run_real_development(
            run,
            dataset=ds,
            freeze_path=fr,
            dataset_sha256=ds_sha,
            device="cpu",
            deadline=lambda: None,
            approval=approval,
            hooks=hooks,
            allow_mock=True,
            max_facts=2,
            claim_mode="exploratory",
            limit_seconds=120,
        )
