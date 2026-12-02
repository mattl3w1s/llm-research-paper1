# Track D — Cross-substrate representation and computational alignment

## Hypothesis
A biological and an artificial system solving equivalent tasks may learn partially compatible representations and dynamics. Geometric similarity, causal transfer into an artificial recipient, and useful LLM integration are distinct hypotheses. No claim of a universal brain-to-LLM rotation is made.

## Mathematical framework
Start with fly heading on the circle $S^1$. Model population tuning as $r_i(\theta) = a_i + b_i \cos(\theta-\phi_i)$. Compare with an artificial recurrent network trained to integrate angular velocity and landmark cues. Use circular decoding, RSA, CKA and held-out Procrustes maps. A shared two-dimensional sinusoidal code is a strong trivial baseline; matching it alone does not establish richer computational equivalence. Control for common stimulus and behavior.

For states $x_t$ and $z_t$ evolving under biological and artificial transition functions $F$ and $G$, respectively, test $T(F(x,u)) \approx G(T(x),u)$, with matched input $u$ and time scale. Exact invertible equivalence would be a conjugacy under suitable conditions; partial/noisy recordings generally permit only approximate predictive correspondence. Compare multi-step rollout errors against static mapping, circular decoder and shuffled-time controls.

## Milestones (independent of Tracks A–C)
- D000: audit open recordings for licenses, neuronal identity, heading labels, timestamps, perturbation trials and calcium sampling. DANDI 000727 is verified as walking/calcium data, not yet verified as a heading-specific dataset. Connectome is structural rather than activity data.
- D001: simulate a ring attractor and independently train small recurrent navigation networks. Align on held-out trajectories and initial headings; compare with analytic sin/cos encoding and random networks.
- D002: preprocess real recordings, account for calcium kinetics, motion, drift, session-specific cell identity and temporal autocorrelation. Split by contiguous trials and preferably animals; fit only on calibration data. If heading labels are unavailable, choose another matched measured variable or locate suitable data.
- D003: test cross-substrate alignment and dynamics on held-out trajectories, animals and stimulus regimes; circular error, predictive likelihood, multi-step stability and trial/animal bootstrap. Report uncertainty and null controls.
- D004: inject mapped biological states into the artificial recipient, test expected heading shifts and downstream actions. Compare direct decoded-heading injection, same-model swaps, random/shuffled states and norm-matched noise. This is causal intervention on the artificial model, not a new biological intervention.
- D005: train a compact navigation module from recordings or a circuit model; compare with task-only training and analytic integrator; test transfer to novel trajectories.
- D006: optional LLM integration via structured heading/pose interface versus learned latent adapter; require improvement on spatial tasks over equally informed text/numeric and compute-matched controls.

## Publication gates
D001–D003 can yield a standalone computational neuroscience/representation study if scientifically novel and adequately controlled. D004–D005 are a separate candidate causal-transfer paper. D006 is optional, not a prerequisite. Start with small CPU/GPU experiments and avoid new wet-lab work unless a collaboration later becomes appropriate.

See [annotated bibliography](../bibliography/cross-substrate.md).