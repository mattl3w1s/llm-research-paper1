"""Injectable extract/score/generate backends for 003c.

Default ``DevelopmentHooks`` call proven 002 causal infrastructure with **numerical**
activation vectors. Tests may inject ``mock_hooks`` (label-based) only when
``allow_mock=True``; production paths must use default hooks.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from platonic_swarm.darkmem.eligibility import prefer_from_margin
from platonic_swarm.darkmem.intervention import (
    extract_state_np,
    generate_clean,
    generate_with_patch,
    score_clean,
    score_patched,
)
from platonic_swarm.darkmem.models import load_pinned, release_model, resolve_device


@dataclass
class DevelopmentHooks:
    """Production hooks: numerical extract / patch / generate via causal.*."""

    load_fn: Callable | None = None
    release_fn: Callable | None = None
    # Optional overrides for tests that still want numerical tiny models
    extract_fn: Callable | None = None
    margin_fn: Callable | None = None
    patch_score_fn: Callable | None = None
    generate_fn: Callable | None = None
    generate_patch_fn: Callable | None = None
    _loaded: list = field(default_factory=list)

    def resolve_device(self, device: str) -> str:
        return resolve_device(device)

    def load(self, alias: str, device: str):
        if self.load_fn is not None:
            out = self.load_fn(alias, device)
            self._loaded.append(alias)
            return out
        pin, tok, model = load_pinned(alias, device)
        self._loaded.append(alias)
        return pin, tok, model

    def release(self) -> None:
        if self.release_fn is not None:
            self.release_fn()
        else:
            release_model()
        self._loaded.clear()

    def extract_state(self, model, tokenizer, prompt: str, subject: str, offset: int, device):
        if self.extract_fn is not None:
            return self.extract_fn(model, tokenizer, prompt, subject, offset, device)
        return extract_state_np(model, tokenizer, prompt, subject, offset, device)

    def two_candidate_margin(self, model, tokenizer, prompt, canonical, foil, device):
        if self.margin_fn is not None:
            return self.margin_fn(model, tokenizer, prompt, canonical, foil, device)
        return score_clean(model, tokenizer, prompt, canonical, foil, device)

    def score_with_patch(
        self,
        model,
        tokenizer,
        *,
        prompt: str,
        subject: str,
        canonical: str,
        foil: str,
        patch_vector,
        layer_offset: int,
        device,
        condition: str | None = None,
    ):
        if self.patch_score_fn is not None:
            return self.patch_score_fn(
                model,
                tokenizer,
                prompt=prompt,
                subject=subject,
                canonical=canonical,
                foil=foil,
                patch_vector=patch_vector,
                layer_offset=layer_offset,
                device=device,
                condition=condition,
            )
        # Reject string condition labels — must be numerical activations
        if isinstance(patch_vector, str):
            raise TypeError(
                "score_with_patch requires a numerical patch vector, "
                f"got condition label {patch_vector!r}"
            )
        return score_patched(
            model,
            tokenizer,
            prompt=prompt,
            subject=subject,
            canonical=canonical,
            foil=foil,
            patch_vec=patch_vector,
            layer_offset=layer_offset,
            device=device,
        )

    def generate(self, model, tokenizer, prompt: str, device) -> str:
        if self.generate_fn is not None:
            return self.generate_fn(model, tokenizer, prompt, device)
        return generate_clean(model, tokenizer, prompt, device)

    def generate_with_patch(
        self,
        model,
        tokenizer,
        *,
        prompt: str,
        subject: str,
        layer_offset: int,
        patch_vector,
        device,
        condition: str | None = None,
    ) -> dict:
        if self.generate_patch_fn is not None:
            return self.generate_patch_fn(
                model,
                tokenizer,
                prompt=prompt,
                subject=subject,
                layer_offset=layer_offset,
                patch_vector=patch_vector,
                device=device,
                condition=condition,
            )
        if isinstance(patch_vector, str):
            raise TypeError(
                "generate_with_patch requires a numerical patch vector, "
                f"got condition label {patch_vector!r}"
            )
        return generate_with_patch(
            model,
            tokenizer,
            prompt=prompt,
            subject=subject,
            layer_offset=layer_offset,
            patch_vec=patch_vector,
            device=device,
        )


def mock_hooks(
    *,
    donor_known_ids: set[int] | None = None,
    recipient_fail_ids: set[int] | None = None,
    aligned_recover_ids: set[int] | None = None,
    control_recover: dict[str, set[int]] | None = None,
    subject_to_index: dict[str, int] | None = None,
    answer_by_index: dict[int, str] | None = None,
    seed: int = 0,
) -> DevelopmentHooks:
    """Label-based mock for lightweight tests only (not production evidence)."""
    donor_known_ids = donor_known_ids or set()
    recipient_fail_ids = recipient_fail_ids or set()
    aligned_recover_ids = aligned_recover_ids or set()
    control_recover = control_recover or {}
    subject_to_index = subject_to_index or {}
    answer_by_index = answer_by_index or {}
    rng = np.random.default_rng(seed)
    state: dict[str, Any] = {"current_index": None}

    class _Model:
        def __init__(self, alias: str):
            self.alias = alias

    def _resolve_idx(prompt: str, entity: dict | None = None) -> int:
        if entity is not None and entity.get("subject") in subject_to_index:
            return int(subject_to_index[entity["subject"]])
        # Prefer prompt subject match over stale extract state
        matches = [
            int(idx)
            for subj, idx in subject_to_index.items()
            if subj and subj in prompt
        ]
        if matches:
            # Longest subject wins on substring collisions
            best = max(
                (subj for subj in subject_to_index if subj and subj in prompt),
                key=len,
            )
            return int(subject_to_index[best])
        if state["current_index"] is not None:
            return int(state["current_index"])
        return 0

    def load(alias, device):
        return {"alias": alias}, {"alias": alias}, _Model(alias)

    def release():
        return None

    def extract(model, tokenizer, prompt, subject, offset, device):
        if subject in subject_to_index:
            state["current_index"] = subject_to_index[subject]
        return rng.normal(size=8).astype(np.float64)

    def margin(model, tokenizer, prompt, canonical, foil, device):
        idx = _resolve_idx(prompt)
        alias = getattr(model, "alias", "smol")
        prefer = (idx in donor_known_ids) if alias == "qwen" else (idx not in recipient_fail_ids)
        m = 1.2 if prefer else -1.1
        return {
            "logprob_donor": float(m),
            "logprob_recipient": 0.0,
            "margin": float(m),
            "prefers_donor": prefer_from_margin(m),
            "prefers_canonical": prefer_from_margin(m),
        }

    def _condition_name(kw) -> str:
        if kw.get("condition"):
            return str(kw["condition"])
        patch = kw.get("patch_vector")
        if isinstance(patch, str):
            return patch
        return "aligned"

    def patch_score(model, tokenizer, **kw):
        # Prefer explicit condition name; numerical vectors alone are opaque to mocks
        entity = kw.get("entity")
        prompt = kw["prompt"]
        idx = _resolve_idx(prompt, entity=entity)
        cond = _condition_name(kw)
        if cond == "aligned":
            recover_set = aligned_recover_ids
        elif str(cond).startswith("shuffled"):
            recover_set = control_recover.get(cond, control_recover.get("shuffled", set()))
        else:
            recover_set = control_recover.get(str(cond), set())
        prefer = idx in recover_set
        m = 1.0 if prefer else -1.0
        return {
            "margin": m,
            "prefers_donor": prefer,
            "prefers_canonical": prefer,
            "logprob_donor": m,
            "logprob_recipient": 0.0,
        }

    def generate(model, tokenizer, prompt, device):
        idx = _resolve_idx(prompt)
        ans = answer_by_index.get(idx, f"City{idx}")
        alias = getattr(model, "alias", "smol")
        if alias == "qwen" and idx in donor_known_ids:
            return ans
        if alias == "smol" and idx not in recipient_fail_ids:
            return ans
        return f"Wrong{idx}"

    def gen_patch(model, tokenizer, **kw):
        prompt = kw["prompt"]
        idx = _resolve_idx(prompt, entity=kw.get("entity"))
        cond = _condition_name(kw)
        if cond == "aligned":
            recover_set = aligned_recover_ids
        elif str(cond).startswith("shuffled"):
            recover_set = control_recover.get(cond, control_recover.get("shuffled", set()))
        else:
            recover_set = control_recover.get(str(cond), set())
        ans = answer_by_index.get(idx, f"City{idx}")
        text = ans if idx in recover_set else f"Wrong{idx}"
        return {"raw_text": text, "extracted": text, "hook_fires": 1, "protocol": "mock"}

    return DevelopmentHooks(
        load_fn=load,
        release_fn=release,
        extract_fn=extract,
        margin_fn=margin,
        patch_score_fn=patch_score,
        generate_fn=generate,
        generate_patch_fn=gen_patch,
    )
