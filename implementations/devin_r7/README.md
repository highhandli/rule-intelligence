
# ruleintel-open

`ruleintel-open` is the open implementation export of the deterministic rule-intelligence workspace originally developed in `dsl_llm_devin_swe2.1_high_r7`.

The repository contains a pure-Python, standard-library-only implementation of a clean-room rule intelligence system: a constrained rule DSL, delegation tree, control plane, conversational memory, cross-session inheritance, learning/crystallization gates, semantic induction utilities, premise-truth reporting, streaming evidence writers, and boundary-oriented test suites.

## What is included

- `src/ruleintel/` — implementation package.
- `tests/` — regression and contract tests that do not require private season corpora.
- `examples/` — runnable examples plus parameterized harness implementations used by tests.
- `docs/` — architecture and export-boundary documentation.

## What is intentionally not included

This export is implementation-only. It does **not** include:

- hidden, holdout, or evaluation corpora;
- season firing orders, construction orders, adjudication records, private seals, or replay evidence;
- logs, caches, virtual environments, or generated evidence directories;
- third-party input books or other copyright-sensitive source material.

Some example harnesses are parameterized implementations that know how to process an external corpus if one is supplied in the expected format. The corpus files themselves are not part of this repository, and the fire-gated examples correctly refuse to run when required inputs are absent.

## Requirements

- Python 3.10 or newer
- No required third-party runtime dependencies

## Quick start

From this directory (`implementations/devin_r7/`):

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
python examples\demo.py
python -m ruleintel.cli --trace
```

On Unix-like shells:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python examples/demo.py
PYTHONPATH=src python -m ruleintel.cli --trace
```

`examples/demo.py` writes `evidence/demo_results.json` when run. That output directory is generated local evidence and is not part of the source export.

## Minimal usage

```python
from ruleintel.system import RuleIntelligenceSystem

system = RuleIntelligenceSystem()
response = system.ask("质量2kg，加速度10m/s²，求合力")
print(response.status.value)
print(response.render())
print(response.trace)
```

## Repository layout

```text
src/ruleintel/       implementation package
tests/               unittest regression suite
examples/            examples and parameterized harness implementations
docs/architecture.md original architecture notes
docs/export-boundary.md
docs/verification.md
```

## Important boundary

The system is deterministic and conservative by design. It separates direct answers, missing-slot requests, unresolved states, refusals, shadow observations, generated proposals, and approved rules. Generated hypotheses do not become active merely because a cluster is frequent; activation requires the crystallization/review path represented in the implementation and tests.

See `docs/export-boundary.md` for the exact provenance and exclusion policy of this open export.
