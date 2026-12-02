# Verify published 003c archives

From repo root:

```bash
# Checksums for smoke
( cd publication/paper1/archives/003c/smoke_1796143470467781000 && \
  while read -r digest _ name; do
    [ -z "$digest" ] && continue
    actual=$(shasum -a 256 "$name" | awk '{print $1}')
    test "$actual" = "$digest" || { echo FAIL "$name"; exit 1; }
  done < SHA256SUMS && echo smoke_SHA256SUMS_OK )

# Checksums for development
( cd publication/paper1/archives/003c/dev_1796143550046303000 && \
  while read -r digest _ name; do
    [ -z "$digest" ] && continue
    actual=$(shasum -a 256 "$name" | awk '{print $1}')
    test "$actual" = "$digest" || { echo FAIL "$name"; exit 1; }
  done < SHA256SUMS && echo dev_SHA256SUMS_OK )
```

Independent audit (offline, no model load):

```bash
uv run python - <<'PY'
from pathlib import Path
from platonic_swarm.darkmem.archive import audit_run, verify_archive_checksums
for name in [
    'publication/paper1/archives/003c/smoke_1796143470467781000',
    'publication/paper1/archives/003c/dev_1796143550046303000',
]:
    p = Path(name)
    v = verify_archive_checksums(p)
    a = audit_run(p, claim_mode='exploratory')
    print(name, 'checksums', v['ok'], 'audit', a['ok'], 'n_facts', a.get('n_facts'))
PY
```

Sidecars (`diagnostic_patches.jsonl`, `recipient_known_controls.jsonl`, consoles, budget JSON) are intentionally outside `SHA256SUMS` allowlists; treat them as supplemental provenance.
