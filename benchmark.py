#!/usr/bin/env python3
"""Performance benchmark for the bounty‑broker claim workflow.

The script measures the latency of the core claim operations:
  * Detecting a `/claim` command in a comment
  * Posting a comment back to the issue
  * Assigning the claimant to the issue

It runs a configurable number of iterations and reports the average
time and standard deviation. The implementation uses the real functions
from ``claim.py`` but replaces the network calls with lightweight mocks
so the benchmark can be executed locally without GitHub credentials.
"""

import time
import statistics
from typing import Callable, List

# Import the functions we want to benchmark. They are written to be
# easily mockable because ``claim.py`` imports ``gh`` which is patched
# in the test suite.
from claim import comment, assign, CLAIM_RX, CLOSES_RX, CLAIMED_RX

# ---------------------------------------------------------------------------
# Mock helpers – replace the network calls with no‑op functions that simulate
# a tiny delay (to mimic network latency) but do not perform any I/O.
# ---------------------------------------------------------------------------

def _mock_post_json(url: str, headers: dict, payload: dict):
    # Simulate a small network round‑trip (1‑2 ms).
    time.sleep(0.0015)
    return {"url": url, "payload": payload}

def _mock_get_json(url: str, headers: dict, params: dict = None):
    time.sleep(0.001)
    # Return a minimal structure that satisfies the callers.
    return []

# Patch the ``gh`` module used inside ``claim.py``.
import claim as claim_mod
claim_mod.gh.post_json = _mock_post_json
claim_mod.gh.get_json = _mock_get_json

# ---------------------------------------------------------------------------
# Benchmark utilities
# ---------------------------------------------------------------------------

def _measure(func: Callable, *args, **kwargs) -> float:
    """Execute *func* once and return the elapsed time in seconds."""
    start = time.perf_counter()
    func(*args, **kwargs)
    return time.perf_counter() - start


def run_benchmark(iterations: int = 100) -> dict:
    """Run the benchmark suite.

    Parameters
    ----------
    iterations: int
        Number of times each operation is executed.

    Returns
    -------
    dict
        A mapping with average latency and standard deviation for each
        measured operation.
    """
    timings: dict[str, List[float]] = {
        "detect_claim": [],
        "post_comment": [],
        "assign_user": [],
    }

    sample_comment = "/claim #123"
    issue_number = 42
    user = "test‑user"

    for _ in range(iterations):
        # 1. Detect claim command
        t = _measure(CLAIM_RX.search, sample_comment)
        timings["detect_claim"].append(t)

        # 2. Post a comment (mocked network call)
        t = _measure(comment, issue_number, "✅ claimed")
        timings["post_comment"].append(t)

        # 3. Assign the user (mocked network call)
        t = _measure(assign, issue_number, user)
        timings["assign_user"].append(t)

    # Compute statistics
    report = {}
    for name, values in timings.items():
        avg = statistics.mean(values)
        std = statistics.stdev(values) if len(values) > 1 else 0.0
        report[name] = {"average_ms": round(avg * 1000, 3), "stdev_ms": round(std * 1000, 3)}

    return report


if __name__ == "__main__":
    import json
    result = run_benchmark()
    print(json.dumps(result, indent=2))
