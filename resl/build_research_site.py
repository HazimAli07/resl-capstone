"""Explicit public academic artifacts, with no source or loan-level records."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from .mini_demo import SCENARIOS, LABELS, CATEGORIES, CHOICES
from .research_model import ResearchModel

WEB_ROOT = Path(__file__).parent/'research_web'


def build_research_site(model_dir, cohort_dir, output):
    model_dir, cohort_dir, output = map(Path, (model_dir, cohort_dir, output))
    freeze = json.loads((model_dir/'frozen_selection.json').read_text())
    final = json.loads((model_dir/'final_test_results.json').read_text())
    model_bytes = (model_dir/'model.json').read_bytes()
    model_hash = hashlib.sha256(model_bytes).hexdigest()
    if (freeze.get('final_test_used') is not True or model_hash != freeze['model_file_sha256']
            or final['model_file_sha256'] != model_hash or final['model_retuned_after_test'] is not False
            or hashlib.sha256((model_dir/'final_test_results.json').read_bytes()).hexdigest() != freeze['test_results_sha256']):
        raise ValueError('The frozen model and completed test evidence must match')
    model = ResearchModel.load(model_dir/'model.json')
    if model.payload['family'] != 'logistic_regression':
        raise ValueError('Current reviewed browser inference supports the selected logistic package')
    selection = json.loads((model_dir/'selection_results.json').read_text())
    if hashlib.sha256((model_dir/'selection_results.json').read_bytes()).hexdigest() != freeze['selection_results_sha256']:
        raise ValueError('Selection evidence differs from frozen record')
    # Explicit selection of aggregate fields; never recursively copy the private directory.
    public_selection = {key: selection[key] for key in ('candidates','selected_model','train_count','calibration_count','selection_count','rule_baseline','train_prevalence_benchmark','calibration_prevalence_benchmark')}
    allowed_cohort = ('partition','vintage_year','source_origination_rows','source_performance_rows',
                      'normalized_rows','observed_rows','positive_rows','negative_rows','reason_counts',
                      'missing_inputs','calendar_audit_checks','calendar_disagreement_loans','label_cutoff')
    cohorts = []
    for partition in ('train','validation','test'):
        quality = json.loads((cohort_dir/f'{partition}_quality.json').read_text())
        cohorts.append({key: quality[key] for key in allowed_cohort})
    config = dict(scenarios=SCENARIOS,scenario_order=list(SCENARIOS),labels=LABELS,
                  options=CATEGORIES,option_labels=CHOICES)
    study = dict(selection=public_selection, final_test=final, cohorts=cohorts,
        publication_scope='Noncommercial academic derived artifacts; no source loans or per-loan predictions')
    output.mkdir(parents=True,exist_ok=True)
    (output/'assets').mkdir(exist_ok=True)
    for name in ('app.css','validation.mjs'):
        shutil.copy2(WEB_ROOT/name,output/'assets'/name)
    validation_hash=hashlib.sha256((output/'assets/validation.mjs').read_bytes()).hexdigest()[:12]
    module=(WEB_ROOT/'model.mjs').read_text().replace("'./validation.mjs'",f"'./validation.mjs?v={validation_hash}'")
    (output/'assets/model.mjs').write_text(module)
    module_hash=hashlib.sha256((output/'assets/model.mjs').read_bytes()).hexdigest()[:12]
    script=(WEB_ROOT/'app.js').read_text().replace("'./model.mjs'",f"'./model.mjs?v={module_hash}'")
    (output/'assets/app.js').write_text(script)
    html = (WEB_ROOT/'index.html').read_text()
    for name in ('app.css','app.js'):
        import re
        digest = hashlib.sha256((output/'assets'/name).read_bytes()).hexdigest()[:12]
        html = re.sub(r'('+re.escape(name)+r'\?v=)[0-9a-f]+',r'\g<1>'+digest,html)
    (output/'index.html').write_text(html)
    (output/'model.json').write_bytes(model_bytes)
    for name,value in [('manifest.json',dict(format='resl-browser-research-v1',synthetic=False,model_file_sha256=model_hash)),('demo.json',config),('study.json',study)]:
        (output/name).write_text(json.dumps(value,sort_keys=True,allow_nan=False)+'\n')
    (output/'.nojekyll').write_text('')
    files = ['index.html','assets/app.css','assets/app.js','assets/model.mjs','assets/validation.mjs','model.json','manifest.json','demo.json','study.json','.nojekyll']
    if sorted(p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()) != sorted(files):
        raise ValueError('Unexpected public files; use a fresh output directory')
    return files


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir',type=Path,required=True)
    parser.add_argument('--cohort-dir',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    files=build_research_site(args.model_dir,args.cohort_dir,args.out)
    print(json.dumps(dict(public_files=files,loan_records_published=False,synthetic_model=False)))


if __name__=='__main__': main()
