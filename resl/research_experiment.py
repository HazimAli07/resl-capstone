"""Fixed-grid real-data experiment, validation freeze and one sealed final test."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, log_loss,
                             roc_auc_score, roc_curve, precision_recall_curve)

from .data_checks import FEATURES
from .hazim_bundle import export_forest, FORMAT as FOREST_FORMAT
from .hazim_contract import VERSION, canonical_hash, check_review, validate_partition, validate_application
from .hazim_training import _csv_rows
from .mannan_preprocessing import TrainPreprocessor, NUMERIC
from .research_cohort import frozen_model_record
from .research_model import FORMAT, ResearchModel

SEED = 42


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_rows(path):
    rows = _csv_rows(path)
    for row in rows:
        row.update(validate_application({f: row[f] for f in FEATURES}))
    return rows


def fit_calibration(y, raw):
    y, x = np.asarray(y), logit(np.clip(raw, 1e-12, 1-1e-12))
    if set(y) != {0, 1}:
        raise ValueError('Calibration requires observed examples of both classes')
    def objective(ab):
        z = ab[0]*x + ab[1]
        residual = expit(z)-y
        return float(np.mean(np.logaddexp(0, z)-y*z)), np.array([np.mean(residual*x), np.mean(residual)])
    result = minimize(objective, [1., 0.], jac=True, method='L-BFGS-B',
                      bounds=[(0., 100.), (-50., 50.)], options={'ftol': 1e-13, 'gtol': 1e-9})
    if not result.success:
        raise ValueError('Calibration optimization did not converge')
    return {'method': 'sigmoid_on_logit', 'slope': float(result.x[0]), 'intercept': float(result.x[1])}


def calibrated(raw, calibration):
    return expit(calibration['slope']*logit(np.clip(raw, 1e-12, 1-1e-12))+calibration['intercept'])


def metrics(y, p, cutoff=None):
    y, p = np.asarray(y, dtype=int), np.asarray(p, dtype=float)
    if not len(y) or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError('Metrics require finite probabilities and a nonempty cohort')
    both = len(set(y)) == 2
    result = dict(n=len(y), positives=int(y.sum()), prevalence=float(y.mean()),
                  roc_auc=float(roc_auc_score(y, p)) if both else None,
                  average_precision=float(average_precision_score(y, p)) if y.sum() else None,
                  brier=float(brier_score_loss(y, p)),
                  log_loss=float(log_loss(y, np.clip(p, 1e-12, 1-1e-12), labels=[0, 1])),
                  mean_probability=float(p.mean()))
    bins = []
    for indices in np.array_split(np.argsort(p, kind='stable'), min(10, len(y))):
        bins.append(dict(n=len(indices), mean_probability=float(p[indices].mean()),
                         observed_rate=float(y[indices].mean())))
    result['calibration_deciles'] = bins
    if cutoff is not None:
        flagged = p >= cutoff
        tp, fp = int(y[flagged].sum()), int(flagged.sum()-y[flagged].sum())
        fn, tn = int(y[~flagged].sum()), int((~flagged).sum()-y[~flagged].sum())
        result['frozen_cutoff'] = dict(cutoff=float(cutoff), flagged=int(flagged.sum()),
            review_fraction=float(flagged.mean()), true_positive=tp, false_positive=fp,
            false_negative=fn, true_negative=tn, precision=tp/(tp+fp) if tp+fp else None,
            recall=tp/(tp+fn) if tp+fn else None,
            accuracy=(tp+tn)/len(y), specificity=tn/(tn+fp) if tn+fp else None)
    return result


def capacity_cutoff(p, fraction=.1):
    p = np.asarray(p)
    # Include ties at the boundary; measured capacity may exceed the target.
    return float(np.sort(p)[-max(1, math.ceil(len(p)*fraction))])


def rule_probability(rows):
    eligible = np.array([all(row[f] is not None for f in ('credit_score', 'dti', 'ltv')) for row in rows])
    values = []
    for row in rows:
        if not all(row[f] is not None for f in ('credit_score', 'dti', 'ltv')):
            values.append(np.nan)
            continue
        # Inclusive boundaries match the documented original rule ranking.
        score = ((2 if row['credit_score'] <= 620 else 1 if row['credit_score'] <= 680 else 0)
                 +(2 if row['dti'] >= 43 else 1 if row['dti'] >= 36 else 0)
                 +(2 if row['ltv'] >= 90 else 1 if row['ltv'] >= 80 else 0))
        values.append((score+.5)/7)  # Monotone mapping for fitting sigmoid; not a claimed probability.
    return np.array(values), eligible


def checked_inputs(train_path, validation_path, review_path, access_path):
    review, access = (json.loads(Path(p).read_text()) for p in (review_path, access_path))
    check_review(review, access, synthetic=False)
    for name, path in [('train', train_path), ('validation', validation_path)]:
        if review.get(name+'_csv_sha256') != sha(path):
            raise ValueError('Input file differs from the accepted source review')
    train, validation = load_rows(train_path), load_rows(validation_path)
    if len(train) > 100_000 or len(validation) > 100_000:
        raise ValueError('CPU row budget exceeded')
    if validate_partition(train, 'train', review) & validate_partition(validation, 'validation', review):
        raise ValueError('Overlapping train and validation loan IDs')
    return train, validation, review


def checked_test_inputs(data_dir, frozen_path):
    """Verify prepared files and disjoint IDs after the unused-freeze gate."""
    freeze = frozen_model_record(frozen_path)
    data_dir = Path(data_dir)
    quality = json.loads((data_dir/'test_quality.json').read_text())
    if (quality.get('partition') != 'test' or quality.get('vintage_year') != 2022
            or quality.get('label_cutoff') != freeze.get('test_cutoff')
            or sha(data_dir/'test.csv') != quality.get('csv_sha256')):
        raise ValueError('Final-test file differs from its prepared-source evidence')
    seen = set()
    for split in ('train', 'validation'):
        path = data_dir/f'{split}.csv'
        if sha(path) != freeze.get(split+'_csv_sha256'):
            raise ValueError('Training or validation file differs from the frozen study')
        rows = load_rows(path)
        ids = {row['loan_id'] for row in rows}
        if len(ids) != len(rows) or seen & ids or canonical_hash(sorted(ids)) != freeze.get(split+'_ids_sha256'):
            raise ValueError('Frozen development identifiers changed or overlap')
        seen.update(ids)
    rows = load_rows(data_dir/'test.csv')
    if seen & {row['loan_id'] for row in rows}:
        raise ValueError('Final-test loans overlap the development cohorts')
    return rows


def select_and_freeze(train, validation, review, out):
    out = Path(out)
    if (out/'frozen_selection.json').exists():
        raise ValueError('An immutable model selection already exists; use a new experiment directory')
    observed_train = [r for r in train if r['target'] is not None]
    observed_val = [r for r in validation if r['target'] is not None]
    cal_rows = [r for r in observed_val if r['origination_date'] < '2019-07-01']
    sel_rows = [r for r in observed_val if r['origination_date'] >= '2019-07-01']
    for group in (observed_train, cal_rows, sel_rows):
        if {r['target'] for r in group} != {0, 1}:
            raise ValueError('Train, calibration and selection each need both observed classes')
    prep = TrainPreprocessor().fit(observed_train)
    x_train, x_cal, x_sel = [np.asarray(prep.transform(rows)) for rows in (observed_train, cal_rows, sel_rows)]
    yt, yc, ys = [np.array([r['target'] for r in rows]) for rows in (observed_train, cal_rows, sel_rows)]
    grid = {f'logistic-C-{c:g}': LogisticRegression(C=c, penalty='l2', solver='lbfgs', max_iter=2000, random_state=SEED)
            for c in (.1, 1., 10.)}
    grid.update({f'forest-depth-{depth}-{weight or "unweighted"}': RandomForestClassifier(
        n_estimators=128, max_depth=depth, min_samples_leaf=100, random_state=SEED,
        n_jobs=1, max_features='sqrt', class_weight=weight)
        for depth in (4, 8) for weight in (None, 'balanced_subsample')})
    evaluations, calibrations, probabilities, private_predictions = {}, {}, {}, []
    rule_cal, cal_matched = rule_probability(cal_rows)
    rule_sel, sel_matched = rule_probability(sel_rows)
    for name, model in grid.items():
        print('Fitting fixed candidate:', name, flush=True)
        model.fit(x_train, yt)
        if hasattr(model, 'n_iter_') and int(max(model.n_iter_)) >= model.max_iter:
            raise ValueError('Logistic candidate reached its iteration limit')
        raw_cal, raw_sel = model.predict_proba(x_cal)[:, 1], model.predict_proba(x_sel)[:, 1]
        calibration = fit_calibration(yc, raw_cal)
        p = calibrated(raw_sel, calibration)
        cutoff = capacity_cutoff(p)
        calibrations[name], probabilities[name] = calibration, p
        for role, rows, raw in [('calibration', cal_rows, raw_cal), ('selection', sel_rows, raw_sel)]:
            adjusted = calibrated(raw, calibration)
            private_predictions.extend(dict(model=name, role=role, loan_id=r['loan_id'],
                target=r['target'], raw_probability=float(v), probability=float(q))
                for r, v, q in zip(rows, raw, adjusted))
        evaluations[name] = dict(calibration=calibration, raw=metrics(ys, raw_sel),
            calibrated=metrics(ys, p, cutoff), matched_rule_cohort=metrics(ys[sel_matched], p[sel_matched], cutoff))
    rule_calibration = fit_calibration(yc[cal_matched], rule_cal[cal_matched])
    rule_p = calibrated(rule_sel[sel_matched], rule_calibration)
    rule_metrics = metrics(ys[sel_matched], rule_p, capacity_cutoff(rule_p))
    private_predictions.extend(dict(model='documented-inclusive-rule', role='selection',
        loan_id=r['loan_id'], target=r['target'], probability=float(p))
        for r, p in zip([r for r, keep in zip(sel_rows, sel_matched) if keep], rule_p))
    prevalence = float(yt.mean())
    selected = min(grid, key=lambda n: (evaluations[n]['calibrated']['brier'], n))
    model, calibration = grid[selected], calibrations[selected]
    cutoff = capacity_cutoff(probabilities[selected])
    metadata = prep.metadata()
    if isinstance(model, LogisticRegression):
        family = 'logistic_regression'
        estimator = dict(coefficients=model.coef_[0].tolist(), intercept=float(model.intercept_[0]))
    else:
        family = 'random_forest'
        estimator = dict(format=FOREST_FORMAT, contract=VERSION, features=list(FEATURES),
                         synthetic=False, bands=None, preprocessing=metadata, trees=export_forest(model))
    payload = dict(format=FORMAT, purpose='noncommercial_academic_research', synthetic=False,
        features=list(FEATURES), family=family, model_name=selected, preprocessing=metadata,
        estimator=estimator, calibration=calibration, review_cutoff=cutoff,
        training_ranges={f: [min(r[f] for r in observed_train if r[f] is not None),
                             max(r[f] for r in observed_train if r[f] is not None)] for f in NUMERIC},
        target='Serious payment problem in 24 scheduled payment months',
        study='Freddie Mac 2016 train / 2019 validation / sealed 2022 test',
        population='Observed-outcome conditional cohort; early payoff and incomplete follow-up censored',
        release=review['release'], protocol='docs/research_protocol_2026-11-27.md')
    portable = ResearchModel(payload)
    portable_p = np.array([portable.predict({f: r[f] for f in FEATURES})['probability'] for r in sel_rows])
    parity_error = float(np.max(np.abs(portable_p-probabilities[selected])))
    if parity_error > 1e-12:
        raise ValueError('Portable model differs from sklearn')
    versions = {p: importlib.metadata.version(p) for p in ('scikit-learn', 'numpy', 'scipy')}
    report = dict(format='resl-real-study-results-v1', synthetic=False,
        source_review_sha256=canonical_hash(review), python=platform.python_version(), versions=versions,
        train_count=len(observed_train), calibration_count=len(cal_rows), selection_count=len(sel_rows),
        train_positives=int(yt.sum()), calibration_positives=int(yc.sum()), selection_positives=int(ys.sum()),
        validation_matched_rule_count=int(sel_matched.sum()), candidates=evaluations,
        rule_baseline=dict(calibration=rule_calibration, selection=rule_metrics, formulation='Fixed FICO 620/680; DTI 36/43; LTV 80/90; equal-weight points'),
        train_prevalence_benchmark=metrics(ys, np.full(len(ys), prevalence)),
        calibration_prevalence_benchmark=metrics(ys, np.full(len(ys), float(yc.mean()))),
        selected_model=selected, selection_metric='calibrated validation-selection Brier ascending, name tie-break',
        final_test_used=False, portable_parity_max_error=parity_error,
        portable_parity_rows=len(sel_rows), target_capacity=.1,
        selection_loan_ids_sha256=canonical_hash(sorted(r['loan_id'] for r in sel_rows)))
    out.mkdir(parents=True, exist_ok=True)
    save_json(out/'model.json', payload)
    save_json(out/'selection_results.json', report)
    save_json(out/'private_candidate_predictions.json', private_predictions)
    # Loan-level predictions and IDs stay in ignored storage, never the public app.
    save_json(out/'private_validation_predictions.json', [dict(loan_id=r['loan_id'], target=r['target'], probability=float(p))
                                                        for r, p in zip(sel_rows, portable_p)])
    freeze = dict(frozen=True, final_test_used=False, frozen_at_utc=datetime.now(timezone.utc).isoformat(),
        model_artifact=str((out/'model.json').resolve()), model_file_sha256=sha(out/'model.json'),
        selection_results_sha256=sha(out/'selection_results.json'), model_name=selected,
        protocol_commit='d672f4778815021e1a9238102c368dc26c0f00d1',
        train_ids_sha256=canonical_hash(sorted(r['loan_id'] for r in train)),
        validation_ids_sha256=canonical_hash(sorted(r['loan_id'] for r in validation)),
        train_csv_sha256=review['train_csv_sha256'], validation_csv_sha256=review['validation_csv_sha256'],
        calibration=calibration, review_cutoff=cutoff, test_vintage=2022, test_cutoff='2026-06-30')
    save_json(out/'frozen_selection.json', freeze)
    print(json.dumps({k: report[k] for k in ('selected_model','train_count','calibration_count','selection_count','final_test_used','portable_parity_max_error')}, indent=2))
    return report


def bootstrap_intervals(y, p, repeats=1000):
    rng, scores = np.random.default_rng(SEED), {'roc_auc': [], 'average_precision': [], 'brier': []}
    y, p = np.asarray(y), np.asarray(p)
    for _ in range(repeats):
        indices = rng.integers(0, len(y), len(y))
        yy, pp = y[indices], p[indices]
        if len(set(yy)) != 2:
            continue
        scores['roc_auc'].append(float(roc_auc_score(yy, pp)))
        scores['average_precision'].append(float(average_precision_score(yy, pp)))
        scores['brier'].append(float(brier_score_loss(yy, pp)))
    return {'method': 'loan bootstrap, percentile 95%, seed 42; conditional on frozen model and observed cohort',
            'requested_replicates': repeats, 'valid_replicates': len(scores['brier']),
            'intervals': {k: np.quantile(v, [.025, .975]).tolist() if v else None for k, v in scores.items()}}


def evaluate_test(test, frozen_path, out):
    freeze = frozen_model_record(frozen_path)
    model = ResearchModel.load(freeze['model_artifact'])
    out = Path(out)
    if (out/'final_test_results.json').exists():
        raise ValueError('Final test already evaluated; do not overwrite or retune')
    if (len(test) > 100_000 or len({r['loan_id'] for r in test}) != len(test)
            or any(r['split'] != 'test' or r['vintage_year'] != '2022' for r in test)):
        raise ValueError('Unexpected final-test cohort')
    rows = [r for r in test if r['target'] is not None]
    if {r['target'] for r in rows} != {0, 1}:
        raise ValueError('Both observed final-test classes required')
    from datetime import date
    for r in rows:
        if not date.fromisoformat(r['origination_date']) <= date.fromisoformat(r['label_available_on']) <= date(2026, 6, 30):
            raise ValueError('Final-test label timing invalid')
    y = np.array([r['target'] for r in rows])
    p = np.array([model.predict({f: r[f] for f in FEATURES})['probability'] for r in rows])
    cutoff = freeze['review_cutoff']
    selection = json.loads((out/'selection_results.json').read_text())
    if sha(out/'selection_results.json') != freeze['selection_results_sha256']:
        raise ValueError('Selection record changed after freeze')
    rule, matched = rule_probability(rows)
    rule_p = calibrated(rule[matched], selection['rule_baseline']['calibration'])
    report = dict(evaluated_at_utc=datetime.now(timezone.utc).isoformat(), frozen_at_utc=freeze['frozen_at_utc'],
        model_name=freeze['model_name'], model_file_sha256=freeze['model_file_sha256'],
        final_test_used=True, model_retuned_after_test=False, final_test=metrics(y, p, cutoff),
        matched_rule_cohort=dict(model=metrics(y[matched], p[matched], cutoff),
                                 rule=metrics(y[matched], rule_p, selection['rule_baseline']['selection']['frozen_cutoff']['cutoff'])),
        train_prevalence_benchmark=metrics(y, np.full(len(y), selection['train_prevalence_benchmark']['mean_probability'])),
        uncertainty=bootstrap_intervals(y, p),
        subgroups={field: {value: metrics(y[mask], p[mask], cutoff)
                          for value in sorted({r[field] for r in rows if r[field] is not None})
                          if (mask := np.array([r[field] == value for r in rows])).sum() >= 200}
                   for field in ('occupancy', 'loan_purpose')},
        fairness_limit='No protected-attribute fairness test. Occupancy/purpose checks are descriptive and may be confounded.',
        population_limit=model.payload['population'])
    fpr, tpr, _ = roc_curve(y, p)
    precision, recall, _ = precision_recall_curve(y, p)
    # Sample curve coordinates; these are aggregate plot points, never loan predictions.
    idx_roc = np.unique(np.linspace(0, len(fpr)-1, min(150, len(fpr))).astype(int))
    idx_pr = np.unique(np.linspace(0, len(precision)-1, min(150, len(precision))).astype(int))
    report['curves'] = dict(roc=[[float(fpr[i]), float(tpr[i])] for i in idx_roc],
                           precision_recall=[[float(recall[i]), float(precision[i])] for i in idx_pr])
    save_json(out/'final_test_results.json', report)
    save_json(out/'private_test_predictions.json', [dict(loan_id=r['loan_id'], target=r['target'], probability=float(v))
                                                 for r, v in zip(rows, p)])
    freeze['final_test_used'], freeze['test_results_sha256'] = True, sha(out/'final_test_results.json')
    save_json(frozen_path, freeze)
    print(json.dumps(report['final_test'], indent=2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['select', 'test'])
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--review', type=Path)
    parser.add_argument('--access-record', type=Path, default=Path('docs/data_access.json'))
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if not args.out.resolve().is_relative_to(root/'models') or not args.data.resolve().is_relative_to(root/'data/processed'):
        parser.error('Loan-level outputs and models must remain in ignored private storage')
    if args.stage == 'select':
        if args.review is None:
            parser.error('Accepted source review required')
        train, validation, review = checked_inputs(args.data/'train.csv', args.data/'validation.csv', args.review, args.access_record)
        select_and_freeze(train, validation, review, args.out)
    else:
        evaluate_test(checked_test_inputs(args.data,args.out/'frozen_selection.json'),
                      args.out/'frozen_selection.json',args.out)


if __name__ == '__main__':
    main()
