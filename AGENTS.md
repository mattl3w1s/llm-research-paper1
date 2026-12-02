# Research agent contract

Read docs/research.md, docs/experiment-protocol.md, and the active experiment protocol before work. Default scope is Track A / 001 exploratory geometry. Use mise and the existing Python environment. Never silently change model pins, data splits, primary metrics or controls. Do not access employer data, secrets, or external model APIs for research data. No paid provisioning, remote execution, or uploads without explicit approval. Do not publish, merge, or push changes without user authorization.

Run tests and the synthetic harness before real models. Use the bounded runner, not ad hoc unbounded loops. Treat every failed trial as a result; preserve manifests and logs. Do not inspect confirmatory data during exploration. Stop at the approved campaign limit, missing prerequisite, or need for a new hypothesis. Do not increase the limit, delete prior runs, or declare significance from a pilot. Report all runs, including nulls, and distinguish geometric similarity from causal transfer. See research/prompts/track-a.md.

## Reproducibility archives

After each completed confirmatory run, use `mise run research:archive <experiment-id> <run-directory>`. It copies allowlisted result files byte-for-byte into `experiments/<id>/runs/<run-name>/` and writes SHA256SUMS. Review the archive for sensitive data and missing raw results before staging only that directory. Do not force-add the global artifacts directory or model caches. Preserve incomplete or failed runs locally and report them; the archive task deliberately accepts only completed manifests. Archive and commit/push are separate actions; existing approval requirements still apply. The archive command does not execute inference or change the protocol.

## Persistent role dispatch

For workers explicitly assigned C, E, W or R, read research/agents/README.md and the corresponding role file, then use research/agents/queue.json as the authoritative dispatch queue instead of the historical todo.md or default Track A scope. All scientific and approval safeguards above remain in effect. Repository coordination and assigned offline deliverables may be committed to main under the user's standing authorization for these tracks; other actions still require approval. No new inference or spending is authorized by polling.

C is the research coordinator; see research/agents/C.md. Workers submit deliverables for C acceptance, and C alone releases dependencies. Human approval boundaries and independent review remain unchanged.

## Research-agent provenance
For all persistent roles, task-level AI provenance is a mandatory acceptance criterion under research/agents/README.md. Report the actual agents/models, harness, routing mode, reasoning effort, contribution and evidence/uncertainty on each submission; the coordinator records its own provenance and enforces the criterion. Explicitly document unavailable metadata rather than guessing. Keep sensitive logs private. This applies prospectively to every new submission or resubmission, including open tasks.
