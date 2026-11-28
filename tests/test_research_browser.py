"""Invented inference fixtures only; no licensed models or rows in CI."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from resl.data_checks import FEATURES
from resl.hazim_training import synthetic_cohort
from resl.mannan_preprocessing import TrainPreprocessor, NUMERIC
from resl.research_model import ResearchModel, FORMAT

NODE = os.environ.get('RESL_NODE') or shutil.which('node')
ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(NODE, 'Node is required for browser inference parity')
class ResearchBrowserTests(unittest.TestCase):
    def test_logistic_calibration_missing_values_and_validation_match_python(self):
        train, validation, _ = synthetic_cohort()
        prep=TrainPreprocessor().fit([r for r in train if r['target'] is not None])
        payload=dict(format=FORMAT,purpose='noncommercial_academic_research',synthetic=False,
            features=list(FEATURES),preprocessing=prep.metadata(),family='logistic_regression',
            estimator=dict(coefficients=[(i-10)/20 for i in range(len(prep.feature_names()))],intercept=-3.),
            calibration=dict(method='sigmoid_on_logit',slope=.7,intercept=.2),review_cutoff=.1,
            training_ranges={f:[10,100] for f in NUMERIC},model_name='invented-inference-test',
            population='Invented test fixture, unrelated to source mortgages')
        inputs=[{f:r[f] for f in FEATURES} for r in validation]
        inputs.extend([{**inputs[0],'credit_score':None,'dti':None},
                       {**inputs[0],'property_type':'condo','occupancy':'investment'},
                       {**inputs[0],'dti':65,'ltv':1,'original_term':1}])
        model=ResearchModel(payload)
        expected=[model.predict(r) for r in inputs]
        source="""import fs from 'node:fs';import {createResearchPredictor} from './resl/research_web/model.mjs';
const v=JSON.parse(fs.readFileSync(0,'utf8')), predict=createResearchPredictor(v.model);
const output=v.rows.map(predict);let invalid=false;try{predict({...v.rows[0],dti:66})}catch{invalid=true}
console.log(JSON.stringify({output,invalid}));"""
        p=subprocess.run([NODE,'--input-type=module','-e',source],cwd=ROOT,text=True,
            input=json.dumps(dict(model=payload,rows=inputs)),capture_output=True,check=True)
        result=json.loads(p.stdout)
        self.assertTrue(result['invalid'])
        for a,b in zip(expected,result['output']):
            self.assertAlmostEqual(a['probability'],b['probability'],places=12)
            self.assertEqual(a['missing_fields'],b['missing_fields'])
            self.assertEqual(a['outside_training_ranges'],b['outside_training_ranges'])
            self.assertEqual(a['review_priority'],b['review_priority'])
            self.assertIsNone(b['lending_decision'])


if __name__=='__main__': unittest.main()
