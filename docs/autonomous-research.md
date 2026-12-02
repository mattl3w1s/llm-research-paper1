# Agent-independent research harness

Open the repository in Cursor or Antigravity, start an agent with terminal access, and paste research/prompts/track-a.md. Explicitly tell it to read AGENTS.md. Use a dedicated worktree and normal sandbox/approval settings; do not grant unrestricted shell or cloud credentials. The runner works independently of the agent.

After mise setup:
```sh
mise run test
mise run research:smoke
# User-approved model setup (once):
mise run models:pin
mise run models:pull
mise run models:verify
# User-approved local or already-provisioned GPU campaign:
mise run research:pilot
```
Use the same checkout on rented hardware with persistent storage. Copy artifacts/campaigns to durable storage before terminating a pod. Each campaign creates a fresh directory with manifest.json, report.md, logs and extracted vectors. No provisioning or teardown automation yet. No paid resources launched. The runner enforces subprocess timeouts, fixed trial counts and a campaign deadline checked between operations; in-process linear algebra is not forcibly interrupted, and it does not enforce GPU dollar spend or cumulative limits across invocations. Agent instructions are not a security boundary. Use provider-side time/cost limits and human approval for repeated campaigns. The initial dataset is development-only and cannot support a publishable claim. Actual GPU execution remains to be validated.

Next milestone: independently curated larger dataset and causal patching controls; do not expand until pilot reviewed. Confirmatory geometry proposal (post-001, not yet approved): [proposals/track-a-post-001.md](proposals/track-a-post-001.md).
