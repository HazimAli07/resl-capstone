# Verification and reproduction

## Software checks

The complete local suite passed 258 tests without skips on December 12, 2026, with installed model/demo dependencies and an explicit Node executable. The latest repository-review run took 3.455 seconds. This is a software check, separate from measured mortgage performance.

Use Python 3.12 and Node.js for a full source-only check:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-model.txt -r requirements-demo.txt
python -m unittest discover -s tests -v
```

If Node is not on PATH, set `RESL_NODE` to its executable. Some model/browser tests can skip without optional dependencies; a core-only pass is not the complete check. Controlled fixtures do not require Freddie Mac records.

Coverage includes source-width/code failures, duplicate keys/joins, target endpoints, payoff/gap/unknown outcomes, modification clocks, training-only preprocessing, matched cohorts, cutoff ties, freeze integrity, rule boundaries and JavaScript inference.

## Measured research evidence

The November 27 experiment used permitted real samples. The [protocol](research_protocol_2026-11-27.md), [freeze](research_freeze_2026-11-27.md), [source/evaluation review](research_review_2026-11-27.md) and [public aggregate study](https://hazimali07.github.io/resl-capstone/study.json) describe evidence separate from fixture tests.

- Python/browser parity covered 49,960 normalized applications with maximum absolute prediction difference 2.22e-16. This is calculation agreement.
- Predictive metrics use 44,882 observed test outcomes, including 884 events. AUC is 0.7518; Brier is 0.02695. Calibration failed to transfer.
- Frozen model SHA-256: `b74a9a6002fc67cece93f19b5b9ccc0897c06ffb7e4a48944608e6eb815bef2c`.
- The rule-boundary correction is a disclosed post-test erratum. Original evidence is retained; learned validation results, model identity and primary test metrics reproduced unchanged.

The test has been consumed. Do not reuse it as untouched evaluation after changing the model, calibration or selection policy.

## GitHub checks

Verified November 27 application release:

- [Model/browser checks](https://github.com/HazimAli07/resl-capstone/actions/runs/46088688899)
- [Data checks](https://github.com/HazimAli07/resl-capstone/actions/runs/46088688896)
- [Pages deployment](https://github.com/HazimAli07/resl-capstone/actions/runs/46088794766)

Read newer status from [Actions](https://github.com/HazimAli07/resl-capstone/actions), rather than inferring it from local results. The source workflow uses public metadata and invented archives. Its intentionally unaccepted **example** review must block training. That guard does not say the separately accepted November 27 private study remains unaccepted. Public CI does not read or fit licensed loan rows.

## Application and rebuilding

The [hosted app](https://hazimali07.github.io/resl-capstone/) is the reviewer entry point. Recorded November 27 checks covered valid presets, missing credit, invalid fields, phone navigation, motion controls and the Canvas fallback. A December 12 landing-page read succeeded, but a later workspace click timed out in browser control; that attempt did not establish a fresh calculation smoke test.

Rebuilding the research bundle requires matching private model/cohort evidence:

```sh
python -m resl.build_research_site \
  --model-dir models/d3_2026-11-27 \
  --cohort-dir data/processed/d3_2026-11-27 \
  --out agent_work/research-site \
  --offline-out agent_work/RESL_Offline.html
```

The builder selects explicit public files and verifies model/test identity. Preserve the deployed `presentation/` directory when updating the app. The self-contained backup is package/syntax checked. Direct offline-file execution and a timed group rehearsal remain manual checks on the presentation computer.

The earlier standard-library synthetic checker remains available:

```sh
python -m resl.check_data --origination data/synthetic/origination.csv --performance data/synthetic/performance.csv --synthetic --train-before 2018-01-01 --test-from 2019-01-01 --out results/synthetic-check.json
```

These six invented loans and arbitrary dates test software. They are not the accepted mortgage partitions or real predictive results.
