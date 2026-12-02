"""Combined smoke+dev budget ledger tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from platonic_swarm.darkmem.budget import (
    COMBINED_CAP_SECONDS,
    begin_stage,
    commit_stage_elapsed,
    load_budget,
    remaining_seconds,
)


def test_budget_monotonic(tmp_path: Path):
    path = tmp_path / "COMBINED_BUDGET.json"
    begin_stage("smoke", path=path)
    commit_stage_elapsed("smoke", 100.0, path=path, ok=True, run_dir="a")
    b = load_budget(path)
    assert b["consumed_seconds"] == 100.0
    assert remaining_seconds(path) == COMBINED_CAP_SECONDS - 100.0
    begin_stage("dev", path=path)
    commit_stage_elapsed("dev", 50.0, path=path, ok=True, run_dir="b")
    b2 = load_budget(path)
    assert b2["consumed_seconds"] == 150.0
    assert len(b2["stages"]) == 2


def test_budget_refuses_exhausted(tmp_path: Path):
    path = tmp_path / "COMBINED_BUDGET.json"
    begin_stage("smoke", path=path)
    commit_stage_elapsed("smoke", COMBINED_CAP_SECONDS, path=path, ok=False)
    with pytest.raises(SystemExit, match="exhausted"):
        begin_stage("dev", path=path)
