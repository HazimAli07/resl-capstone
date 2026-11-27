"""Explicit public academic artifacts, with no source or loan-level records."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import re

from .mini_demo import SCENARIOS, LABELS, CATEGORIES, CHOICES
from .research_model import ResearchModel

WEB_ROOT = Path(__file__).parent/'research_web'
PUBLIC_FILES = ('index.html','assets/app.css','assets/app.js','assets/model.mjs',
                'assets/validation.mjs','model.json','manifest.json','demo.json',
                'study.json','.nojekyll')
FINAL_FIELDS = ('evaluated_at_utc','frozen_at_utc','model_name','model_file_sha256',
                'final_test_used','model_retuned_after_test','final_test',
                'matched_rule_cohort','train_prevalence_benchmark','uncertainty',
                'subgroups','fairness_limit','population_limit','curves')


def check_aggregate(value):
    """Reject row-level fields even if accidentally added to a future report."""
    if isinstance(value, dict):
        if set(value) & {'loan_id','loan_ids','predictions','target','raw_probability'}:
            raise ValueError('Loan-level fields cannot enter public study artifacts')
        for item in value.values():
            check_aggregate(item)
    elif isinstance(value, list):
        for item in value:
            check_aggregate(item)


def build_research_site(model_dir, cohort_dir, output):
    model_dir, cohort_dir, output = map(Path, (model_dir, cohort_dir, output))
    if any(output.resolve().is_relative_to(p.resolve()) for p in (model_dir,cohort_dir,WEB_ROOT)):
        raise ValueError('Public output cannot overwrite private inputs or application source')
    existing = {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
    if existing - set(PUBLIC_FILES):
        raise ValueError('Unexpected public files; use a fresh output directory')
    freeze = json.loads((model_dir/'frozen_selection.json').read_text())
    final = json.loads((model_dir/'final_test_results.json').read_text())
    if set(final) != set(FINAL_FIELDS):
        raise ValueError('Final-test report schema needs publication review')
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
    correction = None
    if (model_dir/'rule_baseline_correction.json').exists():
        correction = json.loads((model_dir/'rule_baseline_correction.json').read_text())
        if (correction['model_file_sha256'] != model_hash
                or correction['primary_metrics_unchanged'] is not True
                or correction['primary_model_retuned'] is not False
                or correction['original_selection_results_sha256'] != freeze['selection_results_sha256']
                or correction['original_final_test_results_sha256'] != freeze['test_results_sha256']):
            raise ValueError('Rule-baseline erratum does not match the frozen study')
        public_selection['rule_baseline'] = correction['corrected_validation_rule']
        final['matched_rule_cohort']['rule'] = correction['corrected_test_rule']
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
    if correction is not None:
        study['rule_baseline_erratum'] = correction
    check_aggregate(study)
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
        digest = hashlib.sha256((output/'assets'/name).read_bytes()).hexdigest()[:12]
        html = re.sub(r'('+re.escape(name)+r'\?v=)[0-9a-f]+',r'\g<1>'+digest,html)
    (output/'index.html').write_text(html)
    (output/'model.json').write_bytes(model_bytes)
    for name,value in [('manifest.json',dict(format='resl-browser-research-v1',synthetic=False,model_file_sha256=model_hash)),('demo.json',config),('study.json',study)]:
        (output/name).write_text(json.dumps(value,sort_keys=True,allow_nan=False)+'\n')
    (output/'.nojekyll').write_text('')
    files = list(PUBLIC_FILES)
    if sorted(p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()) != sorted(files):
        raise ValueError('Unexpected public files; use a fresh output directory')
    return files


def build_offline(site, output):
    """One self-contained HTML backup, usable without a server or network."""
    site, output = Path(site), Path(output)
    root=Path(__file__).resolve().parents[1]
    if (output.suffix.lower() != '.html' or output.resolve().is_relative_to(site.resolve())
            or any(output.resolve().is_relative_to(root/name) for name in ('resl','data','models','.git'))):
        raise ValueError('Offline backup must be a separate HTML artifact outside source and private storage')
    model_bytes=(site/'model.json').read_bytes()
    manifest=json.loads((site/'manifest.json').read_text())
    if hashlib.sha256(model_bytes).hexdigest() != manifest['model_file_sha256']:
        raise ValueError('Offline source model checksum differs')
    ResearchModel(json.loads(model_bytes))
    validation=(site/'assets/validation.mjs').read_text().replace('export ','')
    module=(site/'assets/model.mjs').read_text()
    module=module[:module.index('export async function loadResearchDemo')]
    module=re.sub(r'^import .*?;\n','',module).replace('export ','')
    for name in ('fail','same'):
        module=re.sub(r'\b'+name+r'\b','research_'+name,module)
    loader="""async function loadResearchDemo(){
      const read=id=>JSON.parse(document.getElementById(id).textContent);
      const model=read('offline-model');return {model,configuration:read('offline-config'),
        study:read('offline-study'),predict:createResearchPredictor(model)};
    }"""
    application=re.sub(r'^import .*?;\n','',(site/'assets/app.js').read_text())
    html=(site/'index.html').read_text()
    html=re.sub(r'<link rel="stylesheet"[^>]+>','',html)
    html=re.sub(r'<script type="module" src="[^"]+"></script>','',html)
    html=html.replace('</head>','<style>'+(site/'assets/app.css').read_text()+'</style></head>')
    data=''.join('<script type="application/json" id="'+name+'">'+(site/file).read_text().replace('</','<\\/')+'</script>'
                 for name,file in [('offline-model','model.json'),('offline-config','demo.json'),('offline-study','study.json')])
    html=html.replace('</body>',data+'<script type="module">'+validation+module+loader+application+'</script></body>')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(html)
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir',type=Path,required=True)
    parser.add_argument('--cohort-dir',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--offline-out',type=Path)
    args=parser.parse_args()
    files=build_research_site(args.model_dir,args.cohort_dir,args.out)
    if args.offline_out:
        build_offline(args.out,args.offline_out)
    print(json.dumps(dict(public_files=files,loan_records_published=False,synthetic_model=False)))


if __name__=='__main__': main()
