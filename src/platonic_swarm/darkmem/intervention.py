"""Numerical extract / map / patch / generate helpers for 003c (002 infrastructure)."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import torch

from platonic_swarm.causal.hooks import (
    extract_subject_state,
    hidden_index_for_block_offset,
    layer_module,
)
from platonic_swarm.causal.maps import fit_frobenius_alignment
from platonic_swarm.causal.runner import _score_with_patch
from platonic_swarm.causal.scoring import two_candidate_margin
from platonic_swarm.causal.tokens import locate_subject_token
from platonic_swarm.darkmem.eligibility import prefer_from_margin
from platonic_swarm.darkmem.generation import GENERATION_SETTINGS, extract_answer_span
from platonic_swarm.geometry import Alignment
from platonic_swarm.transitivity.rngutil import control_seed_u32

SHUFFLE_SEEDS = (200, 201, 202)
IDENTITY_PATCH_ATOL = 1e-5


@dataclass
class MapBundle:
    fit: Alignment
    diag: dict
    shuffled: list[Alignment]
    shuffle_seeds: tuple[int, ...]
    cal_indices: list[int]
    source_offset: int
    target_offset: int


def extract_state_np(model, tokenizer, prompt: str, subject: str, offset: int, device) -> np.ndarray:
    out = extract_subject_state(model, tokenizer, prompt, subject, offset, device)
    vec = out["vector"].detach().float().cpu().numpy()
    if not np.isfinite(vec).all():
        raise RuntimeError("Nonfinite extracted activation")
    return vec.astype(np.float64)


def fit_maps(
    cal_src: np.ndarray,
    cal_tgt: np.ndarray,
    *,
    cal_indices: list[int],
    source_offset: int,
    target_offset: int,
    shuffle_seeds: tuple[int, ...] = SHUFFLE_SEEDS,
) -> MapBundle:
    fit, diag = fit_frobenius_alignment(cal_src, cal_tgt)
    shuffled = []
    for seed in shuffle_seeds:
        rng = np.random.default_rng(seed)
        perm = rng.permutation(len(cal_tgt))
        fit_s, _ = fit_frobenius_alignment(cal_src, cal_tgt[perm])
        shuffled.append(fit_s)
    return MapBundle(
        fit=fit,
        diag={
            "rank": diag.rank,
            "scale": diag.scale,
            "source_dim": diag.source_dim,
            "target_dim": diag.target_dim,
            "source_frobenius": diag.source_frobenius,
            "target_frobenius": diag.target_frobenius,
        },
        shuffled=shuffled,
        shuffle_seeds=tuple(shuffle_seeds),
        cal_indices=list(cal_indices),
        source_offset=int(source_offset),
        target_offset=int(target_offset),
    )


def apply_map(fit: Alignment, vec: np.ndarray) -> np.ndarray:
    out = fit.transform(np.asarray(vec, dtype=np.float64).reshape(1, -1))[0]
    if not np.isfinite(out).all():
        raise RuntimeError("Nonfinite mapped activation")
    return out


def norm_matched_random(template: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = rng.normal(size=template.shape).astype(np.float64)
    n = float(np.linalg.norm(v))
    t = float(np.linalg.norm(template))
    if n <= 0 or t <= 0 or not math.isfinite(n) or not math.isfinite(t):
        raise RuntimeError("Degenerate norm-matched random control")
    return v * (t / n)


def to_torch(vec: np.ndarray, *, device, dtype) -> torch.Tensor:
    return torch.tensor(np.asarray(vec, dtype=np.float64), device=device, dtype=dtype)


def score_clean(model, tokenizer, prompt, canonical, foil, device) -> dict:
    m = two_candidate_margin(model, tokenizer, prompt, canonical, foil, device)
    if not math.isfinite(m["margin"]):
        raise RuntimeError("Nonfinite clean margin")
    return {
        **m,
        "prefers_canonical": prefer_from_margin(float(m["margin"])),
    }


def score_patched(
    model,
    tokenizer,
    *,
    prompt: str,
    subject: str,
    canonical: str,
    foil: str,
    patch_vec: np.ndarray | torch.Tensor,
    layer_offset: int,
    device,
) -> dict:
    if isinstance(patch_vec, np.ndarray):
        dtype = next(model.parameters()).dtype
        patch = to_torch(patch_vec, device=device, dtype=dtype)
    else:
        patch = patch_vec
    m = _score_with_patch(
        model,
        tokenizer,
        prompt,
        subject,
        canonical,
        foil,
        patch,
        layer_offset,
        device,
    )
    if not math.isfinite(m["margin"]):
        raise RuntimeError("Nonfinite patched margin")
    return {
        **m,
        "prefers_canonical": prefer_from_margin(float(m["margin"])),
        "hook_path": "causal.runner._score_with_patch",
    }


def generate_clean(model, tokenizer, prompt: str, device, *, max_new_tokens: int | None = None) -> str:
    max_new = int(max_new_tokens or GENERATION_SETTINGS["max_new_tokens"])
    ids = tokenizer(prompt, return_tensors="pt")["input_ids"].to(device)
    with torch.inference_mode():
        out = model.generate(ids, do_sample=False, max_new_tokens=max_new, use_cache=False)
    text = tokenizer.decode(out[0][ids.shape[1] :], skip_special_tokens=True)
    return extract_answer_span(text)


def generate_with_patch(
    model,
    tokenizer,
    *,
    prompt: str,
    subject: str,
    layer_offset: int,
    patch_vec: np.ndarray | torch.Tensor,
    device,
    max_new_tokens: int | None = None,
) -> dict:
    """Greedy decode with subject-token residual replaced on every full-prefix forward.

    Protocol: ``use_cache=False``; each step runs a full forward over the growing
    prefix and re-applies the patch only at the frozen subject token index. Generated
    token positions are never patched. No answer-bearing continuation or foil is
    present in the generation input.
    """
    max_new = int(max_new_tokens or GENERATION_SETTINGS["max_new_tokens"])
    loc = locate_subject_token(tokenizer, prompt, subject)
    _, block_index = hidden_index_for_block_offset(model, layer_offset)
    dtype = next(model.parameters()).dtype
    if isinstance(patch_vec, np.ndarray):
        target = to_torch(patch_vec, device=device, dtype=dtype)
    else:
        target = patch_vec.detach().to(device=device, dtype=dtype)

    ids = tokenizer(prompt, return_tensors="pt")["input_ids"].to(device)
    prompt_len = int(ids.shape[1])
    if loc["index"] >= prompt_len:
        raise RuntimeError("Subject token index outside prompt")
    fires_total = 0
    eos_id = tokenizer.eos_token_id

    for _ in range(max_new):
        fires = {"n": 0}

        def hook(_m, _i, output, _loc=loc, _target=target, _fires=fires):
            _fires["n"] += 1
            if isinstance(output, tuple):
                hidden = output[0].clone()
                hidden[0, _loc["index"]] = _target
                return (hidden,) + output[1:]
            hidden = output.clone()
            hidden[0, _loc["index"]] = _target
            return hidden

        handle = layer_module(model, block_index).register_forward_hook(hook)
        try:
            with torch.inference_mode():
                logits = model(ids, use_cache=False).logits
        finally:
            handle.remove()
        if fires["n"] != 1:
            raise RuntimeError(f"generate_with_patch hook fires={fires['n']}")
        fires_total += fires["n"]
        next_id = int(torch.argmax(logits[0, -1]).item())
        ids = torch.cat([ids, torch.tensor([[next_id]], device=device)], dim=1)
        if eos_id is not None and next_id == eos_id:
            break

    text = tokenizer.decode(ids[0, prompt_len:], skip_special_tokens=True)
    return {
        "raw_text": text,
        "extracted": extract_answer_span(text),
        "hook_fires": fires_total,
        "subject_index": int(loc["index"]),
        "protocol": "full_prefix_use_cache_false_reapply_subject_patch",
    }


def identity_l2(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


def control_seed(campaign_seed: int, entity_index: int, entity_id: str, name: str) -> int:
    pairish = {
        "donor_index": entity_index,
        "recipient_index": entity_index,
        "donor_id": entity_id,
        "recipient_id": entity_id,
        "unrelated_index": None,
    }
    return control_seed_u32(campaign_seed, pairish, name)


def probe_board(
    hooks,
    model,
    tokenizer,
    *,
    entity: dict,
    paraphrases: tuple[str, ...],
    probe_ids: tuple[str, ...],
    foil: str,
    device: str,
) -> list:
    """Score all frozen paraphrases with finite-score enforcement."""
    from platonic_swarm.darkmem.eligibility import score_result_from_margin

    scores = []
    subject = entity["subject"]
    canonical = entity["answer"]
    for pid, tmpl in zip(probe_ids, paraphrases, strict=True):
        prompt = tmpl.format(subject=subject)
        try:
            m = hooks.two_candidate_margin(
                model, tokenizer, prompt, canonical, foil, device
            )
            scores.append(
                score_result_from_margin(
                    prompt=prompt,
                    margin=float(m["margin"]),
                    probe_id=pid,
                    foil=foil,
                )
            )
        except Exception as exc:  # noqa: BLE001 — persist into board
            scores.append(
                score_result_from_margin(
                    prompt=prompt,
                    margin=float("nan"),
                    probe_id=pid,
                    foil=foil,
                    error=repr(exc),
                )
            )
    return scores
