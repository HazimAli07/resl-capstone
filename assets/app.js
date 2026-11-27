import {loadResearchDemo} from './model.mjs?v=7c2cec16595b';
const $ = selector => document.querySelector(selector);
const form = $('#application-form');
const cases = ['Purchase example','Refinance example','Missing credit score'];
const pct = (value,digits=2) => `${(100*value).toFixed(digits)}%`;
const number = value => value.toLocaleString('en-US');
const escapeHtml = value => String(value).replace(/[&<>"']/g,c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let configuration, predict, model, study, currentScenario=cases[0], lastResult;

function clearResult(state='Awaiting calculation') {
  lastResult=null;
  $('#score').textContent='—'; $('#score-fill').style.width='0%';
  $('#checked-count').textContent='—'; $('#missing-count').textContent='—'; $('#priority').textContent='—';
  $('#result-state').textContent=state; $('#result-state').classList.remove('ready');
  for(const id of ['missing-note','range-note','association-block']) $(`#${id}`).hidden=true;
  $('#download-result').disabled=true;
}

function selectScenario(name) {
  currentScenario=name;
  Object.entries(configuration.scenarios[name]).forEach(([field,value]) => {form.elements[field].value=value ?? '';});
  document.querySelectorAll('[data-scenario]').forEach(button => {
    const active=button.dataset.scenario===name; button.classList.toggle('active',active);button.setAttribute('aria-pressed',String(active));
  });
  $('#case-label').textContent=`${name.toUpperCase()} · FICTIONAL`;
  $('#form-error').hidden=true; clearResult();
}

function showView(view) {
  document.querySelectorAll('.view').forEach(section => {section.hidden=section.id!==`${view}-view`;});
  document.querySelectorAll('[data-view]').forEach(button => {
    const active=button.dataset.view===view;button.classList.toggle('active',active);
    if(active) button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
  });
  $('#breadcrumb-current').textContent={application:'Application',comparison:'Compare examples',results:'Study results',model:'How the model works'}[view];
  window.scrollTo({top:0,behavior:'instant'});
}

function curveChart(series,{xLabel,yLabel,max=1,diagonal=false}) {
  const left=58,top=25,width=360,height=235;
  const point=(x,y) => `${left+x/max*width},${top+height-y/max*height}`;
  let svg=`<svg viewBox="0 0 450 330" role="img" aria-label="${escapeHtml(yLabel)} versus ${escapeHtml(xLabel)}">`;
  for(let i=0;i<=4;i++) {
    const value=max*i/4,y=top+height-height*i/4,x=left+width*i/4;
    svg+=`<path d="M${left} ${y}H${left+width}" stroke="#e3e9ec"/><text x="48" y="${y+5}" text-anchor="end" fill="#536d7b" font-size="13">${(100*value).toFixed(0)}%</text><text x="${x}" y="282" text-anchor="middle" fill="#536d7b" font-size="13">${(100*value).toFixed(0)}%</text>`;
  }
  if(diagonal) svg+=`<path d="M${point(0,0)} L${point(max,max)}" stroke="#acb8bf" stroke-dasharray="5 5" fill="none"/>`;
  for(const [index,line] of series.entries()) {
    const color=index ? '#b38c55' : '#245b73';
    svg+=`<polyline points="${line.values.map(([x,y]) => point(x,y)).join(' ')}" fill="none" stroke="${color}" stroke-width="2.6"/>`;
    if(line.dots) svg+=line.values.map(([x,y]) => {const [cx,cy]=point(x,y).split(',');return `<circle cx="${cx}" cy="${cy}" r="3.5" fill="${color}"/>`;}).join('');
  }
  return svg+`<text x="238" y="317" text-anchor="middle" fill="#536d7b" font-size="14">${escapeHtml(xLabel)}</text><text transform="translate(15 143) rotate(-90)" text-anchor="middle" fill="#536d7b" font-size="14">${escapeHtml(yLabel)}</text></svg>`;
}

function renderStudy() {
  const test=study.final_test.final_test, ci=study.final_test.uncertainty.intervals.roc_auc;
  const cards=[['Test loans',number(test.n),`${number(test.positives)} observed events`],['ROC AUC',test.roc_auc.toFixed(3),`95% bootstrap interval ${ci[0].toFixed(3)}–${ci[1].toFixed(3)}`],['Average precision',test.average_precision.toFixed(3),`Event prevalence ${pct(test.prevalence)}`],['Brier score',test.brier.toFixed(4),'Lower is better · probability error']];
  $('#metric-strip').innerHTML=cards.map(([label,value,note]) => `<article><span>${label}</span><strong>${value}</strong><small>${note}</small></article>`).join('');
  const fixed=test.frozen_cutoff;
  $('#test-interpretation').textContent=`The model ranks events above non-events with ROC AUC ${test.roc_auc.toFixed(3)}. At the frozen ${pct(fixed.cutoff)} cutoff, it flags ${pct(fixed.review_fraction)} of test loans, captures ${pct(fixed.recall)} of events and has ${pct(fixed.precision)} precision. The cutoff targeted 10% review capacity on validation; that capacity did not transfer to 2022.`;
  $('#calibration-interpretation').textContent=`Calibration did not transfer: mean estimate ${pct(test.mean_probability)}, observed event rate ${pct(test.prevalence)}. Brier ${test.brier.toFixed(4)} versus ${study.final_test.train_prevalence_benchmark.brier.toFixed(4)} for the frozen training-prevalence benchmark. The percentages overestimate later-vintage outcomes and are not reliable individual default probabilities.`;
  $('#study-alert').textContent=`Research finding: this model ranks outcomes, but overestimates the later test's event rate (${pct(test.mean_probability)} estimated vs ${pct(test.prevalence)} observed). Interpret the percentage as a research model output.`;
  $('#study-alert').hidden=false;
  $('#roc-chart').innerHTML=curveChart([{values:study.final_test.curves.roc}],{xLabel:'False positive rate',yLabel:'True positive rate',diagonal:true});
  $('#calibration-chart').innerHTML=curveChart([{values:test.calibration_deciles.map(b => [b.mean_probability,b.observed_rate]),dots:true}],{xLabel:'Mean model estimate',yLabel:'Observed event rate',diagonal:true,max:.25});
  $('#cohort-body').innerHTML=study.cohorts.map(q => `<tr><td>${q.vintage_year} · ${escapeHtml(q.partition)}</td><td>${number(q.source_origination_rows)}</td><td>${number(q.observed_rows)}</td><td>${number(q.positive_rows)}</td><td>${pct(q.positive_rows/q.observed_rows)}</td><td>${number(q.source_origination_rows-q.observed_rows)}</td></tr>`).join('');
  $('#candidate-body').innerHTML=Object.entries(study.selection.candidates).sort((a,b) => a[1].calibrated.brier-b[1].calibrated.brier).map(([name,value]) => `<tr class="${name===model.model_name?'candidate-selected':''}"><td>${escapeHtml(name)}${name===model.model_name?' · selected':''}</td><td>${value.calibrated.brier.toFixed(6)}</td><td>${value.calibrated.roc_auc.toFixed(3)}</td><td>${value.calibrated.average_precision.toFixed(3)}</td></tr>`).join('');
}

function renderComparison() {
  $('#comparison-body').innerHTML=cases.map((name,index) => {
    const values=configuration.scenarios[name], result=predict(values);
    return `<tr><td>${escapeHtml(name)}</td><td>${values.credit_score || 'Missing'}</td><td>${values.dti}%</td><td>${values.ltv}%</td><td>${pct(result.probability)}</td><td><button class="open-case" data-open-case="${index}">Open case</button></td></tr>`;
  }).join('');
  document.querySelectorAll('[data-open-case]').forEach(button => button.addEventListener('click',() => {selectScenario(cases[Number(button.dataset.openCase)]);showView('application');}));
}

form.addEventListener('input',() => {clearResult('Inputs changed');$('#form-error').hidden=true;});
form.addEventListener('change',() => clearResult('Inputs changed'));
form.addEventListener('submit',event => {
  event.preventDefault(); clearResult();$('#form-error').hidden=true;
  try {
    const result=predict(Object.fromEntries(new FormData(form).entries()));lastResult=result;
    $('#score').textContent=(100*result.probability).toFixed(2);$('#score-fill').style.width=`${100*result.probability}%`;
    $('#checked-count').textContent='9';$('#missing-count').textContent=String(result.missing_fields.length);
    $('#priority').textContent=result.review_priority?'Above research cutoff':'Below research cutoff';
    $('#result-state').textContent='Calculation complete';$('#result-state').classList.add('ready');$('#download-result').disabled=false;
    if(result.missing_fields.length) {$('#missing-note').textContent=`Missing: ${result.missing_fields.map(f => configuration.labels[f]).join(', ')}. Numeric fields use training medians and missingness flags.`;$('#missing-note').hidden=false;}
    if(result.outside_training_ranges.length) {$('#range-note').textContent=`Outside the observed training range: ${result.outside_training_ranges.map(f => configuration.labels[f]).join(', ')}. This example extrapolates beyond the training sample.`;$('#range-note').hidden=false;}
    $('#associations').innerHTML=result.associations.filter(([,v]) => Math.abs(v)>1e-9).map(([f,value]) => `<li>${escapeHtml(configuration.labels[f])}<span>${value>0?'Raises':'Lowers'} model output</span></li>`).join('');
    $('#association-block').hidden=false;
  } catch(error) {
    clearResult('Input needs attention');let message=error.message;
    Object.entries(configuration.labels).forEach(([field,label]) => {message=message.replaceAll(field,label);});
    $('#form-error').textContent=message;$('#form-error').hidden=false;
  }
});
$('#download-result').addEventListener('click',() => {
  if(!lastResult) return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(lastResult,null,2)],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download='resl-fictional-research-summary.json';link.click();setTimeout(() => URL.revokeObjectURL(url),1000);
});
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click',() => showView(button.dataset.view)));
document.querySelectorAll('[data-scenario]').forEach(button => button.addEventListener('click',() => configuration && selectScenario(button.dataset.scenario)));
$('.brand').addEventListener('click',event => {event.preventDefault();showView('application');});
$('#reset-inputs').addEventListener('click',() => configuration && selectScenario(currentScenario));

async function start() {
  $('#run-button').disabled=true;
  try {
    ({configuration,predict,model,study}=await loadResearchDemo());
    Object.entries(configuration.options).forEach(([field,options]) => {
      for(const value of options) {const option=document.createElement('option');option.value=value;option.textContent=configuration.option_labels[value];form.elements[field].appendChild(option);}
    });
    $('#saved-model-name').textContent='Logistic · C=0.1';$('#review-cutoff').textContent=pct(model.review_cutoff);
    selectScenario(currentScenario);renderComparison();renderStudy();$('#run-button').disabled=false;
  } catch(error) {$('#form-error').textContent=error.message;$('#form-error').hidden=false;clearResult('Research files unavailable');}
}
start();
