
# Export boundary

This directory is a curated open-source export of implementation code from the private workspace `dsl_llm_copilot_gpt6_luna_r7`.

## Included

- current implementation modules;
- public authored regression input stream;
- self-contained tests that exercise core semantics and replay/evidence utilities;
- documentation and a minimal usage example.

## Excluded

- private/hidden evaluation corpora and their derivatives;
- season adjudication materials, private seals, firing orders, construction orders, and generated replay evidence;
- historical probe scripts whose only purpose was private-corpus evaluation;
- logs, caches, temporary outputs, and virtual environments.

## Test curation

`tests/test_rule_core.py` is a curated extraction of the original regression file. Test classes that depended on missing private corpora, historical evidence files, or legacy season harness modules were not exported. The retained classes are self-contained and exercise the implementation directly.

No correctness claim about hidden season corpora is made by this repository.
