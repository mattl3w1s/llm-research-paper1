import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


def rasch_residuals(correct):
    """Binary model-by-item observations; regularized Rasch baseline."""
    y = np.asarray(correct, dtype=float)
    if y.ndim != 2 or not np.isin(y, [0, 1]).all():
        raise ValueError("Expected a binary model-by-item matrix")
    m, n = y.shape

    def objective(w):
        z = w[:m, None] - w[m:][None, :]
        return np.sum(np.logaddexp(0, z) - y * z) + 0.1 * np.sum(w**2)

    def gradient(w):
        e = expit(w[:m, None] - w[m:][None, :]) - y
        return np.r_[e.sum(1), -e.sum(0)] + 0.2 * w

    result = minimize(objective, np.zeros(m + n), jac=gradient, method='L-BFGS-B')
    if not result.success:
        raise RuntimeError(result.message)
    return y - expit(result.x[:m, None] - result.x[m:][None, :])


def coverage(correct):
    y = np.asarray(correct, dtype=bool)
    return {"individual": y.mean(1).tolist(), "oracle": float(y.any(0).mean()),
            "joint_failure": float((~y.any(0)).mean())}
