# Experiment and publication protocol

Every study starts with a versioned question, falsifiable hypothesis, primary metric, controls, split policy, compute budget and stopping rule. Pilot data is for design; freeze the final test split and analysis before opening it. Report effect sizes and clustered confidence intervals; multiple layer/model comparisons require appropriate correction or a separate confirmatory set. Use power estimates after pilots, not arbitrary claims of significance.

## Reproducibility contract
Record git SHA, models.lock.json, uv.lock, data manifest and hashes, licenses, seeds, device, dtype, exact commands, adapter/checkpoint hashes, wall time, peak memory, cost and failures. Keep raw activations/weights outside git. Store manifests, summaries and scripts in git; persist artifacts on durable storage with checksums. For code-review labels, use known defects plus independent adjudication; track uncertain labels and inter-rater agreement. No private workplace data.

## Small-step workflow
1. Write experiments/NNN/protocol.md and a minimal command.
2. Run a tiny local smoke test; then a capped rented GPU pilot.
3. Inspect logs and revise only on development data.
4. Freeze protocol, run confirmatory evaluation, generate figures and tables.
5. Close with a result memo (including null results and limitations), tagged reproducible code, and a paper outline or technical report.

## Infrastructure
Mac for editing and stats; rented 24 GB GPU initially, sequential model residency if needed. Larger GPU only after memory measurement. Keep a persistent model cache and object storage; checkpoint intermediate results and use a job timeout/budget. Automate teardown with provider tooling only after verifying persistence. No hardware has been provisioned. Start with a provisional $50–100/month cap, subject to explicit user approval before paid runs.

## Paper completion
A paper is complete when question, methods, results, controls, uncertainty, related work, limitations, and artifact availability are documented. Submit only after checking literature, licenses, venue policies, reproducibility and claims. Publication acceptance is not a milestone under our control. Maintain a separate notes log for exploratory work and do not silently change primary hypotheses.
