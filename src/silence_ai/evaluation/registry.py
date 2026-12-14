"""Append-only experiment registry (experiments/registry.jsonl).

Every run — successful, failed or inconclusive — is recorded with its configuration, data
version, git commit, seed and results. Metrics are written by code from actual outputs; nothing
in the registry is typed by hand.
"""

from __future__ import annotations

import platform
import subprocess
from typing import Any

from silence_ai.utilities.config import ROOT, load_config, path
from silence_ai.utilities.io import append_jsonl, read_jsonl, utc_now


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, timeout=10)
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True,
                               timeout=10).stdout.strip()
        return out.stdout.strip() + ("-dirty" if dirty else "")
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def register_experiment(exp_id: str, hypothesis: str, objective: str, dataset: str, model: str,
                        config: dict[str, Any], split: str, status: str, results: dict[str, Any],
                        artefacts: list[str], limitations: str, interpretation: str = "",
                        seed: int | None = None, runtime_s: float | None = None) -> dict:
    rec = {
        "exp_id": exp_id, "timestamp_utc": utc_now(), "git_commit": git_commit(),
        "hypothesis": hypothesis, "objective": objective, "dataset_version": dataset, "model": model,
        "config": config, "seed": seed if seed is not None else load_config()["project"]["random_seed"],
        "split": split, "status": status, "results": results, "artefacts": artefacts,
        "limitations": limitations, "interpretation": interpretation, "runtime_s": runtime_s,
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
    }
    append_jsonl(path("experiments") / "registry.jsonl", [rec])
    return rec


def load_registry() -> list[dict]:
    return read_jsonl(path("experiments") / "registry.jsonl")
