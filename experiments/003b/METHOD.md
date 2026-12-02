# 003b method notes (interface compression)

## Citation / reference
Repository study 002 implements Plato's Key–style subject-token causal transfer (Qwen→Smol, Frobenius-scaled semi-orthogonal map). External blog figures are not treated as authoritative denominators; deviations are those already documented in `experiments/002/METHOD.md`.

## What is compressed
The **calibration-only interface**, not model weights. Report separately:
- **Per-message latent payload:** `k` coordinates × dtype bytes + transmitted metadata  
- **Static factors:** `U_k`, `Vt_k`, means, scale  
- **Dense baseline storage:** full `d_in × d_out` matrix  

Factorized encode (`z = U_k^T (x − μ_x)`) / decode (`y = scale · V_k z + μ_y`) must match dense `R_k` within float64 tolerance.

## Primary truncation
- `R_full = U @ Vt` — exact 002 baseline (denominator; may include orthogonal completion)  
- `r` — numerical cross-covariance rank  
- `R_r = U[:, :r] @ Vt[:r, :]` — supported map (own condition)  
- `R_k` — nominal grid truncations; same means and Frobenius scale  

Cross-covariance spectral energy ≠ source-activation PCA explained variance ≠ causal retention.

## Secondary
Source-activation PCA then reduced Frobenius map, lifted to ambient — exploratory unless redesignated before test.

## Frozen 002 settings reused
- Models: pinned `qwen`, `smol`  
- Offsets: −5 → −13  
- Scale: Frobenius  
- Prompt: `The capital of {subject} is`  
- Scoring: teacher-forced continuation logprobs; two-candidate margins for eligibility/rates  
