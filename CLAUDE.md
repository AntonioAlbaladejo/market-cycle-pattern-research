# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

**market-cycle-pattern-research** asks whether historical S&P 500 analogues, windows of past weekly
prices that resemble the recent path, are closer than chance and carry information about what came
next. It started from a visual overlay of 1997-2002 on 2024-2026. Predictive value is a hypothesis
under test, never a premise. A negative result is a result.

If `docs/WORKLOG.md` exists locally, read it first. It is deliberately not versioned.

## Commands

```bash
uv sync                                               # install (creates .venv)
uv run pytest                                         # tests
uv run ruff check . && uv run ruff format --check .   # lint
uv run python -m src.data download                    # dated raw snapshots: ^GSPC (Yahoo), SP500 (FRED)
uv run python -m src.quality                          # structural checks, revisions, cross-source
uv run python -m src.analog reconstruct               # recover the overlay's lag and offset
uv run python -m src.similarity validate              # H1b.b validation, logged, first
uv run python -m src.similarity H1                    # H1a, H1b.b, H1c table, logged
uv run python -m src.similarity H1-blocks             # sensitivity, logged
uv run python -m src.similarity plot                  # H1 figure (not a trial)
uv run python -m src.forecast validate                # H2 pipeline on iid histories, logged, first
uv run python -m src.forecast H2                      # the four H2 tests, logged
uv run python -m src.forecast H2-sensitivity          # W, k, distance variants, logged
uv run python -m src.forecast random-analogues        # exploratory diagnostic, logged
uv run python -m src.analog status                    # H3 forward check, logged
uv run python -m src.episodes count                   # H4 structural count and power, logged
uv run python -m src.episodes validate                # H4 validation, logged, first
uv run python -m src.episodes H4                      # H4 tests and episode table, logged
uv run python -m src.episodes H4-sensitivity          # H4 threshold variants, logged
uv run python -m src.scenarios validate               # coverage of the scenario intervals, logged
uv run python -m src.scenarios                        # descriptive scenarios to the freeze, logged
uv run python -m src.conditional validate H6          # H6 checks and power gate (also H7), logged, first
uv run python -m src.conditional run                  # H6 and H7 tests that passed the checks, logged
uv run python -m src.weekly                           # idempotent weekly job (cron, hourly at :17)
uv run python -m src.page                             # page/data.json for the review page (local)
```

The weekly job is installed in the owner's crontab and writes `reports/` (ignored by git). The
review page lives in `page/` (ignored by git, not in English) and is published outside the repo.

Heavy jobs run capped, so that a job that grows too large dies alone instead of pushing the system
into swap:

```bash
systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 \
  nice -n 19 uv run python -m src.<module> ...
```

## Layout

| Path | Role |
|------|------|
| `src/data.py` | Raw snapshots, weekly bars, `FREEZE`, and `weekly()`, the loader all research code must use |
| `src/quality.py` | Structural data checks, revisions between snapshots, agreement with FRED |
| `src/distance.py` | Shift-only distance between windows of log closes, query search, pairwise matrix, profile |
| `src/analog.py` | The 1997-2002 analogue: overlay reconstruction and its forward test (H3) |
| `src/similarity.py` | H1: nearest-twin rarity, synthetic-history null, table of analogues |
| `src/forecast.py` | H2: walk-forward analogue forecasts, baselines B0 and B1, scoring |
| `src/stats.py` | Stationary and circular block bootstraps, Benjamini-Hochberg |
| `src/episodes.py` | H4: correction-then-rally episodes, random spaced-week null, episode table |
| `src/scenarios.py` | Descriptive scenarios at 13, 52 and 104 weeks; not a forecast (docs/SCENARIOS.md) |
| `src/conditional.py` | H6 and H7: do volatility or market phase improve the scenario frequencies |
| `src/weekly.py` | Idempotent weekly job: snapshot, checks, H3 status, descriptive H5 tracking, dated report |
| `src/page.py` | Exports the data drawn by the review page |
| `src/plots.py` | Figure style for the docs |
| `src/registry.py` | Append-only `research/trials.jsonl` |
| `tests/` | pytest |

`data/` is generated and never committed.

## Non-negotiable research rules

Full text in [docs/PROTOCOL.md](docs/PROTOCOL.md), which overrides everything else.

- **Pre-register before testing.** A hypothesis entry in [docs/HYPOTHESES.md](docs/HYPOTHESES.md) is
  committed, alone, before its test runs. Never edit an entry after its test ran; add a variant.
- **Log every trial,** including failed, discarded and sensitivity runs.
- **Freeze.** Historical tests read weekly closes up to `FREEZE` only. Data after it is forward data,
  read only by pre-registered forward tests (`weekly(forward=True)`).
- **Causality.** A forecast at week *t* uses closes up to *t*; an analogue's outcome must be complete
  by *t* and its window must not overlap the query. Every forecast needs a future-invariance test.
- **Nulls go through the same search,** and baselines are always reported next to an analogue.
- **Never present an analogue path as a forecast,** and never emit buy or sell recommendations.

## Public content

Everything committed is public and must be in English. Keep it impersonal and project-focused:
nothing about the repository owner's personal circumstances.

## Conventions

- Python 3.12 · uv · pandas · NumPy · Parquet · matplotlib · pytest · ruff. Add other dependencies
  only when code needs them.
- Always use `uv run ...`, never `pip install`.
- Checks go through pytest, not ad-hoc `__main__` self-checks.

## Commits

Commit in small logical steps and push to `main` once the tests, ruff and the content check pass (the
`pre-push` hook runs them where it is installed). Never bypass that hook, force-push or rewrite pushed
history. Code that sends real orders is the exception: it goes through a branch and the owner's review.

**Authorship, no exceptions:** no `Co-Authored-By: Claude`, no `Generated with Claude Code`, no 🤖
footer, and no mention of AI or tooling anywhere in the subject or body. The commit is authored by
the repository owner. This overrides any default co-authorship footer.

**Format: [Conventional Commits](https://www.conventionalcommits.org/).** `<type>(<scope>): <subject>`,
in the imperative, lowercase after the colon, with no trailing period and at most 72 characters.
Wrap the body at 72.

- **Types:** `feat` · `fix` · `perf` · `refactor` · `test` · `docs` · `build` · `ci` · `chore` · `revert`.
- **Scopes:** `data`, `research`, `monitor`, `deps`. Omit the scope when a change spans the repository.
- **Pre-registration commits** are `docs(research): pre-register H<n> ...` and contain nothing else.
