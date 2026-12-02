"""Synthetic dark-memory fixtures for prep validation (no real models)."""
from __future__ import annotations

import numpy as np

from platonic_swarm.darkmem.eligibility import (
    DEFAULT_PARAPHRASES,
    FROZEN_PROBE_IDS,
    ScoreResult,
    answers_match,
    classify_fact,
    recovered,
    select_foil,
    strict_majority_threshold,
)
from platonic_swarm.geometry import Alignment


def synthetic_score_board(
    *,
    n_facts: int = 80,
    donor_known_rate: float = 0.85,
    among_donor_fail_rate: float = 0.45,
    seed: int = 0,
) -> list[dict]:
    """Build synthetic per-fact clean scores and bucket labels (strict majority)."""
    rng = np.random.default_rng(seed)
    thr = strict_majority_threshold(len(DEFAULT_PARAPHRASES))
    rows = []
    for i in range(n_facts):
        donor_ok = rng.random() < donor_known_rate
        if donor_ok:
            recip_fail = rng.random() < among_donor_fail_rate
            recip_known = not recip_fail and rng.random() < 0.7
        else:
            recip_fail = rng.random() < 0.3
            recip_known = not recip_fail and rng.random() < 0.2
        subject = f"Subject{i}"
        answer = f"City{i}"
        foil = f"Town{i}"

        def board(
            prefer: bool,
            n_success: int | None = None,
            *,
            _subject=subject,
            _foil=foil,
        ) -> list[ScoreResult]:
            # For prefer=True use >= thr successes; for fail-all use 0 successes
            if prefer:
                n_ok = n_success if n_success is not None else thr
            else:
                n_ok = 0
            scores = []
            for j, (pid, tmpl) in enumerate(zip(FROZEN_PROBE_IDS, DEFAULT_PARAPHRASES, strict=True)):
                ok = j < n_ok
                scores.append(
                    ScoreResult(
                        prompt=tmpl.format(subject=_subject),
                        prefer_canonical=ok,
                        margin=1.2 if ok else -1.1,
                        probe_id=pid,
                        ok=True,
                        foil=_foil,
                    )
                )
            return scores

        donor_scores = board(donor_ok, n_success=thr if donor_ok else 0)
        if recip_fail:
            recipient_scores = board(False)
        elif recip_known:
            recipient_scores = board(True, n_success=thr)
        else:
            # mixed: exactly thr-1 successes → not known under strict majority
            recipient_scores = board(True, n_success=max(0, thr - 1))

        clf = classify_fact(donor_scores=donor_scores, recipient_scores=recipient_scores)
        rows.append(
            {
                "entity_index": i,
                "entity_id": f"wikidata_syn_demo:Q{i}",
                "subject": subject,
                "answer": answer,
                "foil": foil,
                "class": f"wikidata_{'us' if i % 2 == 0 else 'fr'}_syn",
                "classification": clf,
                "donor_scores": donor_scores,
                "recipient_scores": recipient_scores,
            }
        )
    return rows


