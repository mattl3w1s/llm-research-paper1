# Model notice — weights not redistributed

This project does **not** redistribute model weights in the private release candidate or in the private `main` repository tree.

Pinned Hub revisions (`models.lock.json`, consulted for release prep):

| Alias | Repository | Revision | Upstream license |
|---|---|---|---|
| qwen | `Qwen/Qwen2.5-1.5B` | `8faed761d45a263340a0528343f099c05c9a4323` | Apache-2.0 (Hub `LICENSE`) |
| smol | `HuggingFaceTB/SmolLM2-1.7B` | `effd688a12921b4cc83e3312b6feb579f70f9c71` | apache-2.0 (model card) |
| olmo | `allenai/OLMo-2-0425-1B` | `a1847dff35000b4271fa70afc5db10fd29fedbdf` | apache-2.0 (model card) |

Users must download weights under those upstream terms. Experimental subject models are distinct from Cursor research-agent tooling described in `publication/paper1/AI_PROVENANCE.md`.
