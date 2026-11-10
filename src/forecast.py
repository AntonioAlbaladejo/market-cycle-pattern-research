"""H2: do analogues forecast next-year drawdowns better than simple baselines? (HYPOTHESES.md §H2)

Walk-forward: at every origin week, the closest past windows to the last W weeks forecast the
outcome as the mean of what followed them, using only data available at the origin.

    uv run python -m src.forecast validate         # the pipeline on iid histories, logged, first
    uv run python -m src.forecast H2               # the four tests and the descriptives, logged
    uv run python -m src.forecast H2-sensitivity   # W, k and distance variations, logged
    uv run python -m src.forecast random-analogues # exploratory: random past windows, logged
"""

import logging
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src import data, registry, stats
from src import distance as ds
from src.similarity import outcomes

log = logging.getLogger(__name__)

ORIGIN_START = pd.Timestamp("1960-01-01")
Z_80 = 2.49  # 1.645 + 0.842: one-sided 5 % test with 80 % power


@dataclass(frozen=True)
class Config:
    W: int = 138
    k: int = 5
    h: int = 52
    distance: str = "shift"  # or "znorm" (sensitivity)
    reps: int = 10_000
    seed: int = 0


def distances(lc: np.ndarray, cfg: Config) -> np.ndarray:
    return ds.pairwise(lc, cfg.W) if cfg.distance == "shift" else ds.pairwise_znorm(lc, cfg.W)


def select(dist: np.ndarray, origins: np.ndarray, cfg: Config, gap: int) -> list[np.ndarray]:
    """For each origin t, the end positions of the k closest non-overlapping windows that end at
    or before t − gap. `dist` is the pairwise matrix of windows of length W of the series."""
    w = cfg.W
    out = []
    for t in origins:
        eligible = t - gap - (w - 1) + 1
        sel = ds.top_k(dist[t - (w - 1)], cfg.k, w // 2, eligible=max(eligible, 0))
        out.append(sel + w - 1)
    return out


def trailing_features(lc: np.ndarray, w: int) -> np.ndarray:
    """Per week: constant, trailing 52-week volatility of weekly log returns, trailing W-week log
    return. Rows before both are defined are NaN."""
    n = len(lc)
    x = np.full((n, 3), np.nan)
    r = np.r_[np.nan, np.diff(lc)]
    vol = pd.Series(r).rolling(52).std().to_numpy()
    ret = np.r_[np.full(w, np.nan), lc[w:] - lc[:-w]]
    x[:, 0], x[:, 1], x[:, 2] = 1.0, vol, ret
    x[np.isnan(x).any(axis=1)] = np.nan
    return x


def baselines(y: np.ndarray, x: np.ndarray, origins: np.ndarray, h: int) -> tuple:
    """B0, the expanding mean, and B1, the expanding regression on `x`, each fit on weeks e with
    e + h ≤ t and applied at origin t."""
    ok = ~np.isnan(y)
    cs, cn = np.cumsum(np.where(ok, y, 0.0)), np.cumsum(ok)
    b0 = cs[origins - h] / cn[origins - h]

    use = ok & ~np.isnan(x).any(axis=1)
    xz = np.where(use[:, None], np.nan_to_num(x), 0.0)
    yz = np.where(use, y, 0.0)
    xtx = np.cumsum(xz[:, :, None] * xz[:, None, :], axis=0)
    xty = np.cumsum(xz * yz[:, None], axis=0)
    beta = np.linalg.solve(xtx[origins - h], xty[origins - h][:, :, None])[:, :, 0]
    b1 = (x[origins] * beta).sum(axis=1)
    return b0, b1


def score(y, model, base, block: int, reps: int, seed: int) -> dict:
    """Out-of-sample R² of `model` against `base`, with a circular block bootstrap."""
    lb = (y - base) ** 2
    d = lb - (y - model) ** 2
    boot = stats.circular_block_means(np.c_[d, lb], block, reps, seed)
    est = float(d.mean())
    ratio = boot[:, 0] / boot[:, 1]
    se = float(boot[:, 0].std(ddof=1))
    return {
        "R2": est / float(lb.mean()),
        "R2_ci_low": float(np.quantile(ratio, 0.025)),
        "R2_ci_high": float(np.quantile(ratio, 0.975)),
        "p": float(((boot[:, 0] - est >= est).sum() + 1) / (reps + 1)),
        "mde_R2": Z_80 * se / float(lb.mean()),
        "n": len(y),
    }


def by_decade(index: pd.DatetimeIndex, y, model, base) -> dict:
    df = pd.DataFrame({"lb": (y - base) ** 2, "lm": (y - model) ** 2}, index=index)
    g = df.groupby(index.year // 10 * 10).sum()
    return {int(k): float(1 - v["lm"] / v["lb"]) for k, v in g.iterrows()}


def spearman(a, b) -> float:
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))


