"""Bounded transitivity CLI. Smoke is synthetic; dev/test fail closed until approved freeze."""
from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
import torch

from platonic_swarm.causal.hooks import extract_subject_state, patch_and_forward
from platonic_swarm.causal.maps import fit_frobenius_alignment
from platonic_swarm.causal.tokens import locate_subject_token
from platonic_swarm.transitivity.maps import (
    alignment_to_affine,
    fit_pair_maps,
    shuffled_chain_maps,
)
from platonic_swarm.transitivity.synthetic import build_tiny_triple

MAX_SECONDS = {"smoke": 120, "smoke-real": 1800, "dev": 7200, "test": 259200}
APPROVAL_MARKER = Path("experiments/003a/APPROVED_FREEZE.json")
# Instrumentation-only prompts for real smoke (not a confirmatory split).
SMOKE_REAL_FACTS = [
    {"subject": "France", "prompt": "The capital of France is", "answer": "Paris"},
    {"subject": "Germany", "prompt": "The capital of Germany is", "answer": "Berlin"},
    {"subject": "Italy", "prompt": "The capital of Italy is", "answer": "Rome"},
    {"subject": "Spain", "prompt": "The capital of Spain is", "answer": "Madrid"},
    {"subject": "Japan", "prompt": "The capital of Japan is", "answer": "Tokyo"},
    {"subject": "Canada", "prompt": "The capital of Canada is", "answer": "Ottawa"},
    {"subject": "Australia", "prompt": "The capital of Australia is", "answer": "Canberra"},
    {"subject": "Brazil", "prompt": "The capital of Brazil is", "answer": "Brasília"},
]


def resolve_device(name: str) -> str:
    if name != "auto":
        return name
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def require_approved_freeze(stage: str) -> dict:
    if not APPROVAL_MARKER.is_file():
        raise SystemExit(
            f"Stage {stage} is fail-closed: missing {APPROVAL_MARKER}. "
            "Write an approved freeze before real runs."
        )
    data = json.loads(APPROVAL_MARKER.read_text())
    if not data.get("approved"):
        raise SystemExit(f"{APPROVAL_MARKER} exists but approved!=true")
    if stage == "test" and not data.get("sealed_test_approved"):
        raise SystemExit(
            "Sealed confirmatory test not approved "
            "(APPROVED_FREEZE.sealed_test_approved must be true)."
        )
    if stage == "dev" and data.get("stage") not in {"development", "dev", None}:
        # Allow development marker; reject if file only authorizes something else later.
        pass
    return data


def load_pinned(alias: str, device: str):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    pins = json.loads(Path("models.lock.json").read_text())
    if alias not in pins:
        raise SystemExit(f"Missing pin for {alias}; run models:pin {alias}")
    pin = pins[alias]
    tok = AutoTokenizer.from_pretrained(
        pin["repo"], revision=pin["revision"], local_files_only=True
    )
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    dtype = torch.float32 if device == "cpu" else torch.float16
    model = (
        AutoModelForCausalLM.from_pretrained(
            pin["repo"],
            revision=pin["revision"],
            torch_dtype=dtype,
            local_files_only=True,
        )
        .to(device)
        .eval()
    )
    return pins[alias], tok, model


def _release(*objs):
    import gc

    for obj in objs:
        del obj
    gc.collect()
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()
    elif torch.cuda.is_available():
        torch.cuda.empty_cache()


