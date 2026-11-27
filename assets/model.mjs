import {FEATURES, validateApplication} from './validation.mjs?v=acb408dabcaf';
const finite = value => typeof value === 'number' && Number.isFinite(value);
const fail = message => { throw new Error(message); };
const sigmoid = z => z >= 0 ? 1/(1+Math.exp(-z)) : Math.exp(z)/(1+Math.exp(z));
const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);

export function createResearchPredictor(model) {
  if (!model || model.format !== 'resl-calibrated-research-v1' || model.synthetic !== false ||
      model.purpose !== 'noncommercial_academic_research' || model.family !== 'logistic_regression' ||
      !same(model.features, FEATURES)) fail('Unsupported research package');
  const prep = model.preprocessing, estimator = model.estimator, calibration = model.calibration;
  if (!prep || prep.version !== 'mannan-preprocessing-v1' || prep.fit_split !== 'train' ||
      !Number.isInteger(prep.training_count) || prep.training_count < 2) fail('Invalid training preprocessing');
  const names = [];
  for (const field of FEATURES.slice(0,6)) {
    const stat = prep.numeric[field];
    if (!stat || ![stat.median,stat.mean,stat.scale].every(finite) || stat.scale <= 0) fail('Invalid numeric preprocessing');
    names.push(`${field}:scaled`,`${field}:missing`);
  }
  for (const field of FEATURES.slice(6)) {
    const values = prep.categories[field];
    if (!Array.isArray(values) || values.some(v => typeof v !== 'string' || !v) || new Set(values).size !== values.length) fail('Invalid saved categories');
    for (const value of values) names.push(`${field}:value:${[...value].length}:${value}`);
    names.push(`${field}:missing`,`${field}:unknown`);
  }
  if (!same(names,prep.feature_names) || !Array.isArray(estimator.coefficients) ||
      estimator.coefficients.length !== names.length || !estimator.coefficients.every(finite) ||
      !finite(estimator.intercept)) fail('Invalid logistic estimator');
  if (!calibration || calibration.method !== 'sigmoid_on_logit' ||
      ![calibration.slope,calibration.intercept].every(finite) || calibration.slope < 0 ||
      !finite(model.review_cutoff) || model.review_cutoff < 0 || model.review_cutoff > 1) fail('Invalid calibration or cutoff');
  return values => {
    const clean = validateApplication(values), vector = [], groups = [];
    if (clean.dti !== null && clean.dti > 65) fail('dti: outside selected-source bounds (0–65 percent)');
    if (clean.ltv !== null && clean.ltv < 1) fail('ltv: outside selected-source bounds');
    for (const field of FEATURES.slice(0,6)) {
      const value = clean[field], stat = prep.numeric[field];
      vector.push(((value === null ? stat.median : value)-stat.mean)/stat.scale,value === null ? 1 : 0);
      groups.push(field,field);
    }
    for (const field of FEATURES.slice(6)) {
      const value = clean[field], known = prep.categories[field];
      for (const category of known) { vector.push(value === category ? 1 : 0); groups.push(field); }
      vector.push(value === null ? 1 : 0,value !== null && !known.includes(value) ? 1 : 0);
      groups.push(field,field);
    }
    if (!vector.every(finite)) fail('Nonfinite transformed input');
    const z = vector.reduce((total,value,i) => total+value*estimator.coefficients[i],estimator.intercept);
    const raw = sigmoid(z), clipped = Math.min(1-1e-12,Math.max(1e-12,raw));
    const probability = sigmoid(calibration.slope*Math.log(clipped/(1-clipped))+calibration.intercept);
    const terms = Object.fromEntries(FEATURES.map(f => [f,0]));
    vector.forEach((value,i) => { terms[groups[i]] += value*estimator.coefficients[i]*calibration.slope; });
    // Categorical terms are differences from a valid stated reference profile.
    const reference = {loan_purpose:'purchase',occupancy:'primary',property_type:'single_family'};
    for(const [field,value] of Object.entries(reference)) {
      const index=names.indexOf(`${field}:value:${value.length}:${value}`);
      if(index>=0) terms[field]-=estimator.coefficients[index]*calibration.slope;
    }
    return {probability, raw_model_probability:raw, review_priority:probability >= model.review_cutoff,
      review_cutoff:model.review_cutoff, inputs:clean, model_name:model.model_name,
      missing_fields:FEATURES.filter(f => clean[f] === null),
      outside_training_ranges:Object.entries(model.training_ranges).filter(([f,b]) => clean[f] !== null && (clean[f] < b[0] || clean[f] > b[1])).map(([f]) => f),
      associations:Object.entries(terms).sort((a,b) => Math.abs(b[1])-Math.abs(a[1])).slice(0,4),
      lending_decision:null, input_provenance:'fictional demonstration',
      warning:'Later-vintage calibration failed: this is not a reliable individual default probability.',
      scope:model.population};
  };
}

export async function loadResearchDemo() {
  const root = new URL('../',import.meta.url);
  const responses = await Promise.all(['manifest.json','demo.json','model.json','study.json'].map(name => fetch(new URL(name,root),{cache:'no-store'})));
  if (responses.some(response => !response.ok)) fail('The research files could not be loaded. Refresh and try again.');
  const [manifest,configuration,bytes,study] = await Promise.all([responses[0].json(),responses[1].json(),responses[2].arrayBuffer(),responses[3].json()]);
  if (manifest.format !== 'resl-browser-research-v1' || manifest.synthetic !== false || !/^[0-9a-f]{64}$/.test(manifest.model_file_sha256 || '')) fail('Invalid research manifest');
  const digest = await crypto.subtle.digest('SHA-256',bytes);
  const actual = Array.from(new Uint8Array(digest),b => b.toString(16).padStart(2,'0')).join('');
  if (actual !== manifest.model_file_sha256) fail('Research model checksum mismatch');
  const model = JSON.parse(new TextDecoder().decode(bytes));
  return {configuration,study,model,predict:createResearchPredictor(model)};
}
