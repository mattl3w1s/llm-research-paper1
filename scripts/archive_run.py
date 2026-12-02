"""Archive an explicitly selected completed run without altering its raw bytes."""
import argparse
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

FILES = (
    "manifest.json",
    "pairs.jsonl",
    "eligibility.jsonl",
    "checkpoint_identity.json",
    "decision.json",
    "report.md",
    "manifest_slim.json",
    "summary.json",
    "results.json",
    "results.jsonl",
    "metrics.json",
    "power_memo.md",
    # 003b extras (copied when present)
    "rank_curve.json",
    "interface_storage.json",
    "readiness_smoke.json",
)
MAX_BYTES = 50 * 1024 * 1024


def archive(root, experiment, run):
    root = Path(root).resolve()
    if not re.fullmatch(r"[0-9]{3}[a-z]?", experiment):
        raise ValueError("Expected an experiment ID such as 002 or 003a")
    source = Path(run).resolve()
    if not source.is_relative_to(root / "artifacts") or not source.is_dir():
        raise ValueError("Run must be an existing directory under artifacts/")
    experiment_dir = root / "experiments" / experiment
    if not experiment_dir.is_dir():
        raise ValueError("Experiment directory does not exist")
    manifest = source / "manifest.json"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Missing regular manifest.json")
    if manifest.stat().st_size > MAX_BYTES:
        raise ValueError("Manifest exceeds archive size limit")
    if json.loads(manifest.read_text()).get("status") != "complete":
        raise ValueError("Only completed runs may be archived")
    parent = experiment_dir / "runs"
    destination = parent / source.name
    selected = []
    for name in FILES:
        path = source / name
        if path.is_symlink():
            raise ValueError(f"Refusing symlink: {name}")
        if path.is_file():
            if path.stat().st_size > MAX_BYTES:
                raise ValueError(f"File exceeds archive size limit: {name}")
            selected.append(path)
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".archive-", dir=parent) as temp:
        staged = Path(temp) / "run"
        staged.mkdir()
        lines = []
        for path in selected:
            target = staged / path.name
            shutil.copyfile(path, target)
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Source changed during archive: {path.name}")
            lines.append(f"{digest}  {path.name}\n")
        (staged / "SHA256SUMS").write_text("".join(sorted(lines)))
        if destination.exists():
            expected = {p.name: p.read_bytes() for p in staged.iterdir()}
            actual = {p.name: p.read_bytes() for p in destination.iterdir()
                      if p.is_file() and not p.is_symlink()}
            if expected != actual or len(actual) != len(list(destination.iterdir())):
                raise ValueError("Archive already exists with different contents")
        else:
            staged.rename(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment")
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    try:
        print(archive(Path.cwd(), args.experiment, args.run))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Archive failed: {exc}\n")


if __name__ == "__main__":
    main()