def evaluate(lc: np.ndarray, index: pd.DatetimeIndex, cfg: Config, horizons=(52,)) -> dict:
    """Every test and descriptive of H2 for one configuration."""
    n = len(lc)
    first = int(np.searchsorted(index, ORIGIN_START))
    x = trailing_features(lc, cfg.W)
    dist = distances(lc, cfg)
    out: dict = {"by_h": {}}
    for h in horizons:
        origins = np.arange(first, n - h)
        chosen = select(dist, origins, cfg, gap=max(cfg.W, h))
        last = select(dist, np.array([n - 1]), cfg, gap=max(cfg.W, h))[0]
        ret, dd = outcomes(lc, h)
        res_h = {}
        for name, y_all in (("dd", dd), ("ret", ret)):
            y = y_all[origins]
            a = np.array([y_all[e].mean() for e in chosen])
            b0, b1 = baselines(y_all, x, origins, h)
            block = 2 * h
            res_h[name] = {
                "vs_B0": score(y, a, b0, block, cfg.reps, cfg.seed),
                "vs_B1": score(y, a, b1, block, cfg.reps, cfg.seed),
                "decades_vs_B0": by_decade(index[origins], y, a, b0),
                "decades_vs_B1": by_decade(index[origins], y, a, b1),
                "spearman_analogue": spearman(a, y),
                "spearman_B1": spearman(b1, y),
                "rmse": {
                    "analogue": float(np.sqrt(np.mean((y - a) ** 2))),
                    "B0": float(np.sqrt(np.mean((y - b0) ** 2))),
                    "B1": float(np.sqrt(np.mean((y - b1) ** 2))),
                },
            }
            # forecast at the last week, as a scenario
            f0, f1 = baselines(y_all, x, np.array([n - 1]), h)
            res_h[name]["at_freeze"] = {
                "analogue": float(y_all[last].mean()),
                "analogue_ends": [str(index[e].date()) for e in last],
                "analogue_outcomes": [float(v) for v in y_all[last]],
                "B0": float(f0[0]),
                "B1": float(f1[0]),
            }
        out["by_h"][h] = res_h
    return out


def stable(decades: dict) -> bool:
    return sum(v > 0 for v in decades.values()) >= 5


def run(cfg: Config | None = None, label: str = "H2", horizons=(13, 26, 52, 104)) -> dict:
    cfg = cfg or Config()
    w = data.weekly()
    res = evaluate(data.log_close(w), w.index, cfg, horizons)
    main = res["by_h"][cfg.h]
    tests = {
        "H2.0-dd": main["dd"]["vs_B0"],
        "H2.1-dd": main["dd"]["vs_B1"],
        "H2.0-ret": main["ret"]["vs_B0"],
        "H2.1-ret": main["ret"]["vs_B1"],
    }
    passed = stats.fdr([t["p"] for t in tests.values()])
    decades = {
        "H2.0-dd": main["dd"]["decades_vs_B0"],
        "H2.1-dd": main["dd"]["decades_vs_B1"],
        "H2.0-ret": main["ret"]["decades_vs_B0"],
        "H2.1-ret": main["ret"]["decades_vs_B1"],
    }
    res["decision"] = {
        name: {
            "fdr": ok,
            "stable": stable(decades[name]),
            "confirmed": bool(ok and stable(decades[name]) and tests[name]["R2"] > 0),
        }
        for name, ok in zip(tests, passed, strict=True)
    }
    registry.log("test", label, cfg.__dict__ | {"freeze": str(data.FREEZE)}, res)
    return res


