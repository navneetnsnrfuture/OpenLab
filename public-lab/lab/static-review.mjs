import {parseValidatedJson} from './devtools-json.mjs';
// Browser-local static analysis only. No filesystem, network, evaluation or package installation.
const MAX=256*1024;
const safeName=/^(?:@[a-z0-9._-]+\/)?[a-z0-9._-]{1,214}$/i;
function limit(text){if(typeof text!=="string"||text.length===0||new TextEncoder().encode(text).length>MAX)throw Error("Input must be nonempty and at most 256 KiB.")}
function object(value){return value!==null&&typeof value==="object"&&!Array.isArray(value)}
function parseJson(text){limit(text);let data;try{data=parseValidatedJson(text,MAX)}catch{throw Error("Invalid, duplicate-key or oversized JSON manifest; no content was executed.")}if(!object(data))throw Error("Expected a JSON object.");return data}
const entry=(id,level,title,action,count)=>({id,level,title,action,count});
function summary(kind,counts,findings){return {kind,counts,findings,assumptions:["Static screening of user-provided text only; no remote fetch, code execution, vulnerability database or installed dependency verification.","No raw scripts, URL credentials or potential secret values are included in the report.","A missing finding is not evidence of safety. Review actual code, lockfile provenance, license and production configuration."]}}
export function reviewManifest(manifestText,lockText=""){
 const manifest=parseJson(manifestText);const lock=lockText.trim()?parseJson(lockText):null;const dependencies=new Map();let unsafeNames=0,external=0,unpinned=0,invalidSpec=0,duplicate=0,prod=0,dev=0;const findings=[];
 for(const group of ["dependencies","devDependencies","optionalDependencies","peerDependencies"]){if(manifest[group]!==undefined&&!object(manifest[group]))throw Error("Dependency groups must be JSON objects.");
  for(const [name,spec] of Object.entries(manifest[group]||{})){if(dependencies.size>=5000)throw Error("Manifest exceeds 5,000 dependency names.");if(dependencies.has(name))duplicate++;dependencies.set(name,group);if(group==="dependencies")prod++;if(group==="devDependencies")dev++;if(!safeName.test(name))unsafeNames++;if(typeof spec!=="string"||spec.length>4096){invalidSpec++;continue}if(/^(?:git\+|https?:|git:|github:|file:|link:|workspace:|ssh:)|^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+/.test(spec))external++;if(/^[*~^]|\b(?:latest|next|canary)\b|[xX*]|\|\||[<>]/.test(spec))unpinned++}
 }
 if(unsafeNames||invalidSpec)findings.push(entry("manifest-invalid-dep","review","Unexpected dependency name or version format","Inspect the manifest manually; unsupported values were not resolved.",unsafeNames+invalidSpec));
 if(external)findings.push(entry("manifest-external-source","review","External or local dependency references","Verify the source, commit pin, integrity and license; never install untrusted code.",external));
 if(unpinned)findings.push(entry("manifest-version-range","info","Version ranges or tags present","Use a verified lockfile and npm ci for reproducible installs; a version range alone is not a vulnerability.",unpinned));
 if(duplicate)findings.push(entry("manifest-duplicate-groups","info","Dependencies appear in multiple groups","Review intended production/development/peer scope.",duplicate));
 if(!Object.hasOwn(manifest,"license")||typeof manifest.license!=="string")findings.push(entry("manifest-license","info","No string license declaration","Confirm actual source and dependency license obligations before redistribution.",1));
 if(!manifest.engines)findings.push(entry("manifest-runtime","info","No engines declaration","Document the supported production runtime and test that version.",1));
 if(manifest.scripts!==undefined&&!object(manifest.scripts))throw Error("Scripts must be a JSON object.");
 const scripts=Object.entries(manifest.scripts||{});if(scripts.length>300)throw Error("Too many scripts.");
 let lifecycle=0,remoteExec=0,secretLike=0;
 for(const [key,value] of scripts){if(typeof value!=="string"||value.length>16000)throw Error("Script values must be bounded strings.");if(/^(preinstall|install|postinstall|prepare|prepublish|prepack)$/i.test(key))lifecycle++;if(/(?:curl|wget)\b[^\n|;]*\|\s*(?:sh|bash|zsh|powershell)|(?:eval|Invoke-Expression)\b/i.test(value))remoteExec++;if(/\b(?:PASSWORD|SECRET|TOKEN|API_KEY|PRIVATE_KEY)\s*=\s*[^\s$\{]+/i.test(value))secretLike++}
 if(lifecycle)findings.push(entry("manifest-lifecycle","review","Install/publish lifecycle scripts present","Read these scripts before install; sandbox dependency evaluation and disable lifecycle scripts when appropriate.",lifecycle));
 if(remoteExec)findings.push(entry("manifest-remote-script","review","Potential remote-shell or evaluation pattern","Avoid running fetched scripts without verifying source and integrity.",remoteExec));
 if(secretLike)findings.push(entry("manifest-secret-pattern","review","Possible literal secret assignment in scripts","Inspect privately. Remove and rotate any real exposed credential. The report does not retain values.",secretLike));
 if(!lock)findings.push(entry("manifest-lock-missing","review","No lockfile supplied","Without lockfile evidence the resolved dependency graph cannot be checked.",1));
 else{
  if(!object(lock.packages))findings.push(entry("manifest-lock-unsupported","review","Lockfile package inventory missing","Only npm package-lock object inventory is supported; use the correct lock version.",1));
  else{const entries=Object.entries(lock.packages);if(entries.length>5000)throw Error("Lockfile exceeds 5,000 package entries.");let missingIntegrity=0,nonRegistry=0;
   for(const [path,p] of entries){if(path===""||!object(p)||p.link)continue;if(typeof p.resolved==="string"&&!/^https:\/\/registry\.npmjs\.org\//.test(p.resolved))nonRegistry++;if(typeof p.resolved==="string"&&/^https?:/.test(p.resolved)&&typeof p.integrity!=="string")missingIntegrity++}
   if(nonRegistry)findings.push(entry("lock-non-registry","review","Lockfile contains non-default source references","Confirm each registry/source intentionally trusted; no lock URLs are displayed.",nonRegistry));
   if(missingIntegrity)findings.push(entry("lock-integrity","review","Some resolved HTTP packages lack integrity metadata","Review lockfile and package provenance, especially externally resolved archives.",missingIntegrity));
   const root=lock.packages[""];if(object(root)){let mismatch=0;for(const group of ["dependencies","devDependencies","optionalDependencies","peerDependencies"]){const a=object(manifest[group])?manifest[group]:{},b=object(root[group])?root[group]:{};for(const name of new Set([...Object.keys(a),...Object.keys(b)])){if(a[name]!==b[name])mismatch++}}if(mismatch)findings.push(entry("lock-root-mismatch","review","Top-level manifest/lock specification mismatch","Regenerate the lockfile from a trusted environment only after reviewing dependency changes.",mismatch));}
   else findings.push(entry("lock-root-missing","review","Lockfile root manifest missing","Cannot establish top-level spec consistency.",1));
  }
 }
 return summary("static_manifest_review",{unique_dependencies:dependencies.size,production_dependencies:prod,development_dependencies:dev,script_count:scripts.length,lock_supplied:!!lock},findings);
}
export function reviewDockerfile(text){
 limit(text);const binary=/\u0000/.test(text);if(binary)throw Error("Expected plain text Dockerfile.");const lines=text.split(/\r?\n/);if(lines.length>5000)throw Error("Dockerfile exceeds 5,000 lines.");
 // Normalize only obvious line continuations; report heuristic patterns, not Docker syntax validation.
 const instructions=text.replace(/\\\r?\n/g," ").split(/\r?\n/).map(s=>s.trim()).filter(s=>s&&!s.startsWith("#"));let stages=0,floating=0,privilege=0,source=0,download=0,secret=0,copy=0,finalUser=null;
 for(const line of instructions){const match=/^(\w+)\s+(.+)$/i.exec(line);if(!match)continue;const op=match[1].toUpperCase(),args=match[2];
  if(op==="FROM"){stages++;finalUser=null;const image=args.split(/\s+/).find(x=>!x.startsWith("--"))||"";if(!image.includes("@sha256:")&&(!image.includes(":")||/:latest$/i.test(image)||image.includes("$")))floating++}
  if(op==="USER")finalUser=args;
  if(op==="ADD"&&/https?:\/\//i.test(args))source++;
  if(op==="COPY"&&/(^|\s)\.\s+\.?\/?\s*$/.test(args))copy++;
  if((op==="ARG"||op==="ENV")&&/\b(?:PASSWORD|SECRET|TOKEN|API_KEY|PRIVATE_KEY)\b/i.test(args))secret++;
  if(op==="RUN"){if(/(?:curl|wget)\b[^|]*\|\s*(?:sh|bash)|\beval\b/i.test(args))download++;if(/chmod\s+(?:-R\s+)?777\b|--privileged\b|\/var\/run\/docker\.sock/i.test(args))privilege++}
 }
 const findings=[];if(!stages)findings.push(entry("docker-no-from","review","No FROM instruction found","Confirm this is a valid Dockerfile; parser is heuristic.",1));
 if(floating)findings.push(entry("docker-floating-base","review","Floating or variable base references","Pin maintained image versions/digests with automated security update review.",floating));
 if(!finalUser||/^(root|0)(?::|\s|$)/i.test(finalUser))findings.push(entry("docker-root-user","review","Final stage has no explicit non-root user","Verify inherited image user and set a least-privilege runtime UID where compatible.",1));
 if(source||download)findings.push(entry("docker-remote-script","review","Remote ADD or remote-shell pattern","Review source integrity; avoid unverified network code execution in builds.",source+download));
 if(copy)findings.push(entry("docker-copy-context","info","Broad build-context COPY","Review .dockerignore, avoid keys and local credentials in context.",copy));
 if(secret)findings.push(entry("docker-secret-env","review","Potential secret-named ARG or ENV","Do not bake real secrets into image layers; use scoped runtime injection or reviewed secret mounts.",secret));
 if(privilege)findings.push(entry("docker-privilege","review","Potential overly broad permissions or privileged pattern","Review file modes/capabilities and avoid mounting the host Docker socket.",privilege));
 return summary("static_dockerfile_review",{stage_count:stages,instruction_count:instructions.length},findings);
}
