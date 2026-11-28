import copy
import json
from pathlib import Path
import tempfile
import unittest

from resl.hazim_training import synthetic_cohort, train_candidates
from resl.research_model import FORMAT, ResearchModel
from resl.research_cohort import frozen_model_record
try:
    import numpy as np
    from resl.research_experiment import fit_calibration, calibrated, capacity_cutoff, metrics, rule_probability, checked_test_inputs, sha
    MODEL_DEPENDENCIES = True
except ImportError:
    MODEL_DEPENDENCIES = False


@unittest.skipUnless(MODEL_DEPENDENCIES, 'Optional model dependencies are installed in the model CI job')
class ResearchExperimentTests(unittest.TestCase):
    def test_final_test_files_are_bound_to_freeze_and_cannot_overlap(self):
        import csv
        from research_fixture import payload
        from resl.data_checks import FEATURES
        from resl.hazim_contract import canonical_hash
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);model=payload();model_path=root/'model.json'
            model_path.write_text(json.dumps(model))
            application={f:row for f,row in zip(FEATURES,[720,30,80,250000,4,360,'purchase','primary','single_family'])}
            def write_row(split,loan):
                path=root/f'{split}.csv'
                with path.open('w',newline='') as sink:
                    writer=csv.DictWriter(sink,fieldnames=['loan_id','target',*FEATURES]);writer.writeheader()
                    writer.writerow(dict(loan_id=loan,target=0,**application))
                return path
            for split in ('train','validation','test'):write_row(split,split+'-invented')
            freeze=dict(frozen=True,final_test_used=False,model_artifact=str(model_path),
                model_file_sha256=sha(model_path),model_name=model['model_name'],
                calibration=model['calibration'],review_cutoff=model['review_cutoff'],test_cutoff='2026-06-30')
            for split in ('train','validation'):
                freeze[split+'_csv_sha256']=sha(root/f'{split}.csv')
                freeze[split+'_ids_sha256']=canonical_hash([split+'-invented'])
            frozen=root/'freeze.json';frozen.write_text(json.dumps(freeze))
            quality=dict(partition='test',vintage_year=2022,label_cutoff='2026-06-30',csv_sha256=sha(root/'test.csv'))
            (root/'test_quality.json').write_text(json.dumps(quality))
            self.assertEqual(len(checked_test_inputs(root,frozen)),1)
            write_row('test','train-invented')
            with self.assertRaisesRegex(ValueError,'prepared-source'):checked_test_inputs(root,frozen)
            quality['csv_sha256']=sha(root/'test.csv');(root/'test_quality.json').write_text(json.dumps(quality))
            with self.assertRaisesRegex(ValueError,'overlap'):checked_test_inputs(root,frozen)
            freeze['final_test_used']=True;frozen.write_text(json.dumps(freeze))
            (root/'test.csv').unlink()
            with self.assertRaisesRegex(ValueError,'fresh frozen'):checked_test_inputs(root,frozen)

    def test_rule_boundaries_match_the_documented_inclusive_ranking(self):
        from resl.rule_score import score_application
        rows = [dict(credit_score=score, dti=dti, ltv=ltv)
                for score in (619, 620, 621, 679, 680, 681)
                for dti in (35, 36, 37, 42, 43, 44)
                for ltv in (79, 80, 81, 89, 90, 91)]
        mapped, eligible = rule_probability(rows)
        self.assertTrue(eligible.all())
        for row, p in zip(rows, mapped):
            self.assertAlmostEqual(p*7-.5, score_application(row)['score'])

    def test_sigmoid_fit_is_finite_and_monotone(self):
        p = np.linspace(.01, .8, 100)
        y = np.array([int(i % 4 == 0 or i > 80) for i in range(100)])
        calibration = fit_calibration(y, p)
        result = calibrated(p, calibration)
        self.assertGreaterEqual(calibration['slope'], 0)
        self.assertTrue(np.isfinite(result).all())
        self.assertTrue((np.diff(result) >= 0).all())
        with self.assertRaises(ValueError): fit_calibration([0, 0], [.1, .2])

    def test_capacity_ties_and_fixed_cutoff_confusion(self):
        cutoff = capacity_cutoff([.1, .2, .5, .5], .25)
        self.assertEqual(cutoff, .5)
        result = metrics([0, 1, 0, 1], [.1, .2, .5, .5], cutoff)['frozen_cutoff']
        self.assertEqual(result['flagged'], 2)
        self.assertEqual(result['precision'], .5)
        self.assertEqual(result['recall'], .5)
        self.assertEqual(result['review_fraction'], .5)

    def test_frozen_file_hash_cannot_be_changed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'freeze.json'
            model = Path(folder)/'model.json'
            model.write_text('{}')
            path.write_text(json.dumps(dict(frozen=True, final_test_used=False,
                model_artifact=str(model), model_file_sha256='0'*64)))
            with self.assertRaises(ValueError): frozen_model_record(path)
            path.write_text(json.dumps(dict(frozen=True, final_test_used=True)))
            with self.assertRaises(ValueError): frozen_model_record(path)

    def test_portable_research_forest_calibration_and_domain(self):
        train, val, review = synthetic_cohort()
        bundle, _, _ = train_candidates(train, val, review, synthetic=True)
        forest = copy.deepcopy(bundle.payload)
        forest['synthetic'] = False  # Invented test fixture only; never used in real experiments.
        payload = dict(format=FORMAT, purpose='noncommercial_academic_research', synthetic=False,
            features=forest['features'], preprocessing=forest['preprocessing'], family='random_forest',
            estimator=forest, calibration=dict(method='sigmoid_on_logit', slope=1., intercept=0.),
            review_cutoff=.2, model_name='invented-test-fixture', training_ranges={'dti': [10, 40]})
        model = ResearchModel(payload)
        inputs = {f: val[1][f] for f in forest['features']}
        expected = bundle.predict(inputs)['probability']
        self.assertAlmostEqual(model.predict(inputs)['probability'], expected, places=12)
        inputs['dti'] = 50
        self.assertIn('dti', model.predict(inputs)['outside_training_ranges'])
        inputs['dti'] = 66
        with self.assertRaises(ValueError): model.predict(inputs)
        payload['calibration']['slope'] = -1
        with self.assertRaises(ValueError): ResearchModel(payload)


if __name__ == '__main__': unittest.main()
