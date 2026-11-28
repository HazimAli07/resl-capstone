// Shared strict input normalization for browser research inference.
export const FEATURES = ['credit_score','dti','ltv','original_balance','original_rate','original_term','loan_purpose','occupancy','property_type'];
const NUMERIC = FEATURES.slice(0,6), CATEGORICAL = FEATURES.slice(6);
const CATEGORIES = {loan_purpose:['purchase','cash_out','refinance'],occupancy:['primary','second_home','investment'],property_type:['single_family','condo','cooperative','manufactured','pud']};
const BOUNDS = {credit_score:[300,850],dti:[0,998],ltv:[0,998],original_balance:[0,Infinity],original_rate:[0,100],original_term:[1,600]};
const SENTINELS = {credit_score:[9999],dti:[999],ltv:[999]};
const same = (a,b) => JSON.stringify(a)===JSON.stringify(b);
const keysEqual = (value,expected) => value && typeof value==='object' && !Array.isArray(value) && same(Object.keys(value).sort(),[...expected].sort());
const fail = message => {throw new Error(message);};

function numericValue(field,value) {
  if(value===null || value===undefined || (typeof value==='string' && !value.trim())) return null;
  if(typeof value==='boolean' || !['string','number'].includes(typeof value)) fail(`${field}: expected a number`);
  if(typeof value==='string' && !/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(value.trim())) fail(`${field}: expected a decimal number`);
  const number=Number(value);
  if(!Number.isFinite(number)) fail(`${field}: nonfinite value`);
  if((SENTINELS[field]||[]).includes(number)) return null;
  const [low,high]=BOUNDS[field];
  if(number<low || number>high) fail(`${field}: outside normalized interface bounds`);
  if(field==='original_balance' && number===0) fail('original_balance must be positive');
  if(['credit_score','original_term'].includes(field) && !Number.isInteger(number)) fail(`${field}: expected an integer`);
  return number;
}

export function validateApplication(values) {
  if(!keysEqual(values,FEATURES)) fail('Application must contain exactly the nine eligible inputs');
  const clean={};
  for(const field of NUMERIC) clean[field]=numericValue(field,values[field]);
  for(const field of CATEGORICAL) {
    const value=values[field]===null || values[field]===undefined ? null : String(values[field]).trim() || null;
    if(value!==null && !CATEGORIES[field].includes(value)) fail(`${field}: unreviewed category code`);
    clean[field]=value;
  }
  return clean;
}

