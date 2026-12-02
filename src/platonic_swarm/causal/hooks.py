"""Subject-token residual extract and patch via forward hooks."""
from __future__ import annotations

import torch


def n_blocks(model) -> int:
    return len(model.model.layers)


def hidden_index_for_block_offset(model, offset: int) -> tuple[int, int]:
    """Map negative block offset to documented hidden_states index and block index.

    `hidden_states[0]` is embeddings. For non-final blocks, `hidden_states[block+1]`
    matches the block output. In transformers≥4.57 Llama-like models, the **final**
    `hidden_states[-1]` entry is post-`model.model.norm`; the last block's pre-norm
    output is only available via a forward hook (which we use for extract/patch).
    """
    if offset >= 0:
        raise ValueError("Use negative offsets from the final block (e.g. -5, -9, -13)")
    blocks = n_blocks(model)
    block = blocks + offset
    if not 0 <= block < blocks:
        raise ValueError(f"Offset {offset} out of range for {blocks} blocks")
    return block + 1, block


def layer_module(model, block_index: int):
    return model.model.layers[block_index]


def _capture_block_output(model, inputs, block_index: int, token_index: int):
    captured = {}

    def hook(_module, _inp, output):
        tensor = output[0] if isinstance(output, tuple) else output
        captured["token"] = tensor[0, token_index].detach()
        captured["full"] = tensor.detach()

    handle = layer_module(model, block_index).register_forward_hook(hook)
    try:
        model.eval()
        with torch.inference_mode():
            out = model(**inputs, output_hidden_states=True, use_cache=False)
    finally:
        handle.remove()
    if "token" not in captured:
        raise RuntimeError("Block hook did not fire")
    return out, captured


def extract_subject_state(model, tokenizer, prompt: str, subject: str, layer_offset: int, device):
    """Extract block-output residual at the last subject token (hook path)."""
    multi = extract_subject_states_multi(model, tokenizer, prompt, subject, (layer_offset,), device)
    return {
        "vector": multi["vectors"][layer_offset],
        "location": multi["location"],
        "hidden_index": multi["hidden_indices"][layer_offset],
        "block_index": multi["block_indices"][layer_offset],
        "input_ids": multi["input_ids"],
    }


def extract_subject_states_multi(model, tokenizer, prompt: str, subject: str, layer_offsets, device):
    """One forward capturing subject residuals at several block offsets."""
    from platonic_swarm.causal.tokens import locate_subject_token

    loc = locate_subject_token(tokenizer, prompt, subject)
    inputs = tokenizer(prompt, return_tensors="pt").to(device)
    captured = {}
    hidden_indices = {}
    block_indices = {}
    handles = []
    for offset in layer_offsets:
        hidden_index, block_index = hidden_index_for_block_offset(model, offset)
        hidden_indices[offset] = hidden_index
        block_indices[offset] = block_index

        def make_hook(off):
            def hook(_module, _inp, output):
                tensor = output[0] if isinstance(output, tuple) else output
                captured[off] = tensor[0, loc["index"]].detach()
            return hook

        handles.append(layer_module(model, block_index).register_forward_hook(make_hook(offset)))
    try:
        model.eval()
        with torch.inference_mode():
            model(**inputs, use_cache=False)
    finally:
        for handle in handles:
            handle.remove()
    missing = [o for o in layer_offsets if o not in captured]
    if missing:
        raise RuntimeError(f"Missing hooked offsets: {missing}")
    return {
        "vectors": captured,
        "location": loc,
        "hidden_indices": hidden_indices,
        "block_indices": block_indices,
        "input_ids": inputs["input_ids"],
    }


def patch_and_forward(
    model,
    tokenizer,
    prompt: str,
    subject: str,
    layer_offset: int,
    replacement,
    device,
    *,
    return_hidden: bool = False,
):
    """Replace residual at subject token for one block; eval/inference; no KV cache."""
    from platonic_swarm.causal.tokens import locate_subject_token

    loc = locate_subject_token(tokenizer, prompt, subject)
    _, block_index = hidden_index_for_block_offset(model, layer_offset)
    inputs = tokenizer(prompt, return_tensors="pt").to(device)
    fires = {"count": 0}
    target = replacement.detach().to(device=device, dtype=next(model.parameters()).dtype)

    def hook(_module, _inp, output):
        fires["count"] += 1
        if isinstance(output, tuple):
            hidden = output[0].clone()
            hidden[0, loc["index"]] = target
            return (hidden,) + output[1:]
        hidden = output.clone()
        hidden[0, loc["index"]] = target
        return hidden

    handle = layer_module(model, block_index).register_forward_hook(hook)
    try:
        model.eval()
        with torch.inference_mode():
            out = model(
                **inputs,
                output_hidden_states=return_hidden,
                use_cache=False,
            )
    finally:
        handle.remove()
    if fires["count"] != 1:
        raise RuntimeError(f"Expected hook to fire once, fired {fires['count']}")
    return out, loc, fires["count"]


def verify_hook_matches_hidden_states(model, tokenizer, prompt: str, subject: str, layer_offset: int, device):
    """Check hook residual against output_hidden_states with final-norm caveat."""
    from platonic_swarm.causal.tokens import locate_subject_token

    loc = locate_subject_token(tokenizer, prompt, subject)
    hidden_index, block_index = hidden_index_for_block_offset(model, layer_offset)
    inputs = tokenizer(prompt, return_tensors="pt").to(device)
    out, captured = _capture_block_output(model, inputs, block_index, loc["index"])
    hook_tok = captured["token"].float().cpu()
    blocks = n_blocks(model)
    if block_index < blocks - 1:
        hs = out.hidden_states[hidden_index][0, loc["index"]].detach().float().cpu()
        if not torch.allclose(hook_tok, hs, atol=1e-5, rtol=1e-4):
            raise AssertionError("Hook residual != output_hidden_states at mapped index")
    else:
        # Final block: hidden_states[-1] is post-model.norm
        post = out.hidden_states[-1][0, loc["index"]].detach().float().cpu()
        normed = model.model.norm(captured["full"].to(device))[0, loc["index"]].detach().float().cpu()
        if not torch.allclose(normed, post, atol=1e-5, rtol=1e-4):
            raise AssertionError("Final-block norm(hook) != hidden_states[-1]")
    return True
