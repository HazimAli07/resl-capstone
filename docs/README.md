# RESL research documentation

The deployed model estimates serious payment problems over a mortgage’s first 24 scheduled payment months. The study follows three separate Freddie Mac vintages through development and evaluation.

[Explore the application](https://hazimali07.github.io/resl-capstone/) · [Follow the worked examples](mini_demo_walkthrough.md) · [View the presentation](https://hazimali07.github.io/resl-capstone/presentation/)

## Follow a mortgage through the study

| Stage | Evidence | What to check |
| --- | --- | --- |
| Source | [Archive verification](freddie_source_workflow.md) | Release, sample files, integrity checks and access boundaries |
| Input | [Nine origination fields](data_contract.md) | Units, missing values and the date convention |
| Outcome | [Label policy](label_policy.md) | Event codes, exclusions and complete follow-up |
| Design | [Evaluation protocol](research_protocol_2026-11-27.md) | The target, time splits and candidate models specified before fitting |
| Selection | [Model freeze](research_freeze_2026-11-27.md) | Validation scores, calibration coefficients, cutoff and model fingerprint recorded before testing |
| Evaluation | [Final study review](research_review_2026-11-27.md) | Cohort counts, subgroup errors, limitations and the rule correction |
| Deployment | [Browser implementation](../resl/research_web/README.md) | Local inference, model verification, accessibility and rendering |
| Reproduction | [Test instructions](verification.md) | Public software checks and the inputs required for a full rebuild |

The protocol and model freeze record decisions at specific points in time. The final review reports what happened on the independent test.

## Development history

The dated planning notes in this directory describe earlier stages of work. The links above document the deployed model. The team used AI assistance for implementation, tests and documentation. Git retains the original author and revision history.
