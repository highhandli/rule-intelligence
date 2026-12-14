
# Export boundary

This directory is a curated open-source export of the implementation originally developed in the private workspace `dsl_llm_devin_swe2.1_high_r7`.

## Included

- the `ruleintel` Python package;
- unit/regression tests;
- a small set of examples and parameterized harness implementations;
- architecture/design documentation.

## Excluded

- private or hidden evaluation corpora;
- season evidence, adjudication products, private seals, freeze manifests, firing orders, and construction orders;
- generated checkpoints, oracle matrices, replay rows, logs, caches, and virtual environments;
- copyright-sensitive book input material.

## Test curation

The historical corpus-dependent test modules `test_r8_seed_and_corpus_digestion.py`, `test_r9_semantic_induction.py`, `test_r10_hypothesis_induction.py`, and `test_r11_semantic_identity.py` were not exported because their fixtures are seed/holdout corpora outside the implementation-only boundary. The remaining suite is self-contained.

## Consequences

1. Tests are self-contained and should run without private corpora.
2. Harness examples may mention corpus filenames because they are parameterized runners, but absence of those files is expected.
3. Fire-gated runner examples must refuse to run without the corresponding authorization document. That refusal is part of the tested behavior, not a defect.
4. No correctness claim about any hidden season corpus is made by this repository.
