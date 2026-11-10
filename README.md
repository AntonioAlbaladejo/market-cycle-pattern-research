# market-cycle-pattern-research

Do historical S&P 500 analogues carry information about what comes next?

A weekly chart of 1997-2002, moved forward 1,384 weeks and dropped onto 2024-2026 on a logarithmic
scale, with nothing stretched in time or price, tracks the recent market closely: a 19 % fall in
1998 and in 2025, a 57-60 % rally from each closing low, and a peak in March 2000 that lands within
a week of October 2026's. This project asks three separate questions about that resemblance:

1. **Is it unusual?** Is the present closer to some past window than a search through a century of
   history would produce by chance?
2. **Do analogues predict anything?** Across every week since 1960, do the closest past windows
   forecast the next year's drawdown better than simple baselines?
3. **Does this analogue hold?** A forward test of the 1997-2002 path, with invalidation rules fixed
   before the data arrives.

There is **no forecast and no recommendation** here. An analogue path is a scenario. A negative
result is a result, and will be documented as such.

![The overlay, reconstructed](docs/figures/overlay_reconstruction.png)

## Documents

- [docs/PROTOCOL.md](docs/PROTOCOL.md): research protocol
- [docs/HYPOTHESES.md](docs/HYPOTHESES.md): pre-registered hypotheses
- [docs/DATA.md](docs/DATA.md): sources, weekly bars, quality and limitations
- [docs/RESULTS.md](docs/RESULTS.md): the outcome of each pre-registered test

## Getting the data

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python -m src.data download
uv run python -m src.quality
uv run python -m src.analog reconstruct
```

## License

MIT