def validate(histories: int = 100, reps: int = 2000, seed: int = 0) -> dict:
    """The H2.0-dd test on histories with no predictability: iid draws of the real returns."""
    w = data.weekly()
    lc = data.log_close(w)
    r = np.diff(lc)
    rng = np.random.default_rng(seed)
    cfg = Config(reps=reps)
    p, r2 = [], []
    for i in range(histories):
        fake = lc[0] + np.r_[0.0, np.cumsum(rng.choice(r, len(r)))]
        s = evaluate(fake, w.index, Config(reps=reps, seed=i))["by_h"][52]["dd"]["vs_B0"]
        p.append(s["p"])
        r2.append(s["R2"])
        log.info("history %d: p=%.3f R2=%.4f", i, s["p"], s["R2"])
    res = {
        "rejection_rate": float(np.mean(np.array(p) < 0.05)),
        "mean_p": float(np.mean(p)),
        "mean_R2": float(np.mean(r2)),
        "passed": bool(np.mean(np.array(p) < 0.05) <= 0.10),
    }
    registry.log("validation", "H2.0-dd", cfg.__dict__ | {"histories": histories}, res)
    return res


def sensitivity() -> dict:
    out = {}
    variants = {
        "W52": Config(W=52),
        "W104": Config(W=104),
        "W208": Config(W=208),
        "k3": Config(k=3),
        "k10": Config(k=10),
        "znorm": Config(distance="znorm"),
    }
    for name, cfg in variants.items():
        res = run(replace_reps(cfg), label=f"H2-sens-{name}", horizons=(52,))
        main = res["by_h"][52]
        pairs = [(t, b) for t in ("dd", "ret") for b in ("B0", "B1")]
        out[name] = {f"{t}-{b}": round(main[t][f"vs_{b}"]["R2"], 4) for t, b in pairs}
        log.info("%s %s", name, out[name])
    return out


def random_analogues(draws: int = 200, seed: int = 0) -> dict:
    """Exploratory, added after H2 ran: the same forecast from k random eligible windows instead
    of the k closest. Separates the noise of averaging k outcomes from information in the shape."""
    cfg = Config()
    w = data.weekly()
    lc = data.log_close(w)
    n = len(lc)
    origins = np.arange(int(np.searchsorted(w.index, ORIGIN_START)), n - cfg.h)
    _, dd = outcomes(lc, cfg.h)
    y = dd[origins]
    b0, _ = baselines(dd, trailing_features(lc, cfg.W), origins, cfg.h)
    shape = np.array([dd[e].mean() for e in select(distances(lc, cfg), origins, cfg, cfg.W)])
    lb = ((y - b0) ** 2).mean()
    rng = np.random.default_rng(seed)
    r2, rho = [], []
    for _ in range(draws):
        a = np.empty(len(origins))
        for i, t in enumerate(origins):
            eligible = t - cfg.W - (cfg.W - 1) + 1
            sel = ds.top_k(rng.random(eligible), cfg.k, cfg.W // 2) + cfg.W - 1
            a[i] = dd[sel].mean()
        r2.append(1 - ((y - a) ** 2).mean() / lb)
        rho.append(spearman(a, y))
    r2, rho = np.array(r2), np.array(rho)
    shape_r2 = float(1 - ((y - shape) ** 2).mean() / lb)
    res = {
        "shape_R2_vs_B0": shape_r2,
        "shape_spearman": spearman(shape, y),
        "random_R2_mean": float(r2.mean()),
        "random_R2_p05_p95": [float(np.quantile(r2, 0.05)), float(np.quantile(r2, 0.95))],
        "random_spearman_p05_p95": [float(np.quantile(rho, 0.05)), float(np.quantile(rho, 0.95))],
        "share_random_at_or_above_shape": float((r2 >= shape_r2).mean()),
    }
    registry.log("exploratory", "H2-random-analogues", cfg.__dict__ | {"draws": draws}, res)
    return res


def replace_reps(cfg: Config, reps: int = 2000) -> Config:
    return Config(**(cfg.__dict__ | {"reps": reps}))


if __name__ == "__main__":
    import json

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    cmd = sys.argv[1:]
    if cmd == ["validate"]:
        print(validate())
    elif cmd == ["H2"]:
        print(json.dumps(run(), indent=1, default=str))
    elif cmd == ["random-analogues"]:
        print(json.dumps(random_analogues(), indent=1))
    elif cmd == ["H2-sensitivity"]:
        print(json.dumps(sensitivity(), indent=1))
    else:
        sys.exit("usage: python -m src.forecast validate | H2 | H2-sensitivity")
