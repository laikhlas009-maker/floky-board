import json
import re
from benchmark import run_benchmark


def test_benchmark_structure():
    """Validate that the benchmark returns the expected JSON schema.

    The test does not enforce strict performance thresholds because they
    depend on the execution environment, but it ensures the keys exist and
    the values are numeric.
    """
    report = run_benchmark(iterations=10)
    # Expected top‑level keys
    expected_keys = {"detect_claim", "post_comment", "assign_user"}
    assert set(report.keys()) == expected_keys

    for metric in report.values():
        assert "average_ms" in metric and "stdev_ms" in metric
        # Values should be numbers (int or float)
        assert isinstance(metric["average_ms"], (int, float))
        assert isinstance(metric["stdev_ms"], (int, float))
        # Basic sanity check – latency should be positive and reasonable (< 100 ms)
        assert metric["average_ms"] > 0
        assert metric["average_ms"] < 100

        # Standard deviation can be zero for very small sample sizes
        assert metric["stdev_ms"] >= 0
