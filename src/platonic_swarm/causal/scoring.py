"""Teacher-forced candidate answer scoring with fixed leading-space convention."""
from __future__ import annotations

import torch
import torch.nn.functional as F

LEADING_SPACE = " "  # frozen convention: answers scored as " {answer}"


def encode_teacher_force(tokenizer, prompt: str, answer: str):
    """Return (full_ids_cpu, prompt_len) for teacher-forced scoring."""
    if not answer:
        raise ValueError("Empty answer")
    continuation = LEADING_SPACE + answer
    prompt_ids = tokenizer(prompt, add_special_tokens=True, return_tensors="pt")["input_ids"][0]
    full = tokenizer(prompt + continuation, add_special_tokens=True, return_tensors="pt")
    full_ids = full["input_ids"][0]
    prompt_len = int(prompt_ids.shape[0])
    if not torch.equal(full_ids[:prompt_len], prompt_ids):
        cont_ids = tokenizer(continuation, add_special_tokens=False, return_tensors="pt")["input_ids"][0]
        full_ids = torch.cat([prompt_ids, cont_ids])
        prompt_len = int(prompt_ids.shape[0])
    if full_ids.shape[0] - prompt_len < 1:
        raise ValueError(f"No continuation tokens for answer {answer!r}")
    return full_ids, prompt_len


def logprob_from_ids(model, full_ids, prompt_len, device) -> float:
    full_ids = full_ids.unsqueeze(0).to(device)
    cont_len = full_ids.shape[1] - prompt_len
    with torch.inference_mode():
        logits = model(full_ids, use_cache=False).logits
    log_probs = F.log_softmax(logits[0, prompt_len - 1 : prompt_len - 1 + cont_len], dim=-1)
    targets = full_ids[0, prompt_len : prompt_len + cont_len]
    return float(log_probs.gather(1, targets.unsqueeze(1)).squeeze(1).sum().item())


def continuation_logprob(model, tokenizer, prompt: str, answer: str, device) -> float:
    """Sum of log-probs of continuation tokens for `prompt + leading_space + answer`."""
    full_ids, prompt_len = encode_teacher_force(tokenizer, prompt, answer)
    return logprob_from_ids(model, full_ids, prompt_len, device)


def two_candidate_margin(model, tokenizer, prompt: str, donor_answer: str, recipient_answer: str, device):
    """margin = logP(donor) - logP(recipient) under teacher forcing."""
    lp_d = continuation_logprob(model, tokenizer, prompt, donor_answer, device)
    lp_r = continuation_logprob(model, tokenizer, prompt, recipient_answer, device)
    return {
        "logprob_donor": lp_d,
        "logprob_recipient": lp_r,
        "margin": lp_d - lp_r,
        "prefers_donor": lp_d > lp_r,
    }


def prefers_own_answer(model, tokenizer, prompt: str, own_answer: str, other_answer: str, device) -> bool:
    m = two_candidate_margin(model, tokenizer, prompt, own_answer, other_answer, device)
    return m["logprob_donor"] > m["logprob_recipient"]
