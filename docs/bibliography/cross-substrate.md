# Track D — Annotated bibliography: biological/artificial alignment

P1 = read first; P2 = methods and data. Source pages checked 2026-11-30; notes based on abstracts and available descriptions.

## P1
1. Seelig, J. D., Jayaraman, V. (2015). [Neural dynamics for landmark orientation and angular path integration](https://www.nature.com/articles/nature14446). Nature. Calcium imaging of tethered walking flies reveals a population heading representation updated by landmarks and movement. The clearest initial variable for cross-substrate alignment is circular heading; study cue manipulation and recording conditions.
2. Kim, S. S., Rouault, H., Druckmann, S., Jayaraman, V. (2017). [Ring attractor dynamics in the Drosophila central brain](https://pubmed.ncbi.nlm.nih.gov/28473639/). Science. Optogenetic perturbation overwrites the heading representation and the circuit maintains it with naturalistic dynamics. Strong biological precedent for our artificial-recipient causal patching experiment.
3. [Universality of representation in biological and artificial neural networks](https://pmc.ncbi.nlm.nih.gov/articles/PMC11703180/) (2024 bioRxiv preprint version). Studies universal ANN representations and brain alignment. Relevant evidence for cross-substrate similarity, not functional interchangeability. Do not assume visual results generalize to fly navigation.
4. Sussillo, D., Barak, O. (2013). [Opening the black box: low-dimensional dynamics in high-dimensional recurrent neural networks](https://pubmed.ncbi.nlm.nih.gov/23272922/). Neural Computation. Dynamical systems analysis of trained recurrent networks through fixed/slow points. Useful for comparing transition structure rather than snapshots alone.

## P2
5. Kriegeskorte, N. et al. (2008). [Representational similarity analysis — connecting the branches of systems neuroscience](https://pubmed.ncbi.nlm.nih.gov/19104670/). Frontiers in Systems Neuroscience. Compare representational dissimilarity matrices across measurements and models without requiring neuron-to-neuron correspondence. Geometry baseline, not causal evidence.
6. [The neuroanatomical ultrastructure and function of a biological ring attractor](https://pmc.ncbi.nlm.nih.gov/articles/PMC8356802/) (2020). Connects fly heading circuit anatomy and function; useful for constructing biologically grounded controls.
7. [Neuronal wiring diagram of an adult brain](https://www.nature.com/articles/s41586-024-07558-y) (2024, Nature). Whole adult fly connectome. Structural constraints for circuit models; does not supply time series or identify all dynamical parameters.
8. [A Drosophila computational brain model reveals sensorimotor processing](https://www.nature.com/articles/s41586-024-07763-9) (2024, Nature). Uses fly connectivity for computational modeling of sensorimotor pathways. Candidate biologically grounded simulation comparator.
9. [The fly connectome reveals a path to the effectome](https://www.nature.com/articles/s41586-024-07982-0) (2024, Nature). Explains limits of inferring causal dynamics from connectivity/passive measurements and proposes perturbation-informed estimation. Critical distinction for claims.
10. [Stabilizing brain-computer interfaces through alignment of latent dynamics](https://www.nature.com/articles/s41467-025-59652-y) (2025, Nature Communications). Nonlinear dynamical manifold alignment for stable decoding. A useful methodology comparator beyond simple rotations.
11. [The Umwelt Representation Hypothesis: rethinking Universality](https://www.sciencedirect.com/science/article/pii/S1364661326001622) (2026). Counterpoint emphasizing limits of universality across systems with different environments and objectives. Motivates matched tasks and sensory controls.

## Dataset (not a paper)
[DANDI 000727](https://dandiarchive.org/dandiset/000727), version 0.240106.0043, DOI 10.48324/dandi.000727/0.240106.0043. Volumetric two-photon whole-brain fly imaging with walking behavior. Confirm actual heading, stimulus and trial fields before adopting for heading studies; not a verified substitute for the Seelig/Kim recordings. Connectome data are a separate modality.

## Gap to test
Can an empirically fitted mapping preserve navigation dynamics and enable causal interventions in an artificial recipient beyond an explicitly decoded heading baseline? LLM integration is a subsequent hypothesis.