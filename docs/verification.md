# Verification and reproduction

## Run the test suite

Use Python 3.12 and Node.js. Run these commands from the repository root in a POSIX shell.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-model.txt -r requirements-demo.txt
python -m unittest discover -s tests -v
```

Set `RESL_NODE` to the Node executable if it is outside your PATH. Check the final summary for skipped tests. Optional model and browser checks require the dependencies above. Public checks use controlled fixtures and can run without licensed data.

The tests cover source formats, duplicate keys, payment-window boundaries, censoring, training-only preprocessing, cutoff ties, frozen model identity, input validation and agreement between Python and JavaScript.

[GitHub Actions](https://github.com/HazimAli07/resl-capstone/actions) records each automated run. The source workflow uses an intentionally incomplete review fixture and checks that it blocks training. This is a guard against accidental use of unreviewed inputs.

## Inspect the deployed research model

| Check | Evidence |
| --- | --- |
| Model identity | Compare the SHA-256 of [model.json](https://hazimali07.github.io/resl-capstone/model.json) with the [manifest](https://hazimali07.github.io/resl-capstone/manifest.json) and the [pre-test freeze](research_freeze_2026-11-27.md). |
| Scoring agreement | Python and JavaScript scores differed by at most 2.22 × 10⁻¹⁶ across 49,960 normalized inputs. |
| Prediction quality | The [aggregate results](https://hazimali07.github.io/resl-capstone/study.json) evaluate 44,882 loans with observed outcomes. They include 884 events. |
| Baseline correction | The [audit](research_review_2026-11-27.md) explains the inclusive rule boundaries corrected after testing. The selected estimator and primary test results reproduced unchanged. |

A matching implementation can still produce poorly calibrated estimates. Any revised model or review policy requires a new validation plan and another independent evaluation cohort.

## Rebuild the research application

This step requires the matching private experiment outputs and cohort evidence. The public repository alone supports software checks. To explore the saved estimator without private data, [open the application](https://hazimali07.github.io/resl-capstone/).

```sh
python -m resl.build_research_site \
  --model-dir models/d3_2026-11-27 \
  --cohort-dir data/processed/d3_2026-11-27 \
  --out results/research-site \
  --offline-out results/RESL_Offline.html
```

The builder verifies model identity against the test evidence and exports an explicit set of public assets. The interactive presentation lives separately under `presentation/` on the publishing branch.
