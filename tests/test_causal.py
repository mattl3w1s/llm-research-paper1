"""Synthetic / tiny-model tests for milestone 002 causal instrumentation."""
from pathlib import Path

import numpy as np
import pytest
import torch

from platonic_swarm.causal.dataset import verify_freeze
from platonic_swarm.causal.hooks import (
    extract_subject_state,
    patch_and_forward,
    verify_hook_matches_hidden_states,
)
from platonic_swarm.causal.maps import fit_frobenius_alignment
from platonic_swarm.causal.power import entities_for_eligible_pairs, required_n_paired
from platonic_swarm.causal.scoring import two_candidate_margin
from platonic_swarm.causal.synthetic import build_tiny_pair
from platonic_swarm.causal.tokens import locate_subject_token

DATASET = Path("experiments/002/entities.jsonl")
FREEZE = Path("experiments/002/freeze.json")


@pytest.fixture(scope="module")
def tiny():
    return build_tiny_pair(seed=1, device="cpu")


def test_freeze_and_dataset_hashes():
    entities, freeze, sha = verify_freeze(DATASET, FREEZE)
    assert len(entities) >= 300
    assert freeze["dataset_sha256"] == sha
    assert freeze["pair_counts"]["test"] >= 25
    cal = set(freeze["calibration_indices"])
    dev = set(freeze["development_indices"])
    test = set(freeze["test_indices"])
    assert not (cal & dev or cal & test or dev & test)


def test_no_overlap_with_prior_experiments():
    import json
    prior = set(Path("experiments/001/countries.txt").read_text().splitlines())
    for line in Path("experiments/001b/entities.jsonl").read_text().splitlines():
        prior.add(json.loads(line)["entity"])
    prior_cf = {p.casefold() for p in prior}
    for line in DATASET.read_text().splitlines():
        row = json.loads(line)
        assert row["subject"].casefold() not in prior_cf


def test_multi_token_subject_location(tiny):
    tokenizer, _, _ = tiny
    prompt = "The capital of New South Wales is"
    loc = locate_subject_token(tokenizer, prompt, "New South Wales")
    assert loc["n_tokens"] >= 2
    assert loc["index"] == loc["token_indices"][-1]


def test_ambiguous_subject_fails(tiny):
    tokenizer, _, _ = tiny
    with pytest.raises(ValueError):
        locate_subject_token(tokenizer, "The capital of X is", "NotPresent")


def test_hook_equivalence_and_identity_patch(tiny):
    tokenizer, _, recipient = tiny
    prompt = "The capital of Canada is"
    subject = "Canada"
    assert verify_hook_matches_hidden_states(recipient, tokenizer, prompt, subject, -1, "cpu")
    base = recipient(**tokenizer(prompt, return_tensors="pt"), use_cache=False).logits
    vec = extract_subject_state(recipient, tokenizer, prompt, subject, -1, "cpu")["vector"]
    out, _, fires = patch_and_forward(recipient, tokenizer, prompt, subject, -1, vec, "cpu")
    assert fires == 1
    assert torch.allclose(base, out.logits, atol=1e-5, rtol=1e-4)


def test_rectangular_frobenius_map():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(40, 16))
    w = rng.normal(size=(16, 24))
    y = x @ w * 3.0
    fit, diag = fit_frobenius_alignment(x, y)
    assert fit.rotation.shape == (16, 24)
    assert diag.scale > 0
    pred = fit.transform(x)
    # Scale is Frobenius ratio, not LS — expect substantial structure recovery
    assert pred.shape == y.shape
    corr = np.corrcoef(pred.ravel(), y.ravel())[0, 1]
    assert corr > 0.9


def test_scoring_finite(tiny):
    tokenizer, _, recipient = tiny
    m = two_candidate_margin(
        recipient, tokenizer, "The capital of Spain is", "Madrid", "Lisbon", "cpu"
    )
    assert np.isfinite(m["margin"])


def test_power_helpers():
    n = required_n_paired(0.2, 0.5, power=0.8)
    assert n >= 10
    ents = entities_for_eligible_pairs(25, eligibility_rate=0.4)
    assert ents >= 25


def test_runner_smoke(tmp_path, monkeypatch):
    from platonic_swarm.causal import runner

    sha = verify_freeze(DATASET, FREEZE)[2]
    # Keep artifacts under repo artifacts/ for consistency with runner
    runner.main([
        "--stage", "smoke",
        "--dataset-sha256", sha,
        "--seconds", "120",
        "--device", "cpu",
    ])
