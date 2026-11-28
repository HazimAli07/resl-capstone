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
  $('#case-label').textContent=`ILLUSTRATIVE · ${name.replace(' example','').toUpperCase()}`;
  $('#form-error').hidden=true; clearResult();
}

function showView(view, updateHistory=true) {
  if(!['home','application','comparison','results','model'].includes(view)) view='home';
  document.querySelectorAll('.view').forEach(section => {section.hidden=section.id!==`${view}-view`;});
  document.querySelectorAll('.nav-item[data-view]').forEach(button => {
    const active=button.dataset.view===view;button.classList.toggle('active',active);
    if(active) button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
  });
  document.body.dataset.page=view;
  $('#workspace-context').hidden=view==='home';
  $('#breadcrumb-current').textContent={home:'Overview',application:'Assessment',comparison:'Scenarios',results:'Model performance',model:'Methodology'}[view];
  $('#primary-nav').classList.remove('is-open');
  $('#menu-toggle').setAttribute('aria-expanded','false');
  $('#menu-toggle').setAttribute('aria-label','Open navigation');
  if(updateHistory && location.hash!==`#${view}`) history.pushState(null,'',`#${view}`);
  window.scrollTo({top:0,behavior:'instant'});
  const heading=$(`#${view}-view h1`);heading.setAttribute('tabindex','-1');if(updateHistory)heading.focus({preventScroll:true});
  window.dispatchEvent(new Event('resl-view-change'));
}

function curveChart(series,{xLabel,yLabel,max=1,diagonal=false}) {
  const left=58,top=25,width=360,height=235;
  const point=(x,y) => `${left+x/max*width},${top+height-y/max*height}`;
  let svg=`<svg viewBox="0 0 450 330" role="img" aria-label="${escapeHtml(yLabel)} versus ${escapeHtml(xLabel)}">`;
  for(let i=0;i<=4;i++) {
    const value=max*i/4,y=top+height-height*i/4,x=left+width*i/4;
    svg+=`<path d="M${left} ${y}H${left+width}" stroke="#30312e"/><text x="48" y="${y+5}" text-anchor="end" fill="#ada99e" font-size="13">${(100*value).toFixed(0)}%</text><text x="${x}" y="282" text-anchor="middle" fill="#ada99e" font-size="13">${(100*value).toFixed(0)}%</text>`;
  }
  if(diagonal) svg+=`<path d="M${point(0,0)} L${point(max,max)}" stroke="#777366" stroke-dasharray="5 5" fill="none"/>`;
  for(const [index,line] of series.entries()) {
    const color=index ? '#e8d5aa' : '#d7b875';
    svg+=`<polyline points="${line.values.map(([x,y]) => point(x,y)).join(' ')}" fill="none" stroke="${color}" stroke-width="2.6"/>`;
    if(line.dots) svg+=line.values.map(([x,y]) => {const [cx,cy]=point(x,y).split(',');return `<circle cx="${cx}" cy="${cy}" r="3.5" fill="${color}"/>`;}).join('');
  }
  return svg+`<text x="238" y="317" text-anchor="middle" fill="#ada99e" font-size="14">${escapeHtml(xLabel)}</text><text transform="translate(15 143) rotate(-90)" text-anchor="middle" fill="#ada99e" font-size="14">${escapeHtml(yLabel)}</text></svg>`;
}

