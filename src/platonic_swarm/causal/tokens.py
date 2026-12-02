"""Locate the last token overlapping the subject span."""
from __future__ import annotations


def locate_subject_token(tokenizer, prompt: str, subject: str) -> dict:
    """Return subject token index using offset mapping; fail on ambiguity."""
    if subject not in prompt:
        raise ValueError(f"Subject {subject!r} not found in prompt {prompt!r}")
    # Prefer the occurrence inside the fixed template cue.
    needle = f"of {subject} is"
    pos = prompt.find(needle)
    if pos < 0:
        pos = prompt.find(subject)
        subject_start = pos
        subject_end = pos + len(subject)
    else:
        subject_start = pos + len("of ")
        subject_end = subject_start + len(subject)
    if prompt[subject_start:subject_end] != subject:
        raise ValueError("Subject span mismatch")

    encoded = tokenizer(
        prompt,
        return_offsets_mapping=True,
        add_special_tokens=True,
        return_tensors=None,
    )
    offsets = encoded["offset_mapping"]
    # Hugging Face may return list[tuple] or tensor-like; normalize.
    offsets = [(int(a), int(b)) for a, b in offsets]
    overlapping = []
    for i, (start, end) in enumerate(offsets):
        if end <= start:
            continue  # special tokens
        # Inclusive overlap with [subject_start, subject_end)
        if start < subject_end and end > subject_start:
            overlapping.append(i)
    if not overlapping:
        raise ValueError(f"No token overlaps subject span for {subject!r}")
    # Ambiguity: another non-contiguous overlapping cluster earlier/later.
    # Require contiguous indices.
    if overlapping != list(range(overlapping[0], overlapping[-1] + 1)):
        raise ValueError(f"Non-contiguous subject token span for {subject!r}: {overlapping}")
    return {
        "index": overlapping[-1],
        "token_indices": overlapping,
        "char_start": subject_start,
        "char_end": subject_end,
        "n_tokens": len(overlapping),
    }
