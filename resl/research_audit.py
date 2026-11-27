"""Post-test audit: reproduce validation and correct only rule-boundary errors.

Never overwrite the original freeze or final-test record, and never retune the
selected model. The documented inclusive baseline was implemented exclusively
in the first run; its corrected comparison is explicitly a post-test erratum.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np

from .data_checks import FEATURES
from .research_experiment import (calibrated, load_rows, metrics, rule_probability,
                                 save_json, sha)
from .research_model import ResearchModel


def audit(study_dir, data_dir):
    study_dir, data_dir = Path(study_dir), Path(data_dir)
    original = json.loads((study_dir/'selection_results.json').read_text())
    final = json.loads((study_dir/'final_test_results.json').read_text())
    freeze = json.loads((study_dir/'frozen_selection.json').read_text())
    reproduction = study_dir/'validation_reproduction'
    rerun = json.loads((reproduction/'selection_results.json').read_text())
    if (sha(study_dir/'model.json') != freeze['model_file_sha256']
            or sha(reproduction/'model.json') != freeze['model_file_sha256']
            or sha(study_dir/'selection_results.json') != freeze['selection_results_sha256']
            or sha(study_dir/'final_test_results.json') != freeze['test_results_sha256']
            or freeze['final_test_used'] is not True
            or original['source_review_sha256'] != rerun['source_review_sha256']):
        raise ValueError('Frozen primary model or original evidence differs')
    for name, candidate in original['candidates'].items():
        for key in ('brier','roc_auc','average_precision','mean_probability'):
            if abs(candidate['calibrated'][key]-rerun['candidates'][name]['calibrated'][key]) > 1e-12:
                raise ValueError('A learned-model validation result changed')
    quality = json.loads((data_dir/'test_quality.json').read_text())
    if sha(data_dir/'test.csv') != quality['csv_sha256']:
        raise ValueError('Prepared final-test rows differ')
    rows = [r for r in load_rows(data_dir/'test.csv') if r['target'] is not None]
    y = np.array([r['target'] for r in rows])
    model = ResearchModel.load(study_dir/'model.json')
    p = np.array([model.predict({f:r[f] for f in FEATURES})['probability'] for r in rows])
    primary = metrics(y,p,freeze['review_cutoff'])
    if primary != final['final_test']:
        raise ValueError('Primary held-out metrics changed during the audit')
    raw, matched = rule_probability(rows)
    corrected = rerun['rule_baseline']
    rule_p = calibrated(raw[matched],corrected['calibration'])
    report = dict(format='resl-rule-boundary-erratum-v1',
        recorded_at_utc=datetime.now(timezone.utc).isoformat(),
        issue='First run used exclusive rule thresholds; documented baseline uses inclusive thresholds',
        corrected_boundaries='FICO <=620/680; DTI >=36/43; LTV >=80/90; one point per crossed boundary',
        post_test_correction=True, primary_model_retuned=False, primary_metrics_unchanged=True,
        all_learned_validation_results_reproduced=True,
        model_file_sha256=freeze['model_file_sha256'],
        original_selection_results_sha256=freeze['selection_results_sha256'],
        original_final_test_results_sha256=freeze['test_results_sha256'],
        corrected_validation_rule=corrected,
        corrected_test_rule=metrics(y[matched],rule_p,corrected['selection']['frozen_cutoff']['cutoff']),
        limitation='Correction of the fixed documented baseline after the test, not a fresh untouched-test claim. Original records are retained. No model, model calibration or model cutoff changed.')
    save_json(study_dir/'rule_baseline_correction.json',report)
    print(json.dumps({key:report[key] for key in ('primary_metrics_unchanged','all_learned_validation_results_reproduced','post_test_correction','model_file_sha256')},indent=2))
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir',type=Path,required=True)
    parser.add_argument('--data-dir',type=Path,required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    if not args.study_dir.resolve().is_relative_to(root/'models') or not args.data_dir.resolve().is_relative_to(root/'data/processed'):
        parser.error('Audit inputs and outputs must remain in private ignored storage')
    audit(args.study_dir,args.data_dir)


if __name__=='__main__':main()
