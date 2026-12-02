import numpy as np

from platonic_swarm.geometry import fit_alignment


def main():
    rng = np.random.default_rng(42)
    x = rng.normal(size=(128, 16))
    q, _ = np.linalg.qr(rng.normal(size=(16, 16)))
    y = 2 * x @ q + 3
    fit = fit_alignment(x[:96], y[:96])
    print('Held-out synthetic RMSE:', np.sqrt(np.mean((fit.transform(x[96:]) - y[96:])**2)))


if __name__ == '__main__':
    main()
