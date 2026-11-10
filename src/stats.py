"""Statistics the protocol relies on: block bootstraps and the false discovery rate."""

import numpy as np


def stationary_indices(n: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """Politis-Romano stationary bootstrap: n indices into a series of length n, in blocks of
    geometric length (mean `mean_block`) that start at uniform positions and wrap around."""
    starts = rng.random(n) < 1.0 / mean_block
    starts[0] = True
    block_id = np.cumsum(starts) - 1
    origin = rng.integers(0, n, size=block_id[-1] + 1)
    first = np.flatnonzero(starts)
    offset = np.arange(n) - first[block_id]
    return (origin[block_id] + offset) % n


def circular_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Circular block bootstrap: n indices in blocks of exactly `block` consecutive positions."""
    starts = rng.integers(0, n, size=-(-n // block))
    return ((starts[:, None] + np.arange(block)) % n).ravel()[:n]


def synthetic_path(
    returns: np.ndarray, block: float, rng: np.random.Generator, kind: str = "stationary"
) -> np.ndarray:
    """A log-price path starting at 0 whose steps are a block bootstrap of `returns`: stationary
    (geometric blocks of mean `block`) or circular (fixed blocks of `block`)."""
    r = np.asarray(returns, float)
    if kind == "stationary":
        idx = stationary_indices(len(r), block, rng)
    elif kind == "circular":
        idx = circular_indices(len(r), int(block), rng)
    else:
        raise ValueError(kind)
    return np.r_[0.0, np.cumsum(r[idx])]


def circular_block_means(
    series: np.ndarray, block: int, reps: int, seed: int = 0, chunk: int = 500
) -> np.ndarray:
    """Bootstrap means of each column of `series` (n × m), resampling circular blocks of `block`
    consecutive rows jointly across columns. Returns reps × m."""
    x = np.asarray(series, float)
    x = x[:, None] if x.ndim == 1 else x
    n = len(x)
    nb = -(-n // block)
    rng = np.random.default_rng(seed)
    out = np.empty((reps, x.shape[1]))
    for lo in range(0, reps, chunk):
        r = min(chunk, reps - lo)
        starts = rng.integers(0, n, size=(r, nb))
        idx = ((starts[:, :, None] + np.arange(block)) % n).reshape(r, -1)[:, :n]
        out[lo : lo + r] = x[idx].mean(axis=1)
    return out


def mean_test(values: np.ndarray, block: int, reps: int = 10_000, seed: int = 0) -> dict:
    """Mean, bootstrap standard error, 95 % percentile interval and a one-sided centred p-value
    for H0: mean ≤ 0, from a circular block bootstrap."""
    v = np.asarray(values, float)
    est = float(v.mean())
    boot = circular_block_means(v, block, reps, seed)[:, 0]
    low, high = np.quantile(boot, [0.025, 0.975])
    return {
        "effect": est,
        "se": float(boot.std(ddof=1)),
        "ci_low": float(low),
        "ci_high": float(high),
        "p": float(((boot - est >= est).sum() + 1) / (reps + 1)),
        "n": len(v),
        "block": block,
    }


def fdr(p: list[float], q: float = 0.05) -> list[bool]:
    """Benjamini-Hochberg: which hypotheses are discoveries at false discovery rate q."""
    order = sorted(range(len(p)), key=p.__getitem__)
    k = max((i + 1 for i, j in enumerate(order) if p[j] <= q * (i + 1) / len(p)), default=0)
    passed = set(order[:k])
    return [i in passed for i in range(len(p))]