function renderStudy() {
  const test=study.final_test.final_test, ci=study.final_test.uncertainty.intervals.roc_auc;
  const cards=[['Test loans',number(test.n),`${number(test.positives)} observed events`],['ROC AUC',test.roc_auc.toFixed(3),`95% bootstrap interval ${ci[0].toFixed(3)}–${ci[1].toFixed(3)}`],['Average precision',test.average_precision.toFixed(3),`Event prevalence ${pct(test.prevalence)}`],['Brier score',test.brier.toFixed(4),'Lower is better · probability error']];
  $('#metric-strip').innerHTML=cards.map(([label,value,note]) => `<article><span>${label}</span><strong>${value}</strong><small>${note}</small></article>`).join('');
  const fixed=test.frozen_cutoff;
  $('#test-interpretation').textContent=`The model ranks events above non-events with ROC AUC ${test.roc_auc.toFixed(3)}. At the frozen ${pct(fixed.cutoff)} cutoff, it flags ${pct(fixed.review_fraction)} of test loans, captures ${pct(fixed.recall)} of events and has ${pct(fixed.precision)} precision. The cutoff targeted 10% review capacity on validation; that capacity did not transfer to 2022.`;
  $('#calibration-interpretation').textContent=`Calibration did not transfer: mean estimate ${pct(test.mean_probability)}, observed event rate ${pct(test.prevalence)}. Brier ${test.brier.toFixed(4)} versus ${study.final_test.train_prevalence_benchmark.brier.toFixed(4)} for the frozen training-prevalence benchmark. The percentages overestimate later-vintage outcomes and are not reliable individual default probabilities.`;
  $('#study-alert').textContent=`Calibration limitation · ${pct(test.mean_probability)} mean estimate vs ${pct(test.prevalence)} observed in 2022. Probability estimates require further validation.`;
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
    $('#priority').textContent=result.review_priority?'Above frozen threshold':'Below frozen threshold';
    $('#result-state').textContent='Calculation complete';$('#result-state').classList.add('ready');$('#download-result').disabled=false;
    if(result.missing_fields.length) {$('#missing-note').textContent=`Missing: ${result.missing_fields.map(f => configuration.labels[f]).join(', ')}. Numeric fields use training medians and missingness flags.`;$('#missing-note').hidden=false;}
    if(result.outside_training_ranges.length) {$('#range-note').textContent=`Outside the observed training range: ${result.outside_training_ranges.map(f => configuration.labels[f]).join(', ')}. This example extrapolates beyond the training sample.`;$('#range-note').hidden=false;}
    $('#associations').innerHTML=result.associations.filter(([,v]) => Math.abs(v)>1e-9).map(([f,value]) => `<li>${escapeHtml(configuration.labels[f])}<span>${value>0?'Raises':'Lowers'} model output</span></li>`).join('');
    $('#association-block').hidden=false;
    const output=$('.output-panel');output.classList.remove('result-arrived');requestAnimationFrame(()=>output.classList.add('result-arrived'));
    if(innerWidth<951) output.scrollIntoView({behavior:reducedMotion.matches?'instant':'smooth',block:'start'});
  } catch(error) {
    clearResult('Input needs attention');let message=error.message;
    const limits={credit_score:'300 and 850',dti:'0 and 65 percent',ltv:'1 and 998 percent',original_balance:'a positive amount',original_rate:'0 and 100 percent',original_term:'1 and 600 months'};
    const field=Object.keys(limits).find(name=>message.startsWith(`${name}:`) && message.includes('bounds'));
    if(field)message=field==='original_balance'?`${field}: enter a positive amount in USD.`:`${field}: enter a value between ${limits[field]}.`;
    Object.entries(configuration.labels).forEach(([field,label]) => {message=message.replaceAll(field,label);});
    $('#form-error').textContent=message;$('#form-error').hidden=false;
  }
});
$('#download-result').addEventListener('click',() => {
  if(!lastResult) return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(lastResult,null,2)],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download='resl-fictional-research-summary.json';link.click();setTimeout(() => URL.revokeObjectURL(url),1000);
});
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click',event => {event.preventDefault();showView(button.dataset.view);}));
document.querySelectorAll('[data-scenario]').forEach(button => button.addEventListener('click',() => configuration && selectScenario(button.dataset.scenario)));
$('.brand').addEventListener('click',event => {event.preventDefault();showView('home');});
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
$('#menu-toggle').addEventListener('click',()=>{
  const open=$('#primary-nav').classList.toggle('is-open');
  $('#menu-toggle').setAttribute('aria-expanded',String(open));
  $('#menu-toggle').setAttribute('aria-label',open?'Close navigation':'Open navigation');
});
document.addEventListener('keydown',event=>{
  if(event.key==='Escape' && $('#primary-nav').classList.contains('is-open')) {
    $('#primary-nav').classList.remove('is-open');$('#menu-toggle').setAttribute('aria-expanded','false');
    $('#menu-toggle').setAttribute('aria-label','Open navigation');$('#menu-toggle').focus();
  }
});
window.addEventListener('popstate',()=>showView(location.hash.slice(1)||'home',false));
const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
let motionPaused=reducedMotion.matches;
function syncMotion(){
  document.body.dataset.motion=motionPaused?'paused':'running';
  $('#motion-toggle').setAttribute('aria-pressed',String(motionPaused));
  $('#motion-toggle').setAttribute('aria-label',motionPaused?'Resume animation':'Pause animation');
  $('#motion-toggle span').textContent=motionPaused?'Resume motion':'Pause motion';
  $('#motion-toggle svg').innerHTML=motionPaused?'<path d="m5 3 7 5-7 5z"/>':'<path d="M5 4v8M11 4v8"/>';
  window.dispatchEvent(new Event('resl-motion-change'));
}
$('#motion-toggle').addEventListener('click',()=>{motionPaused=!motionPaused;syncMotion();});
reducedMotion.addEventListener('change',()=>{motionPaused=reducedMotion.matches;syncMotion();});
syncMotion();
if('IntersectionObserver' in window){
 const observer=new IntersectionObserver(entries=>entries.forEach(entry=>{
   if(entry.isIntersecting){entry.target.classList.remove('waiting');entry.target.classList.add('visible');observer.unobserve(entry.target);}
 }),{threshold:.1});
 document.querySelectorAll('.reveal').forEach(element=>{element.classList.add('waiting');observer.observe(element);});
}
showView(location.hash.slice(1)||'home',false);
start();
startArchitecture();