def run_smoke(run: Path, args, manifest: dict) -> None:
    device = resolve_device(args.device)
    manifest["device"] = device
    tokenizer, model_a, model_b, model_c = build_tiny_triple(seed=0, device=device)
    checks = []

    def record(name, ok, detail=None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            raise AssertionError(f"Smoke check failed: {name}: {detail}")

    prompt = "The capital of New South Wales is"
    subject = "New South Wales"
    loc = locate_subject_token(tokenizer, prompt, subject)
    record("multi_token_subject", loc["n_tokens"] >= 1, loc)

    va = extract_subject_state(model_a, tokenizer, prompt, subject, -1, device)["vector"]
    vb = extract_subject_state(model_b, tokenizer, prompt, subject, -1, device)["vector"]
    vc = extract_subject_state(model_c, tokenizer, prompt, subject, -1, device)["vector"]
    record(
        "distinct_widths",
        len({va.numel(), vb.numel(), vc.numel()}) == 3,
        {"a": int(va.numel()), "b": int(vb.numel()), "c": int(vc.numel())},
    )

    rng = np.random.default_rng(0)
    n = 40
    da, db, dc = int(va.numel()), int(vb.numel()), int(vc.numel())
    xa = rng.normal(size=(n, da))
    # Latent shared factors → B and C spaces (affine + noise)
    z = rng.normal(size=(n, 8))
    wb = rng.normal(size=(8, db))
    wc = rng.normal(size=(8, dc))
    xb = z @ wb + rng.normal(scale=0.05, size=(n, db))
    xc = z @ wc + rng.normal(scale=0.05, size=(n, dc))
    # Also generate A from same latent for well-posed maps
    wa = rng.normal(size=(8, da))
    xa = z @ wa + rng.normal(scale=0.05, size=(n, da))

    maps = fit_pair_maps(xa, xb, xc)
    ab, bc, ac = maps["ab"], maps["bc"], maps["ac"]
    composed = maps["composed_abc"]
    direct_affine = alignment_to_affine(ac)
    # Sequential apply equals composed affine
    mid = ab.transform(xa)
    seq = bc.transform(mid)
    cmp = composed.transform(xa)
    record("compose_matches_sequential", np.allclose(seq, cmp, atol=1e-8, rtol=1e-8), None)
    record(
        "composed_not_identical_to_direct",
        not np.allclose(cmp, direct_affine.transform(xa), atol=1e-3),
        {
            "mean_abs_diff": float(np.mean(np.abs(cmp - direct_affine.transform(xa)))),
        },
    )
    # Scale product on composed metadata
    record(
        "composed_scale_product",
        composed.scale is not None
        and abs(composed.scale - float(ab.scale) * float(bc.scale)) < 1e-12,
        {"composed_scale": composed.scale, "ab": ab.scale, "bc": bc.scale},
    )

    shuffled = shuffled_chain_maps(xa, xb, xc, seed=1)
    record(
        "shuffled_chain_differs",
        not np.allclose(shuffled.transform(xa[:5]), composed.transform(xa[:5]), atol=1e-2),
        None,
    )

    # Patch instrumentation on C with composed vector (sanity; not a real result)
    donor_vec = composed.transform(xa[0])
    patched, _, fires = patch_and_forward(
        model_c,
        tokenizer,
        prompt,
        subject,
        -1,
        torch.tensor(donor_vec, dtype=next(model_c.parameters()).dtype, device=device),
        device,
    )
    record("composed_patch_fires_once", fires == 1, fires)
    record("composed_patch_finite_logits", torch.isfinite(patched.logits).all().item(), None)

    # Rectangular direct A→C
    fit_ac, diag_ac = fit_frobenius_alignment(xa, xc)
    record("rectangular_ac", fit_ac.rotation.shape == (da, dc), diag_ac.__dict__)

    # Checkpoint-style persistence of tiny analysis artifact
    pairs_path = run / "pairs.jsonl"
    with pairs_path.open("w") as f:
        for i in range(5):
            row = {
                "i": i,
                "direct_norm": float(np.linalg.norm(direct_affine.transform(xa[i]))),
                "composed_norm": float(np.linalg.norm(composed.transform(xa[i]))),
            }
            f.write(json.dumps(row) + "\n")
            f.flush()
    record("pairs_jsonl_rows", sum(1 for _ in pairs_path.open()) == 5, None)

    manifest["checks"] = checks
    manifest["status"] = "complete"
    (run / "report.md").write_text(
        "# 003a transitivity smoke\n\n"
        f"Status: complete\nChecks: {len(checks)}\n"
        "Composition is mathematical map composition, not a forward pass through B.\n"
    )


def run_smoke_real(run: Path, args, manifest: dict) -> None:
    """Bounded real A/B/C instrumentation smoke after OLMo pin (not confirmatory)."""
    from platonic_swarm.causal.hooks import n_blocks, verify_hook_matches_hidden_states

    device = resolve_device(args.device)
    manifest["device"] = device
    offset = -5
    checks = []

    def record(name, ok, detail=None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            raise AssertionError(f"Smoke-real check failed: {name}: {detail}")

    pins = {}
    widths = {}
    states = {"qwen": [], "smol": [], "olmo": []}

    for alias in ("qwen", "smol", "olmo"):
        pin, tok, model = load_pinned(alias, device)
        pins[alias] = pin
        record(f"{alias}_n_blocks", n_blocks(model) >= 4, n_blocks(model))
        fact0 = SMOKE_REAL_FACTS[0]
        record(
            f"{alias}_hook_equiv",
            verify_hook_matches_hidden_states(
                model, tok, fact0["prompt"], fact0["subject"], -1, device
            ),
        )
        loc = locate_subject_token(tok, fact0["prompt"], fact0["subject"])
        record(f"{alias}_subject_token", loc["n_tokens"] >= 1, loc)
        for fact in SMOKE_REAL_FACTS:
            out = extract_subject_state(
                model, tok, fact["prompt"], fact["subject"], offset, device
            )
            vec = out["vector"].detach().float().cpu().numpy()
            record(f"{alias}_finite_{fact['subject']}", np.isfinite(vec).all(), None)
            states[alias].append(vec)
        widths[alias] = int(states[alias][0].shape[0])
        # Identity patch on last model pass
        identity = extract_subject_state(
            model, tok, fact0["prompt"], fact0["subject"], offset, device
        )["vector"]
        patched, _, fires = patch_and_forward(
            model, tok, fact0["prompt"], fact0["subject"], offset, identity, device
        )
        record(f"{alias}_identity_patch_fires", fires == 1, fires)
        record(
            f"{alias}_identity_logits_finite",
            torch.isfinite(patched.logits).all().item(),
            None,
        )
        _release(model, tok, patched, identity)

    # A differs from B/C; B and C may share width (SmolLM2 and OLMo-2 both 2048).
    record(
        "a_differs_from_bc_widths",
        widths["qwen"] != widths["smol"] and widths["qwen"] != widths["olmo"],
        widths,
    )
    xa = np.stack(states["qwen"])
    xb = np.stack(states["smol"])
    xc = np.stack(states["olmo"])
    maps = fit_pair_maps(xa, xb, xc)
    composed = maps["composed_abc"]
    direct = alignment_to_affine(maps["ac"])
    seq = maps["bc"].transform(maps["ab"].transform(xa))
    record("compose_matches_sequential", np.allclose(seq, composed.transform(xa), atol=1e-6), None)
    record(
        "composed_scale_product",
        abs(composed.scale - maps["ab"].scale * maps["bc"].scale) < 1e-12,
        {"scale": composed.scale},
    )
    # Patch composed A→B→C vector into OLMo
    _pin_c, tok_c, model_c = load_pinned("olmo", device)
    donor = composed.transform(xa[0])
    dtype = next(model_c.parameters()).dtype
    patched, _, fires = patch_and_forward(
        model_c,
        tok_c,
        SMOKE_REAL_FACTS[0]["prompt"],
        SMOKE_REAL_FACTS[0]["subject"],
        offset,
        torch.tensor(donor, dtype=dtype, device=device),
        device,
    )
    record("olmo_composed_patch_fires", fires == 1, fires)
    record("olmo_composed_patch_finite", torch.isfinite(patched.logits).all().item(), None)
    _release(model_c, tok_c, patched)

    manifest["pins"] = pins
    manifest["widths"] = widths
    manifest["layer_offset"] = offset
    manifest["n_smoke_facts"] = len(SMOKE_REAL_FACTS)
    manifest["map_diagnostics"] = maps["diagnostics"]
    manifest["direct_vs_composed_mean_abs"] = float(
        np.mean(np.abs(direct.transform(xa) - composed.transform(xa)))
    )
    manifest["checks"] = checks
    manifest["status"] = "complete"
    manifest["note"] = (
        "Real A/B/C instrumentation smoke only; not development or confirmatory. "
        "Map composition is mathematical, not a forward pass through B."
    )
    (run / "report.md").write_text(
        "# 003a real-model transitivity smoke\n\n"
        f"Status: complete\nDevice: {device}\n"
        f"Pins: qwen/smol/olmo @ locked revisions\n"
        f"Widths: {widths}\n"
        f"Layer offset: {offset}\n"
        f"Checks: {len(checks)} passed\n"
        f"Direct vs composed mean |Δ|: {manifest['direct_vs_composed_mean_abs']:.6f}\n"
        "Not a confirmatory result.\n"
    )


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--stage",
        required=True,
        choices=["smoke", "smoke-real", "dev", "test", "analyze"],
    )
    p.add_argument("--seconds", type=int, default=None)
    p.add_argument("--device", choices=["auto", "cpu", "mps", "cuda"], default="auto")
    p.add_argument("--confirm-real-run", action="store_true")
    p.add_argument("--resume", type=Path, default=None, help="Resume sealed test run directory")
    p.add_argument(
        "--validate-only",
        action="store_true",
        help="For stage=test: verify pins/hashes/freeze without model inference",
    )
    args = p.parse_args(argv)

    if args.stage == "analyze":
        if args.resume is None:
            p.error("analyze requires --resume RUN_DIR")
        from platonic_swarm.causal.runner import read_checkpoint
        from platonic_swarm.transitivity.test import analyze_sealed_rows

        run = args.resume
        manifest = json.loads((run / "manifest.json").read_text())
        rows = (
            read_checkpoint(run / "pairs.jsonl")
            if (run / "pairs.jsonl").exists()
            else manifest.get("per_pair", [])
        )
        analysis = analyze_sealed_rows(rows, n_pairs_expected=manifest.get("n_test_pairs_eval"))
        manifest["analysis"] = analysis
        manifest["status"] = "complete"
        (run / "decision.json").write_text(
            json.dumps(analysis["decision"], indent=2, default=str) + "\n"
        )
        tmp = run / "manifest.tmp"
        tmp.write_text(json.dumps(manifest, indent=2, default=str))
        tmp.replace(run / "manifest.json")
        print(run / "decision.json")
        return

    max_seconds = MAX_SECONDS[args.stage]
    if args.seconds is None:
        args.seconds = max_seconds
    if not 1 <= args.seconds <= max_seconds:
        p.error(f"Stage {args.stage} limit is 1–{max_seconds}s")

    if args.stage in {"smoke-real", "dev", "test"} and not args.confirm_real_run:
        p.error(f"{args.stage} requires --confirm-real-run")

    if args.resume is not None and args.stage != "test":
        p.error("--resume is only supported for test (or analyze)")

    if args.stage == "dev":
        require_approved_freeze("dev")
        if not Path("experiments/003a/DEV_APPROVAL.md").is_file():
            p.error("Missing experiments/003a/DEV_APPROVAL.md")

    if args.stage == "test":
        if args.validate_only:
            # Config checks only: require development approval, not sealed_test_approved.
            require_approved_freeze("dev")
        else:
            require_approved_freeze("test")


    start = time.monotonic()
    if args.resume is not None:
        run = args.resume
        if not run.is_dir():
            p.error(f"Resume directory missing: {run}")
        manifest = json.loads((run / "manifest.json").read_text())
        manifest["status"] = "running"
        manifest["resumed"] = True
    else:
        run = Path("artifacts/transitivity") / f"{args.stage}_{time.time_ns()}"
        run.mkdir(parents=True, exist_ok=False)
        manifest = {
            "status": "running",
            "stage": args.stage,
            "seconds": args.seconds,
            "device_requested": args.device,
            "platform": platform.platform(),
            "python": platform.python_version(),
            "validate_only": bool(args.validate_only),
        }
    try:
        if args.stage == "smoke":
            run_smoke(run, args, manifest)
        elif args.stage == "smoke-real":
            run_smoke_real(run, args, manifest)
        elif args.stage == "dev":
            from platonic_swarm.transitivity.dev import run_dev

            run_dev(run, args, manifest)
        elif args.stage == "test":
            from platonic_swarm.transitivity.test import run_test

            run_test(run, args, manifest)
        else:
            raise AssertionError("unreachable")
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["error"] = repr(exc)
        raise
    finally:
        manifest["elapsed_seconds"] = time.monotonic() - start
        (run / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
    print(run / "report.md")


if __name__ == "__main__":
    main()
