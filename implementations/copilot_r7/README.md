
# rule-core-open

`rule-core-open` is the open implementation export of the deterministic conversational quantity-memory workspace originally developed in `dsl_llm_copilot_gpt6_luna_r7`.

The central implementation is `rule_core.py`, a standard-library-only Python module implementing a deterministic dialogue/session engine for quantity facts, references, comparisons, part-whole relations, change sequences, premise-conflict handling, semantic boundary reporting, and conservative non-answering when evidence is insufficient.

## What is included

- `rule_core.py` — main deterministic conversation and semantic engine;
- `evidence_stream.py` — JSONL shard/evidence writing and verification utilities;
- `r31_observability.py` — observability helpers;
- `r34_continuous_replay.py` — continuous-stream replay harness implementation;
- `r34_authored_surface_stream.json` — locally authored public regression input stream used by tests;
- `tests/` — curated self-contained regression tests;
- `examples/basic_usage.py` — minimal usage example;
- `docs/` — architecture, verification, and export-boundary notes.

## What is intentionally not included

This export is implementation-only. It does **not** include:

- hidden, holdout, or evaluation corpora;
- season firing orders, construction orders, adjudication records, private seals, or replay evidence;
- generated evidence output, caches, logs, temporary files, or virtual environments;
- historical probe/harness files that existed only to evaluate private corpora.

`r34_continuous_replay.py` is included because the replay machinery is implementation. The private r33 corpus referenced by the original season harness is deliberately absent. Tests exercise the replay machinery through the public authored stream and synthetic temporary inputs.

## Requirements

- Python 3.10 or newer
- No required third-party runtime dependencies

## Quick start

From this directory (`implementations/copilot_r7/`):

```powershell
python -m unittest discover -s tests -v
python examples\basic_usage.py
python -m compileall -q .
```

On Unix-like shells:

```bash
python -m unittest discover -s tests -v
python examples/basic_usage.py
python -m compileall -q .
```

## Minimal usage

```python
from rule_core import ConversationSession

session = ConversationSession()
session.process("请登记：甲井的长度读数是7厘米")
response = session.process("请报告甲井的长度")
print(response.outcome.value)
print(response.message)
print(session.last_trace)
```

## Design boundary

The engine is intentionally conservative. It distinguishes at least these broad outcomes:

- answered with traceable source turns;
- missing or insufficient information;
- unresolved or ambiguous semantic structure;
- refused/declined comparisons or calculations outside supported boundaries;
- contradiction/premise reporting rather than silent fabrication.

The implementation is deterministic. It does not call external models or services. Semantic routes and traces are explicit diagnostic outputs, not hidden state.

See `docs/export-boundary.md` for provenance and exclusions, and `docs/verification.md` for smoke verification commands.
