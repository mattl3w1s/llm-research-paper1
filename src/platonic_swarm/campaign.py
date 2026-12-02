"""Bounded geometry campaign; no cloud provisioning."""
import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from platonic_swarm.geometry import fit_alignment

PILOT_LAYERS = (-1, -5, -9)
CONFIRM_LAYERS = (-9,)
CONFIRM_PAIRS = ((-9, -9),)
MAX_SECONDS = {"pilot": 1800, "confirm": 3600}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(x, y, train, held, seed=42):
    rng = np.random.default_rng(seed)
    baseline = y[train].mean(0)
    denom = np.mean((y[held] - baseline) ** 2)
    if denom <= 0:
        raise ValueError("Degenerate held-out targets")
    pred = fit_alignment(x[train], y[train]).transform(x[held])
    errors = np.mean((pred - y[held]) ** 2, axis=1)
    null_errors = []
    for _ in range(3):
        shuffled = fit_alignment(x[train], y[rng.permutation(train)])
        null_errors.append(np.mean((shuffled.transform(x[held]) - y[held]) ** 2, axis=1))
    null = np.mean(null_errors, axis=0)
    base_errors = np.mean((y[held] - baseline) ** 2, axis=1)
    delta = null - errors
    samples = rng.integers(0, len(held), size=(1000, len(held)))
    bootstrap = delta[samples].mean(1)
    cosine = np.sum(pred * y[held], axis=1) / np.maximum(
        np.linalg.norm(pred, axis=1) * np.linalg.norm(y[held], axis=1), 1e-12
    )
    return {
        "nmse": float(errors.mean() / denom),
        "mean_baseline_nmse": float(base_errors.mean() / denom),
        "shuffled_nmse": float(null.mean() / denom),
        "cosine": float(cosine.mean()),
        "mse_gain_over_shuffle": float(delta.mean()),
        "conditional_bootstrap_95": np.quantile(bootstrap, [.025, .975]).tolist(),
    }


def load_prompt_rows(dataset: Path):
    if dataset.suffix == ".jsonl":
        rows = [json.loads(line) for line in dataset.read_text().splitlines() if line.strip()]
        for row in rows:
            if "id" not in row or "prompt" not in row:
                raise ValueError("JSONL rows require id and prompt")
        ids = [row["id"] for row in rows]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate entity ids")
        return rows
    entities = dataset.read_text().splitlines()
    if len(set(entities)) != len(entities):
        raise ValueError("Duplicate entities")
    return [{"id": e, "prompt": f"The capital of {e} is"} for e in entities]


