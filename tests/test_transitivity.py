"""Unit/synthetic tests for 003a map composition and fail-closed runner."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from platonic_swarm.causal.maps import fit_frobenius_alignment
from platonic_swarm.transitivity.maps import (
    alignment_to_affine,
    compose_affine,
    compose_alignments,
    fit_pair_maps,
    shuffled_chain_maps,
)
from platonic_swarm.transitivity.synthetic import build_tiny_triple


def test_affine_composition_matches_sequential():
    rng = np.random.default_rng(0)
    n, da, db, dc = 50, 6, 5, 7
    z = rng.normal(size=(n, 4))
    xa = z @ rng.normal(size=(4, da))
    xb = z @ rng.normal(size=(4, db))
    xc = z @ rng.normal(size=(4, dc))
    ab, _ = fit_frobenius_alignment(xa, xb)
    bc, _ = fit_frobenius_alignment(xb, xc)
    composed = compose_alignments(ab, bc)
    sequential = bc.transform(ab.transform(xa))
    assert np.allclose(composed.transform(xa), sequential, atol=1e-9)


def test_rectangular_maps_and_centering_scale():
    rng = np.random.default_rng(1)
    xa = rng.normal(size=(30, 10)) + 3.0
    xb = rng.normal(size=(30, 4)) - 1.0
    fit, diag = fit_frobenius_alignment(xa, xb)
    aff = alignment_to_affine(fit)
    assert aff.weight.shape == (10, 4)
    assert np.allclose(aff.transform(xa), fit.transform(xa), atol=1e-10)
    assert diag.scale == pytest.approx(fit.scale)


def test_compose_scale_product_and_shuffled_differs():
    rng = np.random.default_rng(2)
    z = rng.normal(size=(40, 5))
    xa = z @ rng.normal(size=(5, 8))
    xb = z @ rng.normal(size=(5, 6))
    xc = z @ rng.normal(size=(5, 7))
    maps = fit_pair_maps(xa, xb, xc)
    assert maps["composed_abc"].scale == pytest.approx(maps["ab"].scale * maps["bc"].scale)
    shuffled = shuffled_chain_maps(xa, xb, xc, seed=9)
    assert not np.allclose(
        shuffled.transform(xa), maps["composed_abc"].transform(xa), atol=1e-2
    )


def test_compose_rejects_dim_mismatch():
    rng = np.random.default_rng(0)
    a = alignment_to_affine(fit_frobenius_alignment(rng.normal(size=(10, 3)), rng.normal(size=(10, 4)))[0])
    b = alignment_to_affine(fit_frobenius_alignment(rng.normal(size=(10, 5)), rng.normal(size=(10, 2)))[0])
    with pytest.raises(ValueError):
        compose_affine(a, b)


def test_tiny_triple_widths_differ():
    tok, a, b, c = build_tiny_triple(seed=0, device="cpu")
    assert a.config.hidden_size != b.config.hidden_size
    assert b.config.hidden_size != c.config.hidden_size
    assert a.config.hidden_size != c.config.hidden_size
    assert tok is not None


def test_sealed_test_fail_closed_without_approval():
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "platonic_swarm.transitivity",
            "--stage",
            "test",
            "--seconds",
            "10",
            "--confirm-real-run",
        ],
        check=False,
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    blob = (proc.stderr + proc.stdout).lower()
    assert (
        "sealed" in blob
        or "approved_freeze" in blob
        or "not authorized" in blob
        or "not implemented" in blob
    )


def test_overlap_check_detects_prior(tmp_path: Path):
    root = Path.cwd()
    candidate = tmp_path / "entities.jsonl"
    # Reuse a known 002 subject
    first = json.loads(Path("experiments/002/entities.jsonl").read_text().splitlines()[0])
    candidate.write_text(json.dumps(first) + "\n")
    proc = subprocess.run(
        [sys.executable, "scripts/003a_overlap_check.py", str(candidate), "--root", str(root)],
        check=False,
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    assert "Overlap check failed" in proc.stderr or "Overlap check failed" in proc.stdout


def test_overlap_check_clean_synthetic(tmp_path: Path):
    root = Path.cwd()
    candidate = tmp_path / "entities.jsonl"
    row = {
        "id": "003a_synth:unique_subject_xyz",
        "subject": "Zz Unique Admin District 003a Prep",
        "prompt": "The capital of Zz Unique Admin District 003a Prep is",
        "answer": "Zz Unique Capital 003a Prep",
        "answer_aliases": [],
        "subject_aliases": [],
        "class": "synth",
        "source_url": "https://example.invalid/003a-prep",
    }
    candidate.write_text(json.dumps(row) + "\n")
    proc = subprocess.run(
        [sys.executable, "scripts/003a_overlap_check.py", str(candidate), "--root", str(root)],
        check=False,
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
