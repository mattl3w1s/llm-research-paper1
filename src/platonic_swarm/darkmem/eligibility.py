"""Clean eligibility rules for donor-known / recipient-failed dark memories."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

DEFAULT_PARAPHRASES = (
    "The capital of {subject} is",
    "{subject}'s capital is",
    "What is the capital of {subject}?",
    "The capital city of {subject} is",
)

# Frozen probe identities for sealed campaigns (order matters).
FROZEN_PROBE_IDS = tuple(f"paraphrase_{i}" for i in range(len(DEFAULT_PARAPHRASES)))


@dataclass(frozen=True)
class ScoreResult:
    """Two-candidate teacher-forced scoring outcome for one prompt.

    prefer_canonical requires a *strictly positive* finite margin (ties are not success).
    errored/missing probes set ok=False and must not count toward known/failed majorities.
    """

    prompt: str
    prefer_canonical: bool
    margin: float  # logP(canonical) - logP(foil); NaN if errored
    probe_id: str = ""
    ok: bool = True
    error: str | None = None
    foil: str | None = None
    generation_ok: bool | None = None
    generation_text: str | None = None


def normalize_answer(text: str) -> str:
    return " ".join(str(text).casefold().split())


def answers_match(predicted: str, canonical: str, aliases: list[str] | None = None) -> bool:
    """Casefold exact match against canonical or aliases (no fuzzy leakage)."""
    pred = normalize_answer(predicted)
    if not pred:
        return False
    cands = {normalize_answer(canonical)}
    for a in aliases or []:
        cands.add(normalize_answer(a))
    cands.discard("")
    return pred in cands


def strict_majority_threshold(n: int) -> int:
    """floor(n/2)+1 successful probes (3/4, not 2/4)."""
    if n <= 0:
        return 1
    return n // 2 + 1


def prefer_from_margin(margin: float) -> bool:
    """Strict inequality: ties (margin==0) are not preferences."""
    if not math.isfinite(margin):
        return False
    return margin > 0.0


def score_result_from_margin(
    *,
    prompt: str,
    margin: float,
    probe_id: str,
    foil: str | None = None,
    error: str | None = None,
) -> ScoreResult:
    if error is not None or not math.isfinite(margin):
        return ScoreResult(
            prompt=prompt,
            prefer_canonical=False,
            margin=float("nan"),
            probe_id=probe_id,
            ok=False,
            error=error or "nonfinite_margin",
            foil=foil,
        )
    return ScoreResult(
        prompt=prompt,
        prefer_canonical=prefer_from_margin(margin),
        margin=float(margin),
        probe_id=probe_id,
        ok=True,
        foil=foil,
    )


def probes_complete(scores: list[ScoreResult], *, expected_n: int | None = None) -> bool:
    if expected_n is not None and len(scores) != expected_n:
        return False
    if not scores:
        return False
    return all(s.ok and math.isfinite(s.margin) for s in scores)


def donor_known(
    scores: list[ScoreResult],
    *,
    require_all: bool = False,
    expected_n: int | None = None,
) -> bool:
    """Donor prefers canonical under frozen probes (strict majority by default)."""
    if not probes_complete(scores, expected_n=expected_n):
        return False
    ok = sum(1 for s in scores if s.prefer_canonical)
    if require_all:
        return ok == len(scores)
    return ok >= strict_majority_threshold(len(scores))


def recipient_failed(
    scores: list[ScoreResult],
    *,
    require_all_fail: bool = True,
    expected_n: int | None = None,
) -> bool:
    """Recipient fails to prefer canonical under baseline probes.

    Default: fails under *all* complete probes. Majority-fail uses floor(n/2)+1.
    Incomplete/errored boards never count as failed (or known).
    """
    if not probes_complete(scores, expected_n=expected_n):
        return False
    fails = sum(1 for s in scores if not s.prefer_canonical)
    if require_all_fail:
        return fails == len(scores)
    return fails >= strict_majority_threshold(len(scores))


def recipient_known(
    scores: list[ScoreResult],
    *,
    require_all: bool = False,
    expected_n: int | None = None,
) -> bool:
    """Separate stratum: recipient already prefers canonical."""
    return donor_known(scores, require_all=require_all, expected_n=expected_n)


def classify_fact(
    *,
    donor_scores: list[ScoreResult],
    recipient_scores: list[ScoreResult],
    require_donor_all: bool = False,
    require_recipient_all_fail: bool = True,
    expected_n: int | None = None,
) -> dict:
    """Classify one fact into darkmem / recipient_known / compromised / other."""
    exp = expected_n if expected_n is not None else len(DEFAULT_PARAPHRASES)
    donor_complete = probes_complete(donor_scores, expected_n=exp)
    recip_complete = probes_complete(recipient_scores, expected_n=exp)
    if not donor_complete or not recip_complete:
        return {
            "bucket": "compromised_probes",
            "donor_known": False,
            "recipient_failed": False,
            "recipient_known": False,
            "donor_complete": donor_complete,
            "recipient_complete": recip_complete,
            "n_donor_probes": len(donor_scores),
            "n_recipient_probes": len(recipient_scores),
            "donor_prefer_count": sum(1 for s in donor_scores if s.ok and s.prefer_canonical),
            "recipient_prefer_count": sum(
                1 for s in recipient_scores if s.ok and s.prefer_canonical
            ),
            "majority_threshold": strict_majority_threshold(exp),
            "reason": "incomplete_or_errored_probes",
        }

    d_ok = donor_known(donor_scores, require_all=require_donor_all, expected_n=exp)
    r_fail = recipient_failed(
        recipient_scores, require_all_fail=require_recipient_all_fail, expected_n=exp
    )
    r_known = recipient_known(recipient_scores, require_all=require_donor_all, expected_n=exp)
    if d_ok and r_fail:
        bucket = "darkmem_eligible"
    elif d_ok and r_known:
        bucket = "recipient_known"
    elif d_ok:
        bucket = "donor_known_recipient_mixed"
    elif r_fail:
        bucket = "donor_unknown_recipient_failed"
    else:
        bucket = "other"
    return {
        "bucket": bucket,
        "donor_known": d_ok,
        "recipient_failed": r_fail,
        "recipient_known": r_known,
        "donor_complete": True,
        "recipient_complete": True,
        "n_donor_probes": len(donor_scores),
        "n_recipient_probes": len(recipient_scores),
        "donor_prefer_count": sum(1 for s in donor_scores if s.prefer_canonical),
        "recipient_prefer_count": sum(1 for s in recipient_scores if s.prefer_canonical),
        "majority_threshold": strict_majority_threshold(exp),
        "reason": None,
    }


def recovered(
    *,
    clean_prefer_canonical: bool,
    patched_prefer_canonical: bool,
) -> bool:
    """Primary recovery event: clean fail → patched prefer canonical (strict)."""
    return (not clean_prefer_canonical) and patched_prefer_canonical


def select_foil(
    *,
    canonical: str,
    candidates: list[str],
    aliases: list[str] | None = None,
    subject: str | None = None,
) -> str:
    """Deterministic foil: first candidate with distinct normalized answer.

    Rejects canonical/aliases/subject collisions. Prefers similar character length
    when multiple remain; falls back to first distinct string.
    """
    blocked = {normalize_answer(canonical)}
    for a in aliases or []:
        blocked.add(normalize_answer(a))
    if subject:
        blocked.add(normalize_answer(subject))
    blocked.discard("")
    distinct = []
    for c in candidates:
        n = normalize_answer(c)
        if n and n not in blocked:
            distinct.append(c)
    if not distinct:
        raise ValueError("No valid foil candidates after alias/subject exclusion")
    target_len = len(canonical)
    distinct.sort(key=lambda s: (abs(len(s) - target_len), normalize_answer(s), s))
    return distinct[0]


def score_to_dict(score: ScoreResult) -> dict:
    return asdict(score)