def split_indices(n, study, rng):
    order = rng.permutation(n)
    if study == "pilot":
        train, held = np.split(order, [int(.75 * n)])
        return train, held, None
    n_cal = int(.70 * n)
    n_dev = int(.15 * n)
    train = order[:n_cal]
    dev = order[n_cal:n_cal + n_dev]
    test = order[n_cal + n_dev:]
    if min(len(train), len(dev), len(test)) < 1:
        raise ValueError("Degenerate confirmatory split")
    return train, dev, test


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--synthetic", action="store_true")
    p.add_argument("--study", choices=["pilot", "confirm"], default="pilot")
    p.add_argument("--seconds", type=int, default=None)
    p.add_argument("--device", choices=["auto", "cpu", "mps", "cuda"], default="auto")
    args = p.parse_args()
    max_seconds = MAX_SECONDS[args.study]
    if args.seconds is None:
        args.seconds = max_seconds
    if not 1 <= args.seconds <= max_seconds:
        p.error(f"Campaign limit for {args.study} is 1–{max_seconds} seconds")
    start = time.monotonic()
    run = Path("artifacts/campaigns") / f"{time.time_ns()}"
    run.mkdir(parents=True, exist_ok=False)
    layers = CONFIRM_LAYERS if args.study == "confirm" else PILOT_LAYERS
    manifest = {
        "status": "running",
        "study": args.study,
        "mode": "A" if args.study == "confirm" else "pilot_sweep",
        "synthetic": args.synthetic,
        "seconds": args.seconds,
        "device_requested": args.device,
        "platform": platform.platform(),
        "python": sys.version,
        "numpy": np.__version__,
        "seed": 42,
        "layers": list(layers),
        "trials": [],
    }
    def save():
        manifest["elapsed_seconds"] = time.monotonic() - start
        tmp = run / "manifest.tmp"
        tmp.write_text(json.dumps(manifest, indent=2, allow_nan=False))
        tmp.replace(run / "manifest.json")
    def remaining():
        left = args.seconds - (time.monotonic() - start)
        if left <= 0:
            raise TimeoutError("Campaign deadline exceeded")
        return left
    def command(cmd, name):
        trial = {"name": name, "command": cmd, "status": "running"}
        manifest["trials"].append(trial)
        save()
        t = time.monotonic()
        try:
            with (run / f"{name}.log").open("w") as log:
                subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT,
                               timeout=remaining(), check=True,
                               env={**os.environ, "HF_HUB_OFFLINE": "1",
                                    "TRANSFORMERS_OFFLINE": "1"})
            trial["status"] = "ok"
        except BaseException:
            trial["status"] = "failed"
            raise
        finally:
            trial["seconds"] = time.monotonic() - t
            save()
    results = []
    development_diagnostics = []
    try:
        manifest["git"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, timeout=remaining()
        ).strip()
        manifest["dirty"] = subprocess.check_output(
            ["git", "status", "--porcelain"], text=True, timeout=remaining()
        ).strip()
        rng = np.random.default_rng(42)
        if args.synthetic:
            x = rng.normal(size=(96, 12))
            q, _ = np.linalg.qr(rng.normal(size=(12, 12)))
            y = 2 * x @ q + 3
            a = {layer: x for layer in layers}
            b = {layer: y for layer in layers}
            n = len(x)
            entity_ids = [f"synth_{i}" for i in range(n)]
        else:
            lock = Path("models.lock.json")
            pins = json.loads(lock.read_text())
            manifest["pins"] = pins
            manifest["lock_sha256"] = digest(lock)
            if Path("uv.lock").exists():
                manifest["uv_lock_sha256"] = digest(Path("uv.lock"))
            dataset = Path(
                "experiments/001b/entities.jsonl" if args.study == "confirm"
                else "experiments/001/countries.txt"
            )
            rows = load_prompt_rows(dataset)
            entity_ids = [row["id"] for row in rows]
            manifest["dataset"] = str(dataset)
            manifest["dataset_sha256"] = digest(dataset)
            manifest["n_entities"] = len(rows)
            prompts = run / "prompts.jsonl"
            prompts.write_text("".join(
                json.dumps({"id": row["id"], "prompt": row["prompt"]}, ensure_ascii=False) + "\n"
                for row in rows
            ))
            n = len(rows)
            stores = []
            for alias in ("qwen", "smol"):
                pin = pins[alias]
                if not re.fullmatch("[0-9a-f]{40}", pin["revision"]):
                    raise ValueError("Model must be pinned")
                store = {}
                for layer in layers:
                    name = f"{alias}_{abs(layer)}"
                    out = run / f"{name}.npz"
                    command([sys.executable, "-m", "platonic_swarm.extract",
                             "--model", pin["repo"], "--revision", pin["revision"],
                             "--input", str(prompts), "--output", str(out),
                             "--layer", str(layer), "--device", args.device], name)
                    with np.load(out, allow_pickle=False) as data:
                        if data["ids"].tolist() != entity_ids:
                            raise ValueError("Mismatched prompt IDs")
                        store[layer] = data["vectors"].astype(float)
                    if not np.isfinite(store[layer]).all():
                        raise ValueError("Nonfinite activations")
                stores.append(store)
            a, b = stores
        train, held_or_dev, test = split_indices(n, args.study, rng)
        manifest["calibration_indices"] = train.tolist()
        if args.study == "pilot":
            manifest["development_indices"] = held_or_dev.tolist()
            pairs = [(la, lb) for la in a for lb in b]
            for la, lb in pairs:
                remaining()
                result = {"source_layer": la, "target_layer": lb,
                          "split": "development",
                          **score(a[la], b[lb], train, held_or_dev)}
                results.append(result)
                manifest["results"] = results
                save()
        else:
            manifest["development_indices"] = held_or_dev.tolist()
            manifest["confirmatory_test_indices"] = test.tolist()
            manifest["prompt_template"] = "The capital of {name} is"
            manifest["primary_pair"] = [-9, -9]
            # Development diagnostics only (not the confirmatory decision).
            for la, lb in CONFIRM_PAIRS:
                remaining()
                diag = {"source_layer": la, "target_layer": lb,
                        "split": "development_diagnostic",
                        **score(a[la], b[lb], train, held_or_dev)}
                development_diagnostics.append(diag)
                manifest["development_diagnostics"] = development_diagnostics
                save()
            # Open confirmatory test once.
            for la, lb in CONFIRM_PAIRS:
                remaining()
                result = {"source_layer": la, "target_layer": lb,
                          "split": "confirmatory_test",
                          **score(a[la], b[lb], train, test)}
                results.append(result)
                manifest["results"] = results
                save()
            primary = results[0]
            h1 = primary["nmse"] < 1 and primary["nmse"] < primary["shuffled_nmse"]
            if primary["nmse"] >= 1 or primary["nmse"] >= primary["shuffled_nmse"]:
                decision = "falsify_H1"
            elif h1:
                decision = "support_H1_geometry_only"
            else:
                decision = "inconclusive"
            manifest["decision"] = decision
            manifest["h1_supported"] = bool(h1)
        remaining()
        manifest["status"] = "complete"
    except BaseException as exc:
        manifest["status"] = "failed"
        manifest["error"] = repr(exc)
        raise
    finally:
        save()
        if args.study == "confirm":
            lines = ["# Confirmatory geometry campaign (001b mode A)", "",
                     f"Status: {manifest['status']}",
                     f"Elapsed seconds: {manifest['elapsed_seconds']:.1f}",
                     f"Decision: {manifest.get('decision', 'n/a')}",
                     "", "Primary contrast: −9 → −9 on sealed confirmatory test.",
                     "Geometric similarity ≠ causal transfer.",
                     "", "| Split | Source | Target | NMSE | Shuffled NMSE | Cosine |",
                     "|---|---|---|---|---|---|"]
            for r in development_diagnostics + results:
                lines.append(
                    f"| {r['split']} | {r['source_layer']} | {r['target_layer']} | "
                    f"{r['nmse']:.5g} | {r['shuffled_nmse']:.5g} | {r['cosine']:.5g} |"
                )
        else:
            lines = ["# Geometry campaign", "", f"Status: {manifest['status']}",
                     f"Elapsed seconds: {manifest['elapsed_seconds']:.1f}",
                     "", "Exploratory only; no causal or confirmatory claims.",
                     "", "| Source | Target | NMSE | Shuffled NMSE | Cosine |",
                     "|---|---|---|---|---|"]
            for r in results:
                lines.append(f"| {r['source_layer']} | {r['target_layer']} | {r['nmse']:.5g} | "
                             f"{r['shuffled_nmse']:.5g} | {r['cosine']:.5g} |")
        if "error" in manifest:
            lines += ["", f"Failure: {manifest['error']}"]
        (run / "report.md").write_text("\n".join(lines) + "\n")
        print(run / "report.md")


if __name__ == "__main__":
    main()
