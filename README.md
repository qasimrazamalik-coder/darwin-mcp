# DARWIN
Compare paired baseline and candidate timings without accepting commands, running benchmarks, or modifying source. This initial OMEGA FORGE tool consumes one bounded, local JSON report and prints one machine-readable verdict.

## Try it
```sh
python -m darwin_compare examples/synthetic.json
python -m unittest discover -s tests -v
```
The example is **synthetic**, not measured product performance. Timings are integer nanoseconds; lower is better. Each trial row pairs the same workload and records whether baseline or candidate ran first.

## Evidence and decisions
Declare SHA-256 fingerprints for workload, environment/protocol and equivalent output. Different declarations block comparison; matching declarations aren't independently authenticated. A result is not publishable as reproducible without the underlying manifests and trial logs.

After validating inputs, DARWIN reports the median paired candidate/baseline ratio. The default practical threshold is ±5%. With at least eight pairs and both run orders represented by at least floor(n/3) trials each, an exact binomial sign test asks whether more than half the pairs exceed either directional threshold. Each direction uses alpha .025 (two-direction Bonferroni); thresholds apply before rounding and ties do not support either claim. This assumes sufficiently independent paired trials; balance is a guardrail, not stratified adjustment or proof of randomization. No causal, cross-host or multiple-experiment claim is made.

| Verdict | Exit |
| --- | --- |
| IMPROVEMENT | 0 |
| REGRESSION | 1 |
| Invalid input | 2 |
| BLOCKED: mismatched declared evidence | 3 |
| INCONCLUSIVE | 4 |

## Limits
Python 3.10+; no runtime dependencies. Tested on Linux/Python 3.12. Not a benchmark runner, sandbox, source-analysis tool, or deployment promotion gate. No MCP or package-index upload yet. Review report contents before sharing.
