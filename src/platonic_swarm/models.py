"""Manage immutable Hugging Face snapshots for research."""
import argparse
import json
import re
import tomllib
from pathlib import Path

from huggingface_hub import HfApi, scan_cache_dir, snapshot_download

PATTERNS = ["*.json", "*.safetensors", "*.txt", "*.model", "*.tiktoken", "*.jinja"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["pin", "pull", "list", "verify"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--device", choices=["auto", "cpu", "mps", "cuda"], default="auto")
    parser.add_argument("--registry", type=Path, default=Path("models.toml"))
    parser.add_argument("--lock", type=Path, default=Path("models.lock.json"))
    args = parser.parse_args()
    models = tomllib.loads(args.registry.read_text())["models"]
    locked = json.loads(args.lock.read_text()) if args.lock.exists() else {}
    names = args.names or list(models)
    if any(name not in models for name in names):
        parser.error("Unknown model alias")
    if args.action == "pin":
        for name in names:
            repo = models[name]["repo"]
            sha = HfApi().model_info(repo).sha
            if not sha or not re.fullmatch(r"[0-9a-f]{40}", sha):
                raise ValueError(f"Invalid revision for {repo}")
            locked[name] = {"repo": repo, "revision": sha}
        args.lock.write_text(json.dumps(locked, indent=2, sort_keys=True) + "\n")
        print(f"Wrote {args.lock}; commit it to reproduce downloads.")
        return

    cached = {}
    if args.action == "list":
        for repo in scan_cache_dir().repos:
            for rev in repo.revisions:
                cached[(repo.repo_id, rev.commit_hash)] = rev.size_on_disk
    for name in names:
        repo = models[name]["repo"]
        entry = locked.get(name, {})
        sha = entry.get("revision", "")
        valid = entry.get("repo") == repo and re.fullmatch(r"[0-9a-f]{40}", sha)
        if args.action == "list":
            size = cached.get((repo, sha))
            status = f"{size / 1e9:.2f} GB cached" if size is not None else "not cached"
            print(f"{name}: {repo} @ {sha if valid else 'UNPINNED'} | {status}")
            continue
        if not valid:
            parser.error(f"Missing or stale pin for {name}; run models:pin first")
        path = snapshot_download(
            repo_id=repo, revision=sha, allow_patterns=PATTERNS,
            local_files_only=args.action == "verify",
        )
        print(f"{name}: {path}", flush=True)
        if args.action == "verify":
            verify(path, args.device)


def verify(path, device):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if device == "auto":
        device = (
            "cuda" if torch.cuda.is_available()
            else "mps" if torch.backends.mps.is_available() else "cpu"
        )
    dtype = torch.float32 if device == "cpu" else torch.float16
    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        path, local_files_only=True, torch_dtype=dtype, use_safetensors=True,
    ).to(device).eval()
    with torch.inference_mode():
        inputs = tokenizer("The capital of France is", return_tensors="pt").to(device)
        out = model(**inputs, output_hidden_states=True, use_cache=False)
        vector = out.hidden_states[-1][0, -1]
        if vector.ndim != 1 or not torch.isfinite(vector).all().item():
            raise RuntimeError("Invalid hidden state")
        print(f"Verified on {device}: {len(out.hidden_states)} states, width={vector.numel()}")


if __name__ == "__main__":
    main()
