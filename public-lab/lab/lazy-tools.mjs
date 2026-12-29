/** Same-origin, fixed allowlisted optional modules; no arbitrary dynamic URL or external dependency. */
const paths=Object.freeze({
 finance:['finance.mjs'],scale:['scale-table.mjs'],dataset:['scale-table.mjs','schema-inventory.mjs'],
 toolkit:['developer.mjs'],models:['developer.mjs'],allowance:['budget-scenarios.mjs'],twin:['budget-scenarios.mjs'],
 logs:['observed.mjs'],resource:['observed.mjs'],review:['schema-inventory.mjs','recipe-openapi.mjs','python-review-ui.mjs','stack-review-ui.mjs'],
 recipes:['recipe-openapi.mjs'],plans:['projects.mjs'],prices:['price-reference-ui.mjs'],workload:['workload-assistant-ui.mjs']
});
const promises=new Map(),failures=new Map(),attempts=new Map();
const networkFailure=e=>e instanceof TypeError&&/Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module|Load failed/i.test(e.message);
export function toolNeedsModules(id){return Object.hasOwn(paths,id)}
function fetchModule(path,retry){if(promises.has(path))return promises.get(path);const prior=failures.get(path);if(prior&&(!retry||!networkFailure(prior)))return Promise.reject(prior);const n=retry?(attempts.get(path)||0)+1:0;if(n>2)return Promise.reject(prior||Error('Retry limit reached'));attempts.set(path,n);const url=new URL('./'+path,import.meta.url);if(n)url.searchParams.set('retry',String(n));const p=import(url.href).then(value=>{failures.delete(path);return value},e=>{promises.delete(path);failures.set(path,e);throw e});promises.set(path,p);return p}
export async function ensureToolModules(id,retry=false){if(!toolNeedsModules(id))return {ok:true};try{await Promise.all(paths[id].map(p=>fetchModule(p,retry)));return {ok:true}}catch(e){return {ok:false,retryable:networkFailure(e)&&paths[id].some(p=>failures.has(p)&&(attempts.get(p)||0)<2)}}}
