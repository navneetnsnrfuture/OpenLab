// Deterministic browser-local search. All entries point to implemented views.
import {catalog} from './catalog.mjs';
import {playbooks,databaseProfiles} from './playbooks.mjs';
import {products} from './wizard-engine.mjs';
import {providers} from './cloud-learning.mjs';
const aliases={ecommerce:'online shop store dukaan दुकान ईकॉमर्स',delivery:'food restaurant zomato खाना खाना डिलीवरी',saas:'software business dashboard saas सॉफ्टवेयर',seo:'website audit SEO search marketing',payments:'payment razorpay checkout भुगतान पेमेंट',video:'video film editing संपादन एडिटिंग',ai:'AI machine learning model कृत्रिम बुद्धिमत्ता',website:'static web site वेबसाइट',mobile:'android ios application मोबाइल ऐप',qr:'vehicle contact QR car वाहन गाड़ी', 'parking-tow':'parking towing tow booking पार्किंग टोइंग',other:'custom अन्य'};
export function buildSearchIndex(){
 const items=[];
 for(const p of products)items.push({kind:'product',title:p.name,detail:p.summary,product:p.key,terms:[...(p.choices||[]),aliases[p.key]||''].join(' ')});
 for(const p of playbooks)items.push({kind:'project',title:p.name,detail:p.summary,project:p.name,terms:[p.category,...p.stack,...p.flow,...p.costs,...p.risks].join(' ')});
 for(const p of providers){items.push({kind:'provider',title:p.name,detail:p.kind+' · '+p.best,provider:p.name,terms:[p.best,p.avoid,p.eligibility,(p.services||[]).map(s=>s[0]).join(' ')].join(' ')});for(const [name,purpose,choose] of p.services||[])items.push({kind:'service',title:name,detail:p.name+' · '+purpose,provider:p.name,service:name,terms:p.name+' '+choose+' '+purpose})}
 for(const t of catalog)items.push({kind:'technology',title:t.name,detail:t.category+' · '+t.purpose,technology:t.name,terms:[t.category,t.guide,t.tradeoff].join(' ')});
 for(const name of Object.keys(databaseProfiles)){const d=databaseProfiles[name];items.push({kind:'database',title:name,detail:'Database profile · '+d.model,database:name,terms:Object.values(d).join(' ')})}
 return items;
}
const normalize=s=>String(s).normalize('NFKC').toLocaleLowerCase('en-US').trim().replace(/\s+/g,' ');
export function searchIndex(index,query,limit=20){if(typeof query!=='string'||query.length>100||!query.trim())return [];const q=normalize(query),words=q.split(' '),max=Math.max(1,Math.min(20,Number.isInteger(limit)?limit:20));return index.map(item=>{const title=normalize(item.title),detail=normalize(item.detail),terms=normalize(item.terms),all=[title,detail,terms].join(' ');if(!words.every(w=>all.includes(w)))return null;let score=title===q?150:title.startsWith(q)?100:title.includes(q)?70:detail.includes(q)?40:10;score+=words.reduce((n,w)=>n+(title.includes(w)?10:0),0);return {...item,score}}).filter(Boolean).sort((a,b)=>b.score-a.score||a.title.localeCompare(b.title)||a.kind.localeCompare(b.kind)).slice(0,max)}
