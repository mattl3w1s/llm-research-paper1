# 003b vs 002/003a convention comparison

## Eligibility
| Study | Rule |
|---|---|
| 002 | Donor and recipient unpatched models correctly identify their respective answers (two-candidate) |
| 003a | Clean A and C (and B where needed) two-candidate eligibility before patching |
| 003b | Same as 002 on Qwen (donor prompt) and Smol (recipient prompt); persisted before any patch |

## Within-model / within-recipient positive control
| Study | Construction |
|---|---|
| 002 | Smol activation at **donor subject** index/layer → patch into **recipient** prompt; gain vs clean |
| 003a | Within-C: C donor→C recipient at frozen layer (same pattern) |
| 003b | **Matches 002:** Smol extracts **donor-subject** state at target layer (−13), patches into recipient-subject prompt; never recipient self-state |

## Identity patch
003b adds an explicit identity-patch negative sanity (recipient own state → ≈0 gain). 002 reports identity in full mode similarly.

## Common-null sensitivity (003b-only descriptive)
Uses raw gains: `(G_k − S_full) − 0.9·(G_full − S_full)`. Primary estimands remain matched-null (full vs full-shuffles; rank-k vs rank-k shuffles).
