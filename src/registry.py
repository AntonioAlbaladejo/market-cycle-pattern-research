"""Append-only trial registry (PROTOCOL §2).

research/trials.jsonl is committed: every trial ever run, failed, discarded and sensitivity runs
included, so that the number of things tried is never hidden.
"""

import hashlib
import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

TRIALS = Path("research/trials.jsonl")


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()


def _state() -> dict:
    return {
        "code": _git("rev-parse", "--short", "HEAD"),
        # the registry itself changes with every run, so it does not make the next one dirty
        "dirty": bool(
            _git("status", "--porcelain", "--untracked-files=no", "--", ".", f":!{TRIALS}")
        ),
    }


# Taken when the run starts: a long run must not be stamped with edits or commits made while it ran.
STARTED = _state()


def log(kind: str, hypothesis: str, config: dict, results: dict | None = None) -> dict:
    """Append one record, stamped with the code version the run started on."""
    record = {
        "at": datetime.now(UTC).isoformat(timespec="seconds"),
        "kind": kind,
        "hypothesis": hypothesis,
        "config_hash": hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:12],
        "config": config,
        **STARTED,
        "results": results or {},
    }
    TRIALS.parent.mkdir(parents=True, exist_ok=True)
    with open(TRIALS, "a") as f:
        f.write(json.dumps(record, default=str) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return record


def records() -> list[dict]:
    return [json.loads(line) for line in TRIALS.read_text().splitlines()] if TRIALS.exists() else []
