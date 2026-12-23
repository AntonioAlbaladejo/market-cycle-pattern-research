"""Scenarios over 13, 52 and 104 weeks from the freeze: what history contains, not a forecast.

Layer 1 describes the weekly history: ranges of forward return and drawdown, and how often each
scenario occurred, after every week and after the weeks whose trailing volatility was most like the
present's. Layer 2 puts the closest past windows next to it, with the results of the tests on
whether they carry information. Definitions and reading: docs/SCENARIOS.md.

    uv run python -m src.scenarios validate   # coverage of the intervals on iid histories, logged
    uv run python -m src.scenarios            # tables and figure with data to the freeze, logged
"""

import json
import logging
import sys

import numpy as np
import pandas as pd

from src import analog, data, registry, similarity
from src import distance as ds

log = logging.getLogger(__name__)

HORIZONS = (13, 52, 104)
QUANTILES = (0.10, 0.25, 0.50, 0.75, 0.90)
VOL_WEEKS = 52  # the trailing volatility of H2's baseline B1
NEAREST = 0.20  # share of all weeks counted as having a volatility like the present's
SHALLOW, DEEP = -0.10, -0.20  # simple returns from the starting weekly close
SCENARIOS = ("shallow", "correction", "deep")


def like_present(lc: np.ndarray, share: float = NEAREST) -> tuple[np.ndarray, float, float]:
    """Weeks whose trailing volatility ranks closest to the last week's: a band of ranks `share`
    wide centred on it, moved inwards at the ends. Also the present volatility and its rank."""
    vol = pd.Series(np.r_[np.nan, np.diff(lc)]).rolling(VOL_WEEKS).std()
    rank = vol.rank(pct=True).to_numpy()
    low = min(max(rank[-1] - share / 2, 0.0), 1.0 - share)
    return (rank >= low) & (rank <= low + share), float(vol.iloc[-1]), float(rank[-1])


def classify(dd: np.ndarray) -> np.ndarray:
    """0 shallow, 1 correction, 2 deep, from log drawdowns below the starting close."""
    simple = np.expm1(dd)
    return np.where(simple <= DEEP, 2, np.where(simple <= SHALLOW, 1, 0))


def separate(flag: np.ndarray, h: int) -> int:
    """How many flagged weeks can be picked, from the first on, at least h weeks apart."""
    count, last = 0, -h
    for i in np.flatnonzero(flag):
        if i - last >= h:
            count, last = count + 1, i
    return count


