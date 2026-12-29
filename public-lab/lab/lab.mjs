import {estimate,formatCents} from './calculation.mjs';
const phases=[
['Knowledge & transparent cost workspace','Verified starter','Compare tools, enter rates, import a local invoice.'],
['Billing intelligence','Verified local starter','Analyze costs and trends from normalized billing exports.'],
['Project & database playbooks','Verified local starter','Select project-specific technology and operational trade-offs.'],
['Static supply-chain & config review','Verified local starter','Safe, bounded manifest analysis without executing code.'],
['Database manager & query planning','Verified bounded local starter','Read-only diagnostics and optimization guidance.'],
['Rate library & alternatives','Verified bounded local starter','Compare user-verified rates and equivalent products.'],
['Architecture digital twin & what-if','Verified bounded local starter','Model costs, dependencies and runtime scenarios.'],
['Cloud credits & provider alternatives','Verified bounded local starter','Official eligibility and self-hosted alternatives.'],
['Local reporting & persistence','Partial','Local SQLite CLI, exports and verified session report shelf; broader persistence partial.'],
['Repository inventory & scanner','Partial','Public GitHub metadata/search exists; static file analysis planned.'],
['Deploy & migration planning','Verified bounded local starter','Dry-run checklists and rollback planning.'],
['Local agent & credential isolation','Planned','Scoped read-only local agents; v0.1 AWS CLI only.'],
['Policy & automation previews','Verified bounded local starter','Simulate policies without resource mutations.'],
['Community recipes & extension catalog','Verified bounded local starter','Reviewed declarative recipes, provenance and licensing.'],
['Production readiness & security review','Planned','Independent review and hosting security gate.']];
const list=document.getElementById('phases');phases.forEach(([name,status,description],i)=>{const article=document.createElement('article');article.className='phase'+(status.startsWith('Verified')?' verified':'');const s=document.createElement('span');s.className='status';s.textContent=status;const title=document.createElement('strong');title.textContent='Phase '+(i+1)+' · '+name;const p=document.createElement('p');p.textContent=description;article.append(s,title,p);list.append(article)});
const value=(id)=>document.getElementById(id).value;
const fields=['total','variable','fixed-result'];document.getElementById('calculate').addEventListener('click',()=>{const error=document.getElementById('error');try{const r=estimate({rate:value('rate'),hours:value('hours'),count:value('count'),fixed:value('fixed')});error.textContent='';[r.total,r.variable,r.fixed].forEach((v,i)=>{document.getElementById(fields[i]).textContent=formatCents(v,value('currency'))})}catch(e){error.textContent=e.message;fields.forEach(id=>{document.getElementById(id).textContent='—'})}});

const themeButton=document.getElementById('theme-toggle');function setTheme(light){document.documentElement.dataset.theme=light?'light':'dark';themeButton.setAttribute('aria-pressed',String(light));themeButton.setAttribute('aria-label',light?'Switch to dark theme':'Switch to light theme');themeButton.textContent=light?'Dark theme':'Light theme'}setTheme(window.matchMedia('(prefers-color-scheme: light)').matches);themeButton.addEventListener('click',()=>setTheme(document.documentElement.dataset.theme!=='light'));