def synthetic_recovery_outcomes(
    eligible_rows: list[dict],
    *,
    aligned_rate: float = 0.20,
    shuffled_rate: float = 0.02,
    unrelated_rate: float = 0.015,
    norm_rate: float = 0.01,
    identity_rate: float = 0.03,
    within_alt_rate: float = 0.08,
    margin_mean: float = 0.6,
    seed: int = 1,
) -> list[dict]:
    """Attach patched recovery flags for controls on already-eligible facts."""
    rng = np.random.default_rng(seed)
    out = []
    for i, row in enumerate(eligible_rows):
        clean_prefer = False
        aligned = rng.random() < aligned_rate
        shuffled = rng.random() < shuffled_rate
        unrelated = rng.random() < unrelated_rate
        norm = rng.random() < norm_rate
        ident = rng.random() < identity_rate
        within = rng.random() < within_alt_rate
        margin = margin_mean + 0.3 * rng.normal() if aligned else -0.2 + 0.2 * rng.normal()
        out.append(
            {
                **{k: v for k, v in row.items() if k not in {"donor_scores", "recipient_scores"}},
                "clean_prefer_canonical": clean_prefer,
                "aligned_recovered": recovered(
                    clean_prefer_canonical=clean_prefer, patched_prefer_canonical=aligned
                ),
                "shuffled_recovered": recovered(
                    clean_prefer_canonical=clean_prefer, patched_prefer_canonical=shuffled
                ),
                "unrelated_recovered": recovered(
                    clean_prefer_canonical=clean_prefer, patched_prefer_canonical=unrelated
                ),
                "norm_matched_recovered": recovered(
                    clean_prefer_canonical=clean_prefer, patched_prefer_canonical=norm
                ),
                "identity_recovered": recovered(
                    clean_prefer_canonical=clean_prefer, patched_prefer_canonical=ident
                ),
                "within_alt_recovered": recovered(
                    clean_prefer_canonical=clean_prefer, patched_prefer_canonical=within
                ),
                "margin_gain": float(margin),
                "control_seed_hint": int(i),
                "aligned_generation_ok": bool(aligned and rng.random() < 0.7),
                "shuffled_generation_ok": bool(shuffled and rng.random() < 0.5),
                "unrelated_generation_ok": False,
                "norm_matched_generation_ok": False,
                "identity_generation_ok": bool(ident and rng.random() < 0.5),
                "clean_recipient_generation_ok": False,
                "clean_donor_generation_ok": True,
            }
        )
    return out


def verify_alias_and_recovery_arithmetic() -> dict:
    checks = []
    checks.append(("alias_match", answers_match("Paris", "paris", ["Lutetia"])))
    checks.append(("alias_reject", not answers_match("Lyon", "Paris", ["Lutetia"])))
    checks.append(
        ("recovery_true", recovered(clean_prefer_canonical=False, patched_prefer_canonical=True))
    )
    checks.append(
        (
            "recovery_false_already",
            not recovered(clean_prefer_canonical=True, patched_prefer_canonical=True),
        )
    )
    checks.append(
        (
            "recovery_false_still",
            not recovered(clean_prefer_canonical=False, patched_prefer_canonical=False),
        )
    )
    checks.append(("majority_4", strict_majority_threshold(4) == 3))
    foil = select_foil(canonical="Paris", candidates=["Lyon", "Paris", "Berlin"], aliases=[])
    checks.append(("foil_select", foil in {"Lyon", "Berlin"}))
    board = synthetic_score_board(n_facts=40, seed=3)
    eligible = [r for r in board if r["classification"]["bucket"] == "darkmem_eligible"]
    outcomes = synthetic_recovery_outcomes(eligible, seed=4)
    # 2/4 must NOT count as known
    from platonic_swarm.darkmem.eligibility import ScoreResult as SR

    two = [
        SR("p", True, 1.0, probe_id="a", ok=True),
        SR("p", True, 1.0, probe_id="b", ok=True),
        SR("p", False, -1.0, probe_id="c", ok=True),
        SR("p", False, -1.0, probe_id="d", ok=True),
    ]
    fail = [SR("p", False, -1.0, probe_id=x, ok=True) for x in "abcd"]
    clf = classify_fact(donor_scores=two, recipient_scores=fail)
    checks.append(("strict_majority_rejects_2_of_4", not clf["donor_known"]))
    ok = all(c[1] for c in checks) and len(eligible) > 0 and len(outcomes) == len(eligible)
    return {
        "ok": ok,
        "checks": [{"name": n, "ok": bool(v)} for n, v in checks],
        "n_eligible": len(eligible),
        "n_outcomes": len(outcomes),
    }


def identity_alignment(d_in: int, d_out: int) -> Alignment:
    rot = np.eye(d_in, d_out)
    return Alignment(np.zeros(d_in), np.zeros(d_out), rot, 1.0)