def weighted_quantiles(ordered: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """QUANTILES of sorted values that count `weights` times each."""
    cum = np.cumsum(weights)
    return ordered[np.searchsorted(cum, np.array(QUANTILES) * cum[-1])]


def describe(
    ret: np.ndarray, dd: np.ndarray, flag: np.ndarray, h: int, reps: int, seed: int
) -> dict:
    """Quantiles, scenario frequencies and their 95 % intervals over the flagged weeks.

    The circular block bootstrap (blocks of 2h) resamples whole weeks of the history, flag included,
    so that both the overlap of the outcomes and the clustering of the flagged weeks count."""
    known = ~np.isnan(ret)
    ret, dd, flag = ret[known], dd[known], flag[known]
    n, block = len(ret), 2 * h
    orders = {"R": np.argsort(ret), "DD": np.argsort(dd)}
    values = {"R": ret, "DD": dd}
    classes = classify(dd)

    def measure(count: np.ndarray) -> np.ndarray:
        parts = [weighted_quantiles(values[k][o], count[o]) for k, o in orders.items()]
        return np.concatenate([*parts, np.bincount(classes, count, 3) / count.sum()])

    point = measure(flag.astype(float))
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(reps):
        starts = rng.integers(0, n, -(-n // block))
        idx = ((starts[:, None] + np.arange(block)) % n).ravel()[:n]
        count = np.bincount(idx, minlength=n) * flag
        if count.sum():
            boot.append(measure(count))
    low, high = np.quantile(boot, [0.025, 0.975], axis=0)
    names = [f"{k}_{int(q * 100)}" for k in orders for q in QUANTILES] + list(SCENARIOS)
    return {
        "weeks": int(flag.sum()),
        "separate": separate(flag, h),
        "stats": {
            k: {"value": float(p), "low": float(a), "high": float(b)}
            for k, p, a, b in zip(names, point, low, high, strict=True)
        },
        "ending_return": {
            s: [float(x) for x in np.quantile(ret[flag & (classes == i)], [0.1, 0.5, 0.9])]
            if (flag & (classes == i)).any()
            else None
            for i, s in enumerate(SCENARIOS)
        },
    }


def closest(w: pd.DataFrame, k: int = 10) -> pd.DataFrame:
    """H1c's table: the k closest past windows to the present and what followed each."""
    lc = data.log_close(w)
    dist = ds.to_query(lc[: len(lc) - similarity.W], lc[-similarity.W :])
    return similarity.analogue_table(w, dist, k)


def verdicts() -> dict:
    """The registered results of the tests on analogues: the last logged run of each."""
    last = {r["hypothesis"]: r["results"] for r in registry.records() if r["kind"] == "test"}
    h1, h2, h4 = last["H1"], last["H2"], last["H4"]
    if any(h1["fdr_pass"].values()) or any(d["confirmed"] for d in h2["decision"].values()):
        raise ValueError("a registered test is no longer rejected: review layer 2")
    return {
        "H1": {"H1a": h1["H1a_pi"], "H1b.b": h1["H1b_p"]},
        "H2": {
            str(h): {
                y: {b: h2["by_h"][str(h)][y][f"vs_{b}"]["R2"] for b in ("B0", "B1")}
                for y in ("ret", "dd")
            }
            for h in HORIZONS
        },
        "H4": {"dd": h4["dd"]["p"], "ret": h4["ret"]["p"]},
    }


def levels(close: float) -> dict:
    return {"start": close, "shallow_out": close * (1 + SHALLOW), "deep_in": close * (1 + DEEP)}


def build(w: pd.DataFrame, reps: int = 10_000, seed: int = 0) -> dict:
    lc = data.log_close(w)
    flag, vol, rank = like_present(lc)
    every = np.ones(len(lc), bool)
    res: dict = {
        "last_week": str(w.index[-1].date()),
        "volatility": {"weekly": vol, "annual": vol * np.sqrt(52), "rank": rank},
        "levels": levels(float(w["close"].iloc[-1])),
        "by_h": {},
    }
    table = closest(w)
    for h in HORIZONS:
        ret, dd = similarity.outcomes(lc, h)
        a_ret, a_dd = table[f"R{h}"].to_numpy(), table[f"DD{h}"].to_numpy()
        res["by_h"][h] = {
            "all": describe(ret, dd, every, h, reps, seed),
            "like_present": describe(ret, dd, flag, h, reps, seed),
            "analogues": {
                "R": a_ret.tolist(),
                "DD": a_dd.tolist(),
                "scenarios": np.bincount(classify(a_dd), minlength=3).tolist(),
            },
        }
    res["analogue_ends"] = [str(e) for e in table["end"]]
    res["verdicts"] = verdicts()
    return res


def validate(histories: int = 200, reps: int = 400, seed: int = 0) -> dict:
    """Coverage of the 95 % intervals on histories drawn independently from the real weekly returns.
    There the volatility says nothing, so both layers of `describe` share one true value, taken
    from an independent simulation."""
    w = data.weekly()
    r = np.diff(data.log_close(w))
    rng = np.random.default_rng(seed)
    out: dict = {}
    truth = {}
    for h in HORIZONS:
        paths = np.cumsum(rng.choice(r, (100_000, h)), axis=1)
        dd = np.minimum(0.0, paths.min(axis=1))
        truth[h] = {f"R_{int(q * 100)}": np.quantile(paths[:, -1], q) for q in QUANTILES}
        truth[h] |= {f"DD_{int(q * 100)}": np.quantile(dd, q) for q in QUANTILES}
        truth[h] |= {s: float((classify(dd) == i).mean()) for i, s in enumerate(SCENARIOS)}
    hits: dict = {}
    for i in range(histories):
        lc = np.r_[0.0, np.cumsum(rng.choice(r, len(r)))]
        flag, _, _ = like_present(lc)
        for h in HORIZONS:
            ret, dd = similarity.outcomes(lc, h)
            for name, f in (("all", np.ones(len(lc), bool)), ("like_present", flag)):
                stats = describe(ret, dd, f, h, reps, i)["stats"]
                for k, s in stats.items():
                    inside = s["low"] <= truth[h][k] <= s["high"]
                    hits.setdefault((name, h), {}).setdefault(k, []).append(inside)
    for (name, h), by_stat in hits.items():
        cover = {k: float(np.mean(v)) for k, v in by_stat.items()}
        out.setdefault(name, {})[h] = {"mean": float(np.mean(list(cover.values()))), **cover}
    config = {"histories": histories, "reps": reps, "seed": seed}
    registry.log("validation", "scenarios", config, out)
    return out


def _pct(x: float, digits: int = 1) -> str:
    return f"{round(100 * x, digits) + 0.0:+.{digits}f} %"


def _range(s: dict, log_units: bool = True) -> str:
    if log_units:
        v, a, b = (np.expm1(s[k]) for k in ("value", "low", "high"))
        return f"{_pct(v)} [{_pct(a, 0)[:-2]}, {_pct(b, 0)[:-2]}]"
    return f"{100 * s['value']:.0f} % [{100 * s['low']:.0f}, {100 * s['high']:.0f}]"


def text(res: dict) -> str:
    """The tables, as Markdown."""
    lv, vol, v = res["levels"], res["volatility"], res["verdicts"]
    lines = [
        f"Weekly closes to {res['last_week']}; start {lv['start']:,.2f}. Frequencies of the past, "
        "not probabilities of the future; no recommendation.",
        f"Trailing 52-week volatility {100 * vol['annual']:.1f} % a year, percentile "
        f"{100 * vol['rank']:.0f} of the history.",
        "",
        "### Layer 1: ranges [95 % interval]",
        "",
        "| Weeks | After | Outcome | " + " | ".join(f"P{int(q * 100)}" for q in QUANTILES) + " |",
        "|---|---|---|" + "---|" * len(QUANTILES),
    ]
    labels = {"all": "every week", "like_present": "similar volatility"}
    for h, r in res["by_h"].items():
        for key, label in labels.items():
            for y, outcome in (("R", "return"), ("DD", "drawdown")):
                cells = [_range(r[key]["stats"][f"{y}_{int(q * 100)}"]) for q in QUANTILES]
                lines.append(f"| {h} | {label} | {outcome} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "### Scenarios: how often each occurred [95 % interval]",
        "",
        "| Weeks | After | Weeks counted (non-overlapping) | Shallow | Correction | Deep |",
        "|---|---|---|---|---|---|",
    ]
    for h, r in res["by_h"].items():
        for key, label in labels.items():
            cells = [_range(r[key]["stats"][s], log_units=False) for s in SCENARIOS]
            count = f"{r[key]['weeks']:,} ({r[key]['separate']})"
            lines.append(f"| {h} | {label} | {count} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Return at the end of the horizon inside each scenario, every week: P10 / median / P90",
        "",
        "| Weeks | Shallow | Correction | Deep |",
        "|---|---|---|---|",
    ]
    for h, r in res["by_h"].items():
        cells = [
            " / ".join(_pct(np.expm1(x), 0) for x in e) if e else "n/a"
            for e in r["all"]["ending_return"].values()
        ]
        lines.append(f"| {h} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "### Levels that rule each scenario out (weekly closes)",
        "",
        "| Scenario | Ruled out by |",
        "|---|---|",
        f"| Shallow | a close at or below {lv['shallow_out']:,.2f} |",
        f"| Correction | a close at or below {lv['deep_in']:,.2f}, or none at or below "
        f"{lv['shallow_out']:,.2f} by the end of the horizon |",
        f"| Deep | no close at or below {lv['deep_in']:,.2f} by the end of the horizon |",
        f"| The 1997-2002 path (H3, frozen) | a close above {analog.I1_LEVEL:,.2f} up to "
        f"{analog.HORIZON_END.date()} (I1), or no close 15 % below the running peak by "
        f"{analog.I2_DEADLINE.date()} (I2) |",
        "",
        "### Layer 2: the ten closest past windows",
        "",
        f"**Rejected as evidence.** H1: the resemblance is ordinary (pi = {v['H1']['H1a']:.2f}, "
        f"p = {v['H1']['H1b.b']:.2f}). H2: forecasts from the closest windows lose to the "
        f"historical mean (R2 below). H4: no sign that a correction and a rally come before deeper "
        f"drawdowns (p = {v['H4']['dd']:.2f} and {v['H4']['ret']:.2f}).",
        "",
        "| Weeks | Outcome | Lowest | Median | Highest | Every week, P10 to P90 | "
        "H2: R2 vs mean | H2: R2 vs regression |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for h, r in res["by_h"].items():
        for y, name, outcome in (("R", "ret", "return"), ("DD", "dd", "drawdown")):
            a, s = np.array(r["analogues"][y]), r["all"]["stats"]
            r2 = v["H2"][str(h)][name]
            lines.append(
                f"| {h} | {outcome} | "
                + " | ".join(_pct(np.expm1(f(a))) for f in (np.min, np.median, np.max))
                + f" | {_pct(np.expm1(s[f'{y}_10']['value']))} to "
                f"{_pct(np.expm1(s[f'{y}_90']['value']))} | {r2['B0']:+.2f} | {r2['B1']:+.2f} |"
            )
    lines += [
        "",
        "Of the ten, how many fell in each scenario (shallow / correction / deep): "
        + "; ".join(
            f"{h} weeks {' / '.join(map(str, r['analogues']['scenarios']))}"
            for h, r in res["by_h"].items()
        )
        + ".",
    ]
    return "\n".join(lines)


def plot(res: dict) -> None:
    from src import plots

    fig, axes = plots.plt.subplots(1, 2, figsize=(10, 4.8), dpi=150, sharey=True)
    fig.patch.set_facecolor(plots.SURFACE)
    rows = (
        ("all", "every week", plots.BLUE, 0.24),
        ("like_present", "similar volatility", plots.ORANGE, 0.0),
    )
    for ax, y, title in zip(
        axes,
        ("R", "DD"),
        ("Return at the end", "Deepest weekly close below the start"),
        strict=True,
    ):
        ax.set_facecolor(plots.SURFACE)
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_visible(False)
        ax.tick_params(colors=plots.INK_2, labelsize=9, length=0)
        ax.grid(True, axis="x", color=plots.GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.axvline(0, color=plots.INK_2, linewidth=0.8)
        for i, r in enumerate(res["by_h"].values()):
            for key, label, color, up in rows:
                q = [
                    100 * np.expm1(r[key]["stats"][f"{y}_{p}"]["value"])
                    for p in (10, 25, 50, 75, 90)
                ]
                at = -i + up
                ax.plot([q[0], q[4]], [at, at], color=color, linewidth=2, solid_capstyle="round")
                ax.plot([q[1], q[3]], [at, at], color=color, linewidth=7, solid_capstyle="butt")
                ax.plot(
                    q[2],
                    at,
                    "o",
                    color=plots.SURFACE,
                    markeredgecolor=color,
                    markeredgewidth=2,
                    markersize=8,
                    label=f"{label}: P10-P90, P25-P75, median" if i == 0 else None,
                )
            a = 100 * np.expm1(np.array(r["analogues"][y]))
            ax.plot(
                a,
                np.full(len(a), -i - 0.24),
                "D",
                color=plots.AQUA,
                markeredgecolor=plots.SURFACE,
                markeredgewidth=1,
                markersize=7,
                label="ten closest windows (no information found: H2)" if i == 0 else None,
            )
        ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f} %" if x else "0 %")
        ax.set_title(title, loc="left", fontsize=10, color=plots.INK)
    axes[0].set_yticks([-i for i in range(len(HORIZONS))], [f"{h} weeks" for h in HORIZONS])
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        names,
        loc="lower center",
        ncol=3,
        frameon=False,
        fontsize=8.5,
        labelcolor=plots.INK_2,
        bbox_to_anchor=(0.5, -0.05),
    )
    fig.suptitle(
        "What followed in the past, not a forecast",
        x=0.01,
        ha="left",
        fontsize=12,
        color=plots.INK,
    )
    fig.tight_layout()
    plots.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(plots.FIGURES / "scenarios.png", facecolor=fig.get_facecolor(), bbox_inches="tight")
    plots.plt.close(fig)


def run() -> dict:
    res = build(data.weekly())
    config = {
        "freeze": str(data.FREEZE),
        "horizons": HORIZONS,
        "vol_weeks": VOL_WEEKS,
        "nearest": NEAREST,
        "thresholds": [SHALLOW, DEEP],
        "reps": 10_000,
        "seed": 0,
    }
    registry.log("descriptive", "scenarios", config, res)
    plot(res)
    return res


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if sys.argv[1:] == ["validate"]:
        print(json.dumps(validate(), indent=1))
    elif not sys.argv[1:]:
        print(text(run()))
    else:
        sys.exit("usage: python -m src.scenarios [validate]")
