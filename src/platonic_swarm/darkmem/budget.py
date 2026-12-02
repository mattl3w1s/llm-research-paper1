"""Combined smoke+development wall-clock budget for 003c (monotonic, durable)."""
from __future__ import annotations

import json
import time
from pathlib import Path

COMBINED_CAP_SECONDS = 7200.0
BUDGET_PATH = Path("artifacts/darkmem/COMBINED_BUDGET.json")


def load_budget(path: Path = BUDGET_PATH) -> dict:
    if not path.is_file():
        return {
            "limit_seconds": COMBINED_CAP_SECONDS,
            "consumed_seconds": 0.0,
            "stages": [],
            "status": "open",
            "created_unix": time.time(),
        }
    return json.loads(path.read_text())


def save_budget(data: dict, path: Path = BUDGET_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def remaining_seconds(path: Path = BUDGET_PATH) -> float:
    data = load_budget(path)
    return max(0.0, float(data["limit_seconds"]) - float(data["consumed_seconds"]))


def assert_budget_open(path: Path = BUDGET_PATH) -> dict:
    data = load_budget(path)
    if data.get("status") == "exhausted":
        raise SystemExit("Combined 003c smoke+dev budget exhausted; refusing new stage")
    if float(data["consumed_seconds"]) >= float(data["limit_seconds"]):
        data["status"] = "exhausted"
        save_budget(data, path)
        raise SystemExit("Combined 003c smoke+dev budget exhausted; refusing new stage")
    return data


def begin_stage(stage: str, *, path: Path = BUDGET_PATH) -> dict:
    """Return budget snapshot for a new stage; never resets consumed_seconds."""
    data = assert_budget_open(path)
    if float(data["limit_seconds"]) != COMBINED_CAP_SECONDS:
        raise SystemExit(
            f"Frozen combined budget must be {COMBINED_CAP_SECONDS}s; "
            f"found {data['limit_seconds']}"
        )
    data["active_stage"] = stage
    data["active_started_unix"] = time.time()
    save_budget(data, path)
    return data


def commit_stage_elapsed(
    stage: str,
    elapsed: float,
    *,
    path: Path = BUDGET_PATH,
    ok: bool,
    run_dir: str | None = None,
) -> dict:
    """Add elapsed onto consumed_seconds (monotonic); never decrease."""
    data = load_budget(path)
    prior = float(data.get("consumed_seconds") or 0.0)
    add = max(0.0, float(elapsed))
    data["consumed_seconds"] = prior + add
    data.setdefault("stages", []).append(
        {
            "stage": stage,
            "elapsed_seconds": add,
            "ok": bool(ok),
            "run_dir": run_dir,
            "finished_unix": time.time(),
            "consumed_after": data["consumed_seconds"],
        }
    )
    data.pop("active_stage", None)
    data.pop("active_started_unix", None)
    if data["consumed_seconds"] >= float(data["limit_seconds"]):
        data["status"] = "exhausted"
    else:
        data["status"] = "open"
    save_budget(data, path)
    return data
