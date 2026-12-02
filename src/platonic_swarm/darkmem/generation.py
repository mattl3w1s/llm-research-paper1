"""Mandatory secondary free-generation recovery conventions for 003c."""
from __future__ import annotations

from dataclasses import dataclass

from platonic_swarm.darkmem.eligibility import answers_match, normalize_answer

# Frozen decoding settings (do not retune on test).
GENERATION_SETTINGS = {
    "do_sample": False,  # greedy
    "max_new_tokens": 8,
    "temperature": None,
    "stop_on_newline": True,
}


@dataclass(frozen=True)
class GenerationOutcome:
    prompt: str
    raw_text: str
    extracted: str
    matches_canonical: bool
    condition: str  # clean_donor|clean_recipient|aligned|shuffled|...


def extract_answer_span(text: str) -> str:
    """Take first line / clause after generation; strip punctuation edges."""
    raw = str(text or "")
    if GENERATION_SETTINGS["stop_on_newline"]:
        raw = raw.split("\n", 1)[0]
    # Stop at sentence end if present
    for sep in (".", ";", "?"):
        if sep in raw:
            raw = raw.split(sep, 1)[0]
    return " ".join(raw.strip().strip("\"'").split())


def generation_matches(
    raw_text: str,
    canonical: str,
    aliases: list[str] | None = None,
) -> GenerationOutcome:
    extracted = extract_answer_span(raw_text)
    ok = answers_match(extracted, canonical, aliases)
    return GenerationOutcome(
        prompt="",
        raw_text=raw_text,
        extracted=extracted,
        matches_canonical=ok,
        condition="",
    )


def summarize_generation_secondary(rows: list[dict]) -> dict:
    """Aggregate secondary generation metrics from fact rows with generation_* fields."""
    def rate(key: str) -> float | None:
        vals = [bool(r.get(key)) for r in rows if key in r]
        if not vals:
            return None
        return float(sum(vals) / len(vals))

    return {
        "settings": dict(GENERATION_SETTINGS),
        "n": len(rows),
        "aligned_generation_rate": rate("aligned_generation_ok"),
        "shuffled_generation_rate": rate("shuffled_generation_ok"),
        "unrelated_generation_rate": rate("unrelated_generation_ok"),
        "norm_matched_generation_rate": rate("norm_matched_generation_ok"),
        "identity_generation_rate": rate("identity_generation_ok"),
        "clean_recipient_generation_rate": rate("clean_recipient_generation_ok"),
        "clean_donor_generation_rate": rate("clean_donor_generation_ok"),
        "recipient_known_retention_rate": rate("recipient_known_generation_ok"),
        "note": (
            "Secondary only. Spontaneous generation ≠ two-candidate preference. "
            "Do not infer prior storage from recovery."
        ),
        "normalization": "casefold_whitespace_exact_canonical_or_alias",
        "example_norm": normalize_answer("  Paris "),
    }
