"""Shift-only distance between windows of weekly log closes, and the searches built on it.

The distance between two windows x and y of W log closes is the RMSE of x − y after removing its
mean: the vertical offset is free, as when an overlay is dragged up or down a logarithmic chart,
but nothing is stretched, in time or in price. It is in log units: 0.05 is a typical gap of about
5 %. Pearson correlation and z-normalised distances (STUMPY's default) also rescale the price
axis, so they are reported only as descriptions.

Windows are indexed by the position of their last week.
"""

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def distance(x: np.ndarray, y: np.ndarray) -> float:
    d = np.asarray(x, float) - np.asarray(y, float)
    return float(np.sqrt(np.mean((d - d.mean()) ** 2)))


def to_query(series: np.ndarray, query: np.ndarray) -> np.ndarray:
    """Distance from `query` (length W) to every window of `series`; entry j is the window ending
    at position j + W − 1."""
    y, q = np.asarray(series, float), np.asarray(query, float)
    w = len(q)
    qc = q - q.mean()
    # squared distance = var(window) + var(query) − 2·cov; cov uses the demeaned query only
    cov = np.convolve(y, qc[::-1], mode="valid") / w
    c1 = np.cumsum(np.r_[0.0, y])
    c2 = np.cumsum(np.r_[0.0, y * y])
    mean = (c1[w:] - c1[:-w]) / w
    var = (c2[w:] - c2[:-w]) / w - mean**2
    return np.sqrt(np.maximum(var + qc.var() - 2 * cov, 0.0))


def pairwise(series: np.ndarray, w: int) -> np.ndarray:
    """Matrix of distances between every pair of windows of length w (N × N, N = len − w + 1)."""
    z = sliding_window_view(np.asarray(series, float), w)
    z = z - z.mean(axis=1, keepdims=True)
    sq = (z * z).mean(axis=1)
    d2 = z @ z.T
    d2 *= -2.0 / w
    d2 += sq[:, None]
    d2 += sq[None, :]
    np.maximum(d2, 0.0, out=d2)
    return np.sqrt(d2, out=d2)


def pairwise_znorm(series: np.ndarray, w: int) -> np.ndarray:
    """z-normalised distance sqrt(2·(1 − Pearson)) between every pair of windows, which also
    rescales the price axis; for sensitivity only."""
    z = sliding_window_view(np.asarray(series, float), w)
    z = z - z.mean(axis=1, keepdims=True)
    z = z / np.sqrt((z * z).mean(axis=1, keepdims=True))
    rho = z @ z.T
    rho /= w
    np.clip(rho, -1.0, 1.0, out=rho)
    rho *= -2.0
    rho += 2.0
    return np.sqrt(rho, out=rho)


def profile(dist: np.ndarray, exclusion: int) -> tuple[np.ndarray, np.ndarray]:
    """Nearest-neighbour distance of every window to any window at least `exclusion` positions
    away, and that neighbour's index: a non-normalised matrix profile."""
    n = len(dist)
    value, nn = np.empty(n), np.empty(n, dtype=int)
    cols = np.arange(n)
    for lo in range(0, n, 256):  # row blocks keep the temporaries small
        rows = np.arange(lo, min(lo + 256, n))
        block = np.where(np.abs(rows[:, None] - cols[None, :]) < exclusion, np.inf, dist[rows])
        nn[rows] = block.argmin(axis=1)
        value[rows] = block[np.arange(len(rows)), nn[rows]]
    return value, nn


def top_k(dist: np.ndarray, k: int, exclusion: int, eligible: int | None = None) -> np.ndarray:
    """Indices of the k nearest windows, each at least `exclusion` positions from those already
    chosen (greedy), among the first `eligible` windows (all by default)."""
    d = dist if eligible is None else dist[:eligible]
    chosen: list[int] = []
    for j in np.argsort(d, kind="stable"):
        if not np.isfinite(d[j]):
            break
        if all(abs(j - c) >= exclusion for c in chosen):
            chosen.append(int(j))
            if len(chosen) == k:
                break
    return np.array(chosen, dtype=int)


def pearson_levels(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.corrcoef(x, y)[0, 1])


def pearson_returns(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.corrcoef(np.diff(x), np.diff(y))[0, 1])
