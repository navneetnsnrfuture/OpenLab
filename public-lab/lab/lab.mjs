import {estimate,formatCents} from './calculation.mjs';
const phases=[
['Knowledge & transparent cost workspace','Verified starter','Compare tools, enter rates, import a local invoice.'],
['Billing intelligence','Verified local starter','Analyze costs and trends from normalized billing exports.'],
['Project & database playbooks','Verified local starter','Select project-specific technology and operational trade-offs.'],
['Static supply-chain & config review','Verified local starter','Safe, bounded manifest analysis without executing code.'],
['Database manager & query planning','Planned','Read-only diagnostics and optimization guidance.'],
['Rate library & alternatives','Planned','Compare user-verified rates and equivalent products.'],
['Architecture digital twin & what-if','Planned','Model costs, dependencies and runtime scenarios.'],
['Cloud credits & provider alternatives','Planned','Official eligibility and self-hosted alternatives.'],
['Local reporting & persistence','Partial','Local SQLite CLI and exports exist; expansion planned.'],
['Repository inventory & scanner','Partial','Public GitHub metadata/search exists; static file analysis planned.'],
['Deploy & migration planning','Planned','Dry-run checklists and rollback planning.'],
['Local agent & credential isolation','Planned','Scoped read-only local agents; v0.1 AWS CLI only.'],
['Policy & automation previews','Planned','Simulate policies without resource mutations.'],
['Community recipes & extension catalog','Planned','Reviewed declarative recipes, provenance and licensing.'],
['Production readiness & security review','Planned','Independent review and hosting security gate.']];
const list=document.getElementById('phases');phases.forEach(([name,status,description],i)=>{const article=document.createElement('article');article.className='phase'+(i<4?' verified':'');const s=document.createElement('span');s.className='status';s.textContent=status;const title=document.createElement('strong');title.textContent='Phase '+(i+1)+' · '+name;const p=document.createElement('p');p.textContent=description;article.append(s,title,p);list.append(article)});
const value=(id)=>document.getElementById(id).value;
const fields=['total','variable','fixed-result'];document.getElementById('calculate').addEventListener('click',()=>{const error=document.getElementById('error');try{const r=estimate({rate:value('rate'),hours:value('hours'),count:value('count'),fixed:value('fixed')});error.textContent='';[r.total,r.variable,r.fixed].forEach((v,i)=>{document.getElementById(fields[i]).textContent=formatCents(v,value('currency'))})}catch(e){error.textContent=e.message;fields.forEach(id=>{document.getElementById(id).textContent='—'})}});
