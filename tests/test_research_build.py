import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from research_fixture import payload
from resl.build_research_site import build_offline, build_research_site, check_aggregate
from resl.research_cohort import frozen_model_record


def write_json(path,value):
    Path(path).write_text(json.dumps(value))


class ResearchPublicationTests(unittest.TestCase):
    def test_unexpected_output_is_rejected_before_mutating_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);output=root/'site';output.mkdir()
            (output/'private-notes.txt').write_text('must remain unchanged')
            with self.assertRaisesRegex(ValueError,'Unexpected public files'):
                build_research_site(root/'missing-model',root/'missing-data',output)
            self.assertEqual((output/'private-notes.txt').read_text(),'must remain unchanged')
            self.assertEqual(len(list(output.iterdir())),1)

    def test_nested_loan_records_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'Loan-level'):
            check_aggregate({'subgroups':[{'loan_id':'invented-test'}]})
        check_aggregate({'subgroups':{'occupancy':{'primary':{'n':1000,'positives':12}}}})

    def test_cutoff_cannot_be_changed_in_the_freeze_record(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);model=payload();path=root/'model.json';write_json(path,model)
            record=dict(frozen=True,final_test_used=False,model_artifact=str(path),
                model_file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                model_name=model['model_name'],calibration=model['calibration'],review_cutoff=model['review_cutoff'])
            freeze=root/'freeze.json';write_json(freeze,record)
            self.assertEqual(frozen_model_record(freeze)['review_cutoff'],.1)
            record['review_cutoff']=.2;write_json(freeze,record)
            with self.assertRaisesRegex(ValueError,'settings differ'):
                frozen_model_record(freeze)

    def test_offline_backup_has_no_runtime_network_dependency(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);site=root/'site';(site/'assets').mkdir(parents=True)
            from resl.build_research_site import WEB_ROOT
            for name in ('app.css','app.js','model.mjs','validation.mjs'):
                shutil.copy2(WEB_ROOT/name,site/'assets'/name)
            shutil.copy2(WEB_ROOT/'index.html',site/'index.html')
            write_json(site/'model.json',payload())
            write_json(site/'manifest.json',dict(model_file_sha256=hashlib.sha256((site/'model.json').read_bytes()).hexdigest()))
            write_json(site/'demo.json',{})
            write_json(site/'study.json',{'label':'</script><p>invented test text</p>'})
            path=build_offline(site,root/'offline.html');html=path.read_text()
            self.assertNotRegex(html,r'<script[^>]+\bsrc=')
            self.assertNotIn('fetch(',html)
            scripts=re.findall(r'<script type="module">(.*?)</script>',html,re.S)
            self.assertEqual(len(scripts),1)
            self.assertNotRegex(scripts[0],r'^import ',msg='Inline backup cannot import external files')
            self.assertIn('<\\/script>',html)
            node=os.environ.get('RESL_NODE') or shutil.which('node')
            if node:
                result=subprocess.run([node,'--input-type=module','--check'],input=scripts[0],text=True,capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
            with self.assertRaisesRegex(ValueError,'separate HTML'):
                build_offline(site,site/'offline.html')
            (site/'model.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'checksum differs'):
                build_offline(site,root/'tampered.html')


if __name__=='__main__':unittest.main()
