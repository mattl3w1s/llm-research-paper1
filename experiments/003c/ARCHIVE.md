# 003c archive rules

Reuse 003b patterns:

1. Required run files: `manifest.json`, `eligibility.jsonl`, `facts.jsonl`, `decision.json`, `report.md`, `checkpoint_identity.json`.
2. Write `SHA256SUMS` only after required files are final.
3. `audit.json` and `cli_result.json` are **sidecars** (not checksummed inputs; never rewrite checksummed files after finalize).
4. Do not mutate completed 002/003a/003b archives.
5. Prep validation uses synthetic runs under `artifacts/darkmem/`; real campaigns require approvals.
