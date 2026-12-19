# Bounty‑Broker

... (unchanged content) ...

## Performance Benchmark

A new **benchmark** module has been added to profile the claim workflow.

```bash
$ python benchmark.py
```

The script runs 100 iterations (configurable) of the three core steps:

1. Detecting a `/claim` command.
2. Posting a comment back to the issue.
3. Assigning the claimant.

It prints a JSON report with average latency (ms) and standard deviation.

The accompanying test `tests/test_benchmark.py` ensures the benchmark
produces a correctly‑structured report and that latencies stay within a
reasonable bound for a mocked environment.