// Decorative architecture uses real 3D geometry; it is independent of study data.
function startArchitecture(){
  const canvas=$('#architecture'),fallback=$('#art-fallback');
  const gl=canvas.getContext('webgl',{alpha:true,antialias:true,powerPreference:'low-power'});
  function useFallback(){
    canvas.hidden=true;canvas.tabIndex=-1;fallback.hidden=false;
    $('.art-instruction').textContent='ARCHITECTURAL STUDY';
    $('#motion-toggle').hidden=true;
  }
  const context=gl?null:canvas.getContext('2d',{alpha:true});
  if(!gl && !context){useFallback();return;}
  canvas.dataset.renderer=gl?'webgl':'canvas-3d';
  const vertex=`precision mediump float;attribute vec3 aPosition;attribute vec3 aNormal;attribute vec3 aColor;attribute float aMetal;
    uniform mat4 uModel;uniform mat4 uViewProjection;varying vec3 vPosition;varying vec3 vNormal;varying vec3 vColor;varying float vMetal;
    void main(){vec4 world=uModel*vec4(aPosition,1.0);vPosition=world.xyz;vNormal=mat3(uModel)*aNormal;vColor=aColor;vMetal=aMetal;gl_Position=uViewProjection*world;}`;
  const fragment=`precision mediump float;
    varying vec3 vPosition;varying vec3 vNormal;varying vec3 vColor;varying float vMetal;uniform vec3 uEye;
    void main(){vec3 n=normalize(vNormal);vec3 v=normalize(uEye-vPosition);vec3 l=normalize(vec3(3.0,6.5,4.0)-vPosition);
      vec3 l2=normalize(vec3(-4.0,2.0,-3.0)-vPosition);
      float diffuse=max(dot(n,l),0.0);float rimLight=max(dot(n,l2),0.0);
      float spec=pow(max(dot(n,normalize(l+v)),0.0),42.0);
      float broad=pow(max(dot(n,normalize(l2+v)),0.0),9.0);
      float fresnel=pow(1.0-max(dot(n,v),0.0),3.0);
      vec3 reflected=reflect(-v,n);float band=pow(max(0.0,1.0-abs(reflected.y-.45)),13.0);
      vec3 base=vColor*(.32+diffuse*.78+rimLight*.28);
      vec3 shine=mix(vec3(.62,.75,.69),vec3(1.0,.87,.57),vMetal);
      vec3 color=base+shine*(spec*.95+broad*.15+fresnel*.19+band*vMetal*.25);
      color=pow(color,vec3(.86));gl_FragColor=vec4(color,1.0);}`;
  function shader(type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s)||'Decorative scene shader unavailable');return s;}
  let program;
  try{if(gl){program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,vertex));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program)||'Decorative scene unavailable');}}
  catch(error){console.warn(error.message);useFallback();return;}
  const mesh=[];const gold=[.72,.53,.25],pale=[.9,.73,.4],stone=[.055,.073,.064],glass=[.085,.125,.108],windowColor=[.15,.21,.17];
  const sub=(a,b)=>a.map((v,i)=>v-b[i]);
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const unit=a=>{const d=Math.hypot(...a)||1;return a.map(v=>v/d);};
  function tri(a,b,c,color,metal=1){const n=unit(cross(sub(b,a),sub(c,a)));for(const p of[a,b,c])mesh.push(...p,...n,...color,metal);}
  function quad(a,b,c,d,color,metal=1){tri(a,b,c,color,metal);tri(a,c,d,color,metal);}
  function box(x,y,z,w,h,d,color,metal=.2){
    const v=[[-w/2,-h/2,-d/2],[w/2,-h/2,-d/2],[w/2,h/2,-d/2],[-w/2,h/2,-d/2],[-w/2,-h/2,d/2],[w/2,-h/2,d/2],[w/2,h/2,d/2],[-w/2,h/2,d/2]].map(p=>[p[0]+x,p[1]+y,p[2]+z]);
    for(const q of[[0,3,2,1],[4,5,6,7],[0,4,7,3],[1,2,6,5],[3,7,6,2],[0,1,5,4]])quad(...q.map(i=>v[i]),color,metal);
  }
  function beam(a,b,width,color=gold){
    const direction=unit(sub(b,a)),side=unit(cross(direction,Math.abs(direction[1])>.9?[1,0,0]:[0,1,0])),up=unit(cross(direction,side));
    const points=[];for(const p of[a,b])for(const[s,t]of[[-1,-1],[1,-1],[1,1],[-1,1]])points.push(p.map((v,i)=>v+(side[i]*s+up[i]*t)*width/2));
    for(const q of[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])quad(...q.map(i=>points[i]),color,1);
  }
  function torus(radius,tube,y,tilt=0,start=0,end=Math.PI*2){
    const segments=72,sides=6;
    const p=(i,j)=>{const u=start+(end-start)*i/segments,v=j/sides*Math.PI*2,x=(radius+tube*Math.cos(v))*Math.cos(u),z=(radius+tube*Math.cos(v))*Math.sin(u),dy=tube*Math.sin(v);return[x,y+dy*Math.cos(tilt)-z*Math.sin(tilt),dy*Math.sin(tilt)+z*Math.cos(tilt)];};
    for(let i=0;i<segments;i++)for(let j=0;j<sides;j++)quad(p(i,j),p(i,j+1),p(i+1,j+1),p(i+1,j),gold,1);
  }
  function sphere(x,y,z,r,color){
    const p=(i,j)=>{const u=i/16*Math.PI*2,v=j/10*Math.PI;return[x+r*Math.sin(v)*Math.cos(u),y+r*Math.cos(v),z+r*Math.sin(v)*Math.sin(u)];};
    for(let i=0;i<16;i++)for(let j=0;j<10;j++)quad(p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1),color,1);
  }
  // Floating foundation, pale metal reveals and a deep, dark stone plinth.
  box(0,-.48,0,3.95,.12,3.15,stone,.1);box(0,-.4,0,3.9,.035,3.1,gold,1);
  box(0,-.29,0,3.6,.18,2.88,stone,.3);box(0,-.185,0,3.55,.025,2.83,pale,1);
  box(0,-.12,0,3.35,.12,2.63,stone,.4);
  // Main gabled volume and smoked-glass roof surfaces.
  box(-.15,.78,-.07,2.28,1.56,1.85,glass,.45);
  const xl=-1.29,xr=.99,zf=.9,zb=-1.03,eaves=1.56,peak=2.64,mid=-.15;
  quad([xl,eaves,zf],[mid,peak,zf],[mid,peak,zb],[xl,eaves,zb],stone,.5);
  quad([mid,peak,zf],[xr,eaves,zf],[xr,eaves,zb],[mid,peak,zb],glass,.55);
  tri([xl,eaves,zf],[xr,eaves,zf],[mid,peak,zf],glass,.4);
  tri([xr,eaves,zb],[xl,eaves,zb],[mid,peak,zb],glass,.4);
  // Gold structural outlines make the volume readable in perspective.
  for(const z of[zf+.015,zb-.015]){
    for(const x of[xl,xr])beam([x,0,z],[x,eaves,z],.065);
    beam([xl,eaves,z],[mid,peak,z],.1,pale);beam([mid,peak,z],[xr,eaves,z],.1,pale);
    beam([xl,.04,z],[xr,.04,z],.065);beam([xl,eaves,z],[xr,eaves,z],.045);
  }
  beam([mid,peak,zf+.04],[mid,peak,zb-.04],.085,pale);
  for(const x of[xl,xr])beam([x,eaves,zf],[x,eaves,zb],.065);
  // Façade glazing and window mullions.
  for(const x of[-.76,-.2,.36]){
    box(x,.82,zf+.028,.49,1.3,.015,windowColor,.55);
    beam([x-.27,.13,zf+.055],[x-.27,1.47,zf+.055],.024,gold);
  }
  beam([.64,.13,zf+.055],[.64,1.47,zf+.055],.024,gold);
  beam([xl,1.03,zf+.065],[xr,1.03,zf+.065],.025,gold);
  beam([mid,eaves,zf+.025],[mid,peak-.07,zf+.025],.025,gold);
  // Side extension and inset doorway.
  box(1.33,.48,-.28,.75,.96,1.35,stone,.3);box(1.34,1.015,-.28,.88,.065,1.48,gold,1);
  box(1.33,.5,.408,.48,.78,.02,windowColor,.45);
  for(const x of[1.07,1.59])beam([x,.08,.43],[x,.91,.43],.025,gold);
  beam([1.07,.91,.43],[1.59,.91,.43],.025,gold);
  // Fine horizontal reveals along the side glazing.
  for(const y of[.15,.82,1.46])beam([xr+.025,y,zb+.08],[xr+.025,y,zf-.08],.025,gold);
  for(const z of[-.58,.02,.61])beam([xr+.025,.15,z],[xr+.025,1.46,z],.023,gold);
  box(.05,.02,1.19,1.14,.06,.35,stone,.2);box(.05,-.06,1.35,1.33,.06,.32,stone,.2);
  // Open orbital paths are decorative, not data plots or score indicators.
  torus(2.7,.012,-.67,.12,.1,5.45);torus(3.05,.008,-.69,-.1,1.25,5.85);
  sphere(2.7*Math.cos(.1),-.67-2.7*Math.sin(.1)*Math.sin(.12),2.7*Math.sin(.1)*Math.cos(.12),.055,pale);
  sphere(3.05*Math.cos(1.25),-.69+3.05*Math.sin(1.25)*Math.sin(.1),3.05*Math.sin(1.25)*Math.cos(.1),.04,pale);
  let modelUniform,viewUniform;
  if(gl){gl.useProgram(program);const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(mesh),gl.STATIC_DRAW);
  for(const[name,size,offset]of[['aPosition',3,0],['aNormal',3,3],['aColor',3,6],['aMetal',1,9]]){
    const location=gl.getAttribLocation(program,name);gl.enableVertexAttribArray(location);gl.vertexAttribPointer(location,size,gl.FLOAT,false,40,offset*4);
  }
  modelUniform=gl.getUniformLocation(program,'uModel');viewUniform=gl.getUniformLocation(program,'uViewProjection');}
  const eye=[5.7,4.1,7.2],target=[0,.8,0];if(gl)gl.uniform3fv(gl.getUniformLocation(program,'uEye'),eye);
  const multiply=(a,b)=>{const out=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)out[c*4+r]+=a[k*4+r]*b[c*4+k];return out;};
  function camera(aspect){
    const z=unit(sub(eye,target)),x=unit(cross([0,1,0],z)),y=cross(z,x),dot=(a,b)=>a.reduce((v,n,i)=>v+n*b[i],0);
    const view=new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1]);
    const f=1/Math.tan(.65/2),near=.1,far=80;
    const projection=new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(far+near)/(near-far),-1,0,0,2*far*near/(near-far),0]);
    return multiply(projection,view);
  }
  // Perspective-projected triangles keep the sculpture interactive without GPU support.
  const triangles=[];
  if(context)for(let i=0;i<mesh.length;i+=30)triangles.push({points:[mesh.slice(i,i+3),mesh.slice(i+10,i+13),mesh.slice(i+20,i+23)],normal:mesh.slice(i+3,i+6),color:mesh.slice(i+6,i+9),metal:mesh[i+9]});
  const cz=unit(sub(eye,target)),cx=unit(cross([0,1,0],cz)),cy=cross(cz,cx);
  const dot=(a,b)=>a.reduce((v,n,i)=>v+n*b[i],0);
  const rotate=(p,m,position=true)=>[m[0]*p[0]+m[4]*p[1]+m[8]*p[2],m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+(position?m[13]:0),m[2]*p[0]+m[6]*p[1]+m[10]*p[2]];
  let frameImage,zBuffer;
  function drawSoftware(matrix){
    const width=canvas.width,height=canvas.height,f=height/(2*Math.tan(.65/2));
    if(!frameImage || frameImage.width!==width || frameImage.height!==height){frameImage=context.createImageData(width,height);zBuffer=new Float32Array(width*height);}
    const pixels=frameImage.data;pixels.fill(0);zBuffer.fill(0);
    const project=p=>{const relative=sub(p,eye),depth=-dot(cz,relative);return[width/2+dot(cx,relative)*f/depth,height/2-dot(cy,relative)*f/depth,depth];};
    for(const t of triangles){
      const world=t.points.map(p=>rotate(p,matrix)),normal=rotate(t.normal,matrix,false);
      const center=world[0].map((v,i)=>(v+world[1][i]+world[2][i])/3),view=unit(sub(eye,center));
      if(dot(normal,view)<-.01)continue;
      const points=world.map(project);if(points.some(p=>p[2]<.1))continue;
      const light=unit(sub([3,6.5,4],center)),rim=unit(sub([-4,2,-3],center));
      const diffuse=Math.max(0,dot(normal,light)),back=Math.max(0,dot(normal,rim));
      const half=unit(light.map((v,i)=>v+view[i])),spec=Math.pow(Math.max(0,dot(normal,half)),32);
      const fresnel=Math.pow(1-Math.max(0,dot(normal,view)),3);
      const color=t.color.map((v,i)=>{const shine=t.metal?[1,.87,.57][i]:[.62,.75,.69][i];return Math.min(255,Math.round(255*Math.pow(v*(.38+diffuse*.8+back*.26)+shine*(spec*.72+fresnel*.19),.86)));});
      const [a,b,c]=points,den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
      if(Math.abs(den)<.001)continue;
      const minX=Math.max(0,Math.floor(Math.min(a[0],b[0],c[0]))),maxX=Math.min(width-1,Math.ceil(Math.max(a[0],b[0],c[0])));
      const minY=Math.max(0,Math.floor(Math.min(a[1],b[1],c[1]))),maxY=Math.min(height-1,Math.ceil(Math.max(a[1],b[1],c[1])));
      const dx0=(b[1]-c[1])/den,dx1=(c[1]-a[1])/den,za=1/a[2],zb=1/b[2],zc=1/c[2];
      for(let y=minY;y<=maxY;y++){
        let w0=((b[1]-c[1])*(minX+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/den;
        let w1=((c[1]-a[1])*(minX+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/den;
        for(let x=minX;x<=maxX;x++,w0+=dx0,w1+=dx1){
          const w2=1-w0-w1;if(w0<-.00001||w1<-.00001||w2<-.00001)continue;
          const depth=w0*za+w1*zb+w2*zc,index=y*width+x;
          if(depth<=zBuffer[index])continue;
          zBuffer[index]=depth;const pixel=index*4;pixels[pixel]=color[0];pixels[pixel+1]=color[1];pixels[pixel+2]=color[2];pixels[pixel+3]=255;
        }
      }
    }
    context.putImageData(frameImage,0,0);
    const shadow=project([0,-.72,0]);context.save();context.globalCompositeOperation='destination-over';context.translate(shadow[0],shadow[1]);context.scale(1,.28);
    const gradient=context.createRadialGradient(0,0,0,0,0,width*.37);gradient.addColorStop(0,'rgba(0,0,0,.6)');gradient.addColorStop(1,'rgba(0,0,0,0)');context.fillStyle=gradient;context.beginPath();context.arc(0,0,width*.37,0,Math.PI*2);context.fill();context.restore();
  }
  let yaw=-.14,targetYaw=-.14,pitch=0,targetPitch=0,dragging=false,lastX=0,frame=0,lastTime=0,lastPaint=0,elapsed=0,inView=true;
  if(gl){gl.enable(gl.DEPTH_TEST);gl.clearColor(0,0,0,0);}
  function draw(time){
    frame=0;
    if(context && time-lastPaint<32 && !motionPaused){frame=requestAnimationFrame(draw);return;}
    lastPaint=time;
    if(!document.hidden && inView){
      if(!motionPaused && lastTime)elapsed+=Math.min((time-lastTime)/1000,.05);
      yaw+=(targetYaw-yaw)*.06;pitch+=(targetPitch-pitch)*.06;
      const drift=motionPaused?0:Math.sin(elapsed*.23)*.12;
      const angle=yaw+drift,c=Math.cos(angle),s=Math.sin(angle),p=pitch+(motionPaused?0:Math.sin(elapsed*.3)*.012),cp=Math.cos(p),sp=Math.sin(p);
      const rotation=new Float32Array([c,0,-s,0,s*sp,cp,c*sp,0,s*cp,-sp,c*cp,0,0,motionPaused?0:Math.sin(elapsed*.7)*.055,0,1]);
      if(gl){gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.uniformMatrix4fv(modelUniform,false,rotation);gl.drawArrays(gl.TRIANGLES,0,mesh.length/10);}
      else drawSoftware(rotation);
    }
    lastTime=time;
    if(!document.hidden && inView && (!motionPaused || Math.abs(targetYaw-yaw)>.0001 || Math.abs(targetPitch-pitch)>.0001))frame=requestAnimationFrame(draw);
  }
  function requestDraw(){if(!frame)frame=requestAnimationFrame(draw);}
  function resize(){
    const bounds=canvas.getBoundingClientRect();if(!bounds.width||!bounds.height)return;
    const ratio=Math.min(devicePixelRatio||1,gl?1.7:1);canvas.width=Math.round(bounds.width*ratio);canvas.height=Math.round(bounds.height*ratio);
    if(gl){gl.viewport(0,0,canvas.width,canvas.height);gl.uniformMatrix4fv(viewUniform,false,camera(bounds.width/bounds.height));}
    requestDraw();
  }
  canvas.addEventListener('pointerdown',event=>{dragging=true;lastX=event.clientX;canvas.setPointerCapture(event.pointerId);});
  canvas.addEventListener('pointermove',event=>{
    if(dragging){targetYaw+=(event.clientX-lastX)*.009;lastX=event.clientX;requestDraw();}
    else if(event.pointerType==='mouse' && !motionPaused){const b=canvas.getBoundingClientRect();targetPitch=(event.clientY-b.top-b.height/2)/b.height*.11;requestDraw();}
  });
  const stopDrag=()=>{dragging=false;};canvas.addEventListener('pointerup',stopDrag);canvas.addEventListener('pointercancel',stopDrag);canvas.addEventListener('lostpointercapture',stopDrag);
  canvas.addEventListener('keydown',event=>{if(event.key==='ArrowLeft'||event.key==='ArrowRight'){event.preventDefault();targetYaw+=event.key==='ArrowLeft'?-.3:.3;requestDraw();}});
  canvas.addEventListener('webglcontextlost',event=>{event.preventDefault();cancelAnimationFrame(frame);frame=0;useFallback();});
  window.addEventListener('resl-motion-change',()=>{lastTime=0;requestDraw();});
  window.addEventListener('resl-view-change',()=>{inView=document.body.dataset.page==='home';if(inView)resize();else{cancelAnimationFrame(frame);frame=0;lastTime=0;}});
  document.addEventListener('visibilitychange',()=>{if(document.hidden){cancelAnimationFrame(frame);frame=0;lastTime=0;}else requestDraw();});
  if('ResizeObserver' in window)new ResizeObserver(resize).observe(canvas);else window.addEventListener('resize',resize);
  if('IntersectionObserver' in window)new IntersectionObserver(entries=>{inView=entries[0].isIntersecting && document.body.dataset.page==='home';if(inView){lastTime=0;requestDraw();}else{cancelAnimationFrame(frame);frame=0;lastTime=0;}}).observe(canvas);
  resize();
}
