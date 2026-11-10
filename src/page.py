"""Data for the review page: one JSON file with everything the page draws.

Recomputed with the logged configurations and seeds; nothing here is a trial, so nothing is logged.

    uv run python -m src.page          # writes page/data.json
"""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from src import analog, data, registry, similarity
from src import distance as ds
from src import forecast as fc

log = logging.getLogger(__name__)

OUT = Path("page/data.json")


def _r(x, n: int = 5):
    return [None if not np.isfinite(v) else round(float(v), n) for v in np.asarray(x, float)]


def _plain(row) -> dict:
    """Dates as ISO strings, numbers rounded."""
    return {k: str(v) if hasattr(v, "isoformat") else round(float(v), 5) for k, v in row.items()}


def export() -> dict:
    wf = data.weekly(forward=True)
    w = wf.loc[: data.FREEZE]
    lc = data.log_close(w)
    W = similarity.W
    n = len(lc)

    # H1: the present's analogues, the profile of all windows and the synthetic null (H1b.b)
    q = lc[-W:]
    pool = lc[: n - W]
    dist = ds.to_query(pool, q)
    d_star = float(dist.min())
    analogues = []
    for _, row in similarity.analogue_table(w, dist).iterrows():
        end = int(w.index.get_loc(np.datetime64(row["end"])))
        analogues.append({"end_idx": end, **_plain(row)})
    profile, _ = ds.profile(ds.pairwise(lc, W), W)
    synthetic = similarity.best_in_synthetic(q, np.diff(pool), 2000, 52, 0, "circular")

    # H2: per-origin 52-week drawdown forecasts, as in the logged run
    cfg = fc.Config()
    origins = np.arange(int(np.searchsorted(w.index, fc.ORIGIN_START)), n - cfg.h)
    _, dd = similarity.outcomes(lc, cfg.h)
    chosen = fc.select(fc.distances(lc, cfg), origins, cfg, gap=max(cfg.W, cfg.h))
    a = np.array([dd[e].mean() for e in chosen])
    b0, b1 = fc.baselines(dd, fc.trailing_features(lc, cfg.W), origins, cfg.h)
    h2_logged = [r for r in registry.records() if r["hypothesis"] == "H2"][-1]["results"]
    table = []
    for h, v in h2_logged["by_h"].items():
        for k in ("dd", "ret"):
            x = v[k]
            table.append(
                {
                    "h": int(h),
                    "outcome": k,
                    "r2_b0": x["vs_B0"]["R2"],
                    "lo_b0": x["vs_B0"]["R2_ci_low"],
                    "hi_b0": x["vs_B0"]["R2_ci_high"],
                    "p_b0": x["vs_B0"]["p"],
                    "r2_b1": x["vs_B1"]["R2"],
                    "lo_b1": x["vs_B1"]["R2_ci_low"],
                    "hi_b1": x["vs_B1"]["R2_ci_high"],
                    "p_b1": x["vs_B1"]["p"],
                    "mde": max(x["vs_B0"]["mde_R2"], x["vs_B1"]["mde_R2"]),
                    "rho": x["spearman_analogue"],
                }
            )

    h4 = [r for r in registry.records() if r["hypothesis"] == "H4" and r["kind"] == "test"][-1]
    h4_sens = {
        r["hypothesis"].removeprefix("H4-sens-"): {
            "with_outcome": r["results"]["with_outcome"],
            "dd": r["results"]["dd"]["mean"],
            "dd_all": r["results"]["dd"]["unconditional"],
            "p_dd": r["results"]["dd"]["p"],
        }
        for r in registry.records()
        if r["hypothesis"].startswith("H4-sens-")
    }
    status = analog.status(wf)
    return {
        "meta": {
            "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
            "snapshot": data.daily().attrs["snapshot"],
            "freeze": str(data.FREEZE.date()),
            "W": W,
            "lag": analog.LAG,
            "visual_lag": analog.weeks_between(analog.REF_START, analog.VISUAL_START),
            "offset": analog.OFFSET,
            "ref_start": str(analog.REF_START.date()),
            "peak": analog.PEAK,
            "peak_week": str(analog.PEAK_WEEK.date()),
            "i1": round(analog.I1_LEVEL, 2),
            "i2_deadline": str(analog.I2_DEADLINE.date()),
            "horizon_end": str(analog.HORIZON_END.date()),
        },
        "weekly": {
            "t": [str(t.date()) for t in wf.index],
            "c": [round(float(c), 2) for c in wf["close"]],
        },
        "h1": {
            "d_star": d_star,
            "analogues": analogues,
            "profile": _r(profile),
            "synthetic": _r(synthetic),
        },
        "h2": {
            "t": [str(w.index[i].date()) for i in origins],
            "y": _r(dd[origins]),
            "a": _r(a),
            "b0": _r(b0),
            "b1": _r(b1),
            "table": table,
        },
        "h3": status,
        "h4": {k: h4["results"][k] for k in ("dd", "ret", "table", "episodes", "with_outcome")}
        | {"sensitivity": h4_sens},
        "pivots": [
            {"name": name, **_plain(r)}
            for name, r in analog.mapped_pivots(wf, analog.LAG, analog.OFFSET).iterrows()
        ],
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(export(), separators=(",", ":")))
    log.info("wrote %s (%.0f kB)", OUT, OUT.stat().st_size / 1024)
