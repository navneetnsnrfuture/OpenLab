/** Bounded static Dockerfile and pasted response-header review. Never execute, fetch or expose input values. */
const MAX_FINDINGS=80;
function limitedLines(text,byteLimit,lineLimit,label){
  if(typeof text!=="string"||text.length>byteLimit||new TextEncoder().encode(text).length>byteLimit)throw new Error(label+" exceeds the allowed size.");
  if(!text.trim())throw new Error("Enter "+label.toLowerCase()+" text.");
  const normalized=text.replace(/\r\n/g,"\n");
  if(normalized.includes("\r")||Array.from(normalized).some(c=>(c.charCodeAt(0)<32&&!["\n","\t"].includes(c))||c.charCodeAt(0)===127)){
    throw new Error(label+" contains unsupported controls.");
  }
  const lines=normalized.split("\n");
  if(lines.length>lineLimit)throw new Error(label+" exceeds the line limit.");
  return lines;
}
function recorder(){
  let count=0;const findings=[];
  return {add(code,severity,title,explanation,recommendation,line=null){
    count++;
    if(findings.length<MAX_FINDINGS)findings.push({code,severity,title,explanation,recommendation,line});
  },result(){return {findings,total_findings:count,findings_truncated:count>MAX_FINDINGS};}};
}

const DOCKER_COMMANDS=new Set(["FROM","RUN","CMD","LABEL","EXPOSE","ENV","ADD","COPY","ENTRYPOINT","VOLUME","USER",
  "WORKDIR","ARG","ONBUILD","STOPSIGNAL","HEALTHCHECK","SHELL","MAINTAINER"]);

function dockerInstructions(lines) {
  const instructions=[];let pending="",start=0,externalFrontend=false;
  for(let i=0;i<lines.length;i++){
    const line=lines[i].trim();
    if(!line)continue;
    if(line.startsWith("#")){
      if(/^#\s*escape\s*=/i.test(line)&&!/^#\s*escape\s*=\s*\\\s*$/i.test(line)){
        throw new Error("Custom Dockerfile escape directives are outside this static review subset.");
      }
      if(/^#\s*syntax\s*=/i.test(line))externalFrontend=true;
      continue;
    }
    if(!pending)start=i+1;
    if(line.endsWith("\\\\"))throw new Error("Ambiguous Dockerfile continuation; use a simple logical instruction.");
    if(line.endsWith("\\")){
      pending+=line.slice(0,-1)+" ";continue;
    }
    const logical=pending+line;pending="";
    const match=/^([A-Za-z]+)\s+(.+)$/.exec(logical);
    const command=match?.[1].toUpperCase();
    if(!match||!DOCKER_COMMANDS.has(command))throw new Error("Unsupported or malformed Dockerfile instruction in this static subset.");
    if(match[2].includes("<<"))throw new Error("Dockerfile heredocs or ambiguous shell redirection are outside this static subset.");
    instructions.push({command,args:match[2],line:start});
    if(instructions.length>200)throw new Error("Dockerfile exceeds 200 logical instructions.");
  }
  if(pending)throw new Error("Incomplete Dockerfile line continuation.");
  return {instructions,externalFrontend};
}

export function reviewDockerfile(text) {
  const lines=limitedLines(text,64*1024,1000,"Dockerfile");
  const {instructions,externalFrontend}=dockerInstructions(lines);
  let stages=0,lastUser=null,lastHealthcheck=false;
  const aliases=new Set(),r=recorder();
  if(externalFrontend)r.add("syntax_frontend","info","Parser frontend directive visible",
    "A Dockerfile syntax directive is visible. Build frontend features and provenance depend on that image.",
    "Review the intended frontend version and trusted build configuration; this tool never pulls it.");
  for(const {command,args,line} of instructions){
    if(command==="FROM"){
      const parts=args.split(/\s+/);
      while(parts[0]?.startsWith("--"))parts.shift();
      if(!parts[0]||parts.length>3||(parts.length!==1&&(parts.length!==3||parts[1].toUpperCase()!=="AS"))){
        throw new Error("Unsupported or malformed FROM instruction in this static subset.");
      }
      const base=parts[0];
      if(base.includes("$")){
        r.add("dynamic_base","review","Dynamic base-image reference",
          "A variable appears in a base-image reference; its resolved image is not known from this text.",
          "Resolve it in the authorized build configuration, verify provenance and consider digest pinning.",line);
      }else if(base.toLowerCase()!=="scratch"&&!aliases.has(base.toLowerCase())&&!/@sha256:[a-f0-9]{64}$/i.test(base)){
        r.add("unpinned_base","review","No visible immutable base-image digest",
          "An external base reference has no visible SHA-256 digest in this text. Tags may change.",
          "Choose a verified digest or controlled update strategy; this is not evidence of a vulnerable base image.",line);
      }
      if(parts.length===3)aliases.add(parts[2].toLowerCase());
      stages++;lastUser=null;lastHealthcheck=false;continue;
    }
    if(!stages&&command!=="ARG")throw new Error("Expected a FROM stage before this Dockerfile instruction.");
    if(command==="USER")lastUser={args,line};
    if(command==="HEALTHCHECK")lastHealthcheck=args.trim().toUpperCase()!=="NONE";
    if(command==="ADD")r.add("add_review","info","ADD instruction visible",
      "ADD has additional archive/source handling semantics compared with COPY.",
      "Confirm the intended behavior and artifact provenance; use COPY when only a straightforward local copy is needed.",line);
    if(command==="COPY"||command==="ADD"){
      const source=args.split(/\s+/).find(part=>!part.startsWith("--"));
      if(source==="."||/^\s*\[\s*"\."\s*,/.test(args)){
        r.add("broad_context","review","Broad build-context copy",
          "A visible copy instruction appears to copy the context root. Context files may be broader than intended.",
          "Review the actual .dockerignore and build context; do not include secrets or unnecessary files.",line);
      }
    }
    if((command==="ARG"||command==="ENV")&&/\b[A-Z0-9_-]*(?:PASSWORD|PASSWD|TOKEN|SECRET|API[_-]?KEY|CREDENTIAL)[A-Z0-9_-]*\b/i.test(args)){
      r.add("sensitive_setting_pattern","review","Potentially sensitive configuration pattern",
        "A credential-like word appears in ARG or ENV text. This does not establish that a secret is present.",
        "Do not embed secrets in images or build arguments; use an appropriate scoped secret mechanism and review artifacts.",line);
    }
    const pipeParts=command==="RUN"?args.split("|"):[];
    if(pipeParts.some((part,index)=>/\b(?:curl|wget)\b/i.test(part)&&/^\s*(?:\/bin\/)?(?:sh|bash)\b/i.test(pipeParts[index+1]??""))){
      r.add("download_pipe_pattern","review","Download-to-shell pattern visible",
        "RUN contains text resembling a downloaded script piped into a shell. Literal shell semantics are not verified.",
        "Review source, checksum/signature, pinned version and build permissions before running it.",line);
    }
    if(command==="ONBUILD")r.add("deferred_build","review","Deferred build instruction",
      "An ONBUILD instruction may run later when another image uses this image as a base.",
      "Review downstream build effects and provenance separately; nothing is run here.",line);
  }
  if(!stages)throw new Error("No FROM stage was found in the Dockerfile.");
  if(lastUser===null){
    r.add("runtime_user_unknown","review","No visible final-stage runtime user",
      "The final stage has no visible USER instruction. The base image or runtime configuration may set one.",
      "Verify the actual runtime UID and apply least privilege where compatible.");
  }else{
    const user=lastUser.args.trim().split(":")[0];
    if(/^0+$/.test(user)||/^root$/i.test(user)){
      r.add("explicit_root_user","review","Explicit final-stage root user",
        "A final-stage USER appears to specify root or UID zero.",
        "Verify whether root is necessary; prefer a compatible unprivileged runtime identity.",lastUser.line);
    }else if(user.includes("$")||/\s/.test(user)){
      r.add("runtime_user_unknown","review","Dynamic final-stage runtime user",
        "The actual final-stage runtime user is not established by this text.",
        "Verify the resolved runtime UID and permissions.",lastUser.line);
    }
  }
  if(!lastHealthcheck)r.add("healthcheck_not_visible","info","No visible final-stage health check",
    "A visible health check is absent or disabled in the final stage. The base image or orchestrator may provide checks.",
    "Review application readiness and liveness in the real deployment context.");
  return {kind:"static_dockerfile_review",instruction_count:instructions.length,stage_count:stages,...r.result(),limitations:[
    "Bounded static text patterns only. Nothing is built, pulled, executed, deployed, scanned against vulnerability feeds, or transmitted.",
    "Review redacted Dockerfiles only. No raw instruction, image, environment value, name or source text is returned.",
    "Build arguments, inherited settings, .dockerignore, shell quoting, image contents, runtime flags and orchestrator policies are unverified.",
    "Findings are review prompts, not vulnerabilities, verified security configuration, or a complete Dockerfile parser."
  ]};
}

const CREDENTIAL_HEADERS=new Set(["authorization","proxy-authorization","cookie","api-key","x-api-key",
  "x-auth-token","x-access-token","x-session-token","authentication-info","proxy-authentication-info"]);
const POLICY_HEADERS=["content-security-policy","content-security-policy-report-only","strict-transport-security",
  "x-content-type-options","x-frame-options","referrer-policy","access-control-allow-origin","access-control-allow-credentials","cache-control"];
const validHeaderName=s=>/^[!#$%&'*+.^_\x60|~0-9A-Za-z-]+$/.test(s);

export function reviewHttpHeaders(text) {
  const lines=limitedLines(text,16*1024,105,"HTTP response headers");
  while(lines.at(-1)==="")lines.pop();
  let status_code=null,start=0;
  if(/^HTTP\//i.test(lines[0]??"")){
    const status=/^HTTP\/(?:1\.[01]|2(?:\.0)?|3(?:\.0)?)\s+([1-5][0-9]{2})(?:[ \t].*)?$/i.exec(lines[0]);
    if(!status)throw new Error("Unsupported or malformed HTTP response status line.");
    status_code=Number(status[1]);start=1;
  }
  const headers=new Map(),cookies=[];
  let count=0;
  for(let i=start;i<lines.length;i++){
    const line=lines[i];
    if(!line||/^[ \t]/.test(line))throw new Error("Paste one response header block only; folded fields or response bodies are not accepted.");
    const colon=line.indexOf(":");
    if(colon<=0||!validHeaderName(line.slice(0,colon)))throw new Error("Malformed response-header field.");
    const name=line.slice(0,colon).toLowerCase();
    const value=line.slice(colon+1).trim();
    if(++count>100)throw new Error("At most 100 response-header fields are accepted.");
    if(CREDENTIAL_HEADERS.has(name))throw new Error("Remove authorization, token and request-cookie headers before local review.");
    if(name==="set-cookie"){
      const parts=value.split(";").map(part=>part.trim());
      const equals=parts[0].indexOf("=");
      if(equals<=0||!/^(?:REDACTED|\[REDACTED\]|<redacted>|synthetic)$/i.test(parts[0].slice(equals+1).trim())){
        throw new Error("Use only synthetic Set-Cookie values or replace each cookie value with REDACTED before review.");
      }
      const attrs=parts.slice(1).map(part=>part.toLowerCase());
      cookies.push({secure:attrs.includes("secure"),httpOnly:attrs.includes("httponly"),
                    sameSite:attrs.some(v=>/^samesite\s*=\s*(?:strict|lax|none)$/.test(v)),
                    sameSiteNone:attrs.some(v=>/^samesite\s*=\s*none$/.test(v))});
    }
    // Keep only allowlisted policy values needed by static rules, never return them.
    if(POLICY_HEADERS.includes(name)){
      if(!headers.has(name))headers.set(name,[]);
      headers.get(name).push(value);
    }
  }
  if(!count)throw new Error("No response-header fields were supplied.");
  const r=recorder(),values=name=>headers.get(name)??[];
  const csp=values("content-security-policy");
  if(!csp.length)r.add("csp_not_visible","review","No visible enforced Content Security Policy",
    "An enforced CSP field is absent from this pasted response. A report-only policy is not the same as enforcement.",
    "For applicable HTML responses, design and test an appropriate CSP. Not every API or non-HTML response needs the same policy.");
  if(csp.some(value=>/(?:^|[\s;])'unsafe-(?:inline|eval)'(?:[\s;]|$)/i.test(value))){
    r.add("csp_unsafe_keyword","review","CSP exception keyword visible",
      "An unsafe-inline or unsafe-eval token appears in a CSP. Nonces, hashes and policy interactions can change effective behavior.",
      "Review the browser-evaluated policy and remove unnecessary exceptions; no exploitable condition is established.");
  }
  if(!values("strict-transport-security").length)r.add("hsts_not_visible","info","No visible Strict Transport Security",
    "This pasted response does not include HSTS; the origin scheme, preload and reverse-proxy behavior are unknown.",
    "For the intended HTTPS origin, verify an appropriate HSTS policy after confirming HTTPS deployment.");
  else if(values("strict-transport-security").some(v=>/(?:^|;)\s*max-age\s*=\s*0+\s*(?:;|$)/i.test(v))){
    r.add("hsts_zero_age","review","HSTS zero max-age visible",
      "The supplied text includes a zero HSTS max-age, which can remove a stored policy.",
      "Confirm whether this is intentional and review the real HTTPS deployment.");
  }
  if(!values("x-content-type-options").some(v=>v.toLowerCase()==="nosniff"))r.add("nosniff_not_visible","info","No visible nosniff directive",
    "A matching X-Content-Type-Options nosniff value is not visible.",
    "Verify appropriate content types and nosniff behavior for applicable responses.");
  const frame=csp.some(v=>/(?:^|;)\s*frame-ancestors(?:\s|$)/i.test(v))||
              values("x-frame-options").some(v=>/^(?:deny|sameorigin)$/i.test(v));
  if(!frame)r.add("frame_policy_not_visible","info","No visible frame embedding restriction",
    "No common frame-ancestors or DENY/SAMEORIGIN field value was identified in the pasted text.",
    "For HTML content, consider intended embedding requirements and verify the effective browser policy.");
  if(!values("referrer-policy").length)r.add("referrer_policy_not_visible","info","No explicit Referrer Policy",
    "No explicit Referrer-Policy header was pasted. Browser defaults or application configuration may apply.",
    "Review intended cross-origin referrer behavior for the actual application.");
  if(!values("cache-control").length)r.add("cache_policy_not_visible","info","No visible explicit cache policy",
    "This pasted block lacks Cache-Control. Actual cache behavior depends on response type and intermediary configuration.",
    "Review cache handling for sensitive/dynamic data and use appropriate policies for public content.");
  if(values("access-control-allow-origin").includes("*")){
    if(values("access-control-allow-credentials").some(v=>v.toLowerCase()==="true")){
      r.add("cors_wildcard_credentials","review","Wildcard origin with credentials requested",
        "The supplied headers combine wildcard origin and credential indication. Browsers generally reject that credentialed combination.",
        "Check the intended credentialed CORS policy with exact approved origins; this combination is not proof of data exposure.");
    }else r.add("cors_wildcard","info","Wildcard cross-origin response policy",
      "A wildcard origin field is visible. It may be intentional for public resources.",
      "Verify that cross-origin reads match the resource's intended audience and actual application authorization.");
  }
  if(POLICY_HEADERS.some(name=>values(name).length>1))r.add("repeated_policy_fields","review","Repeated policy header fields",
    "One or more policy fields occur multiple times. Some combinations are valid, while others are ambiguous or change effective behavior.",
    "Review the actual combined browser/proxy semantics; no duplicate behavior is presumed.");
  if(cookies.some(c=>!c.secure||!c.httpOnly||!c.sameSite))r.add("cookie_attributes_review","review","Redacted cookie attributes require review",
    "At least one redacted Set-Cookie line does not visibly contain all three Secure, HttpOnly and recognized SameSite attributes.",
    "Choose cookie attributes for the cookie's intended use, HTTPS and cross-site flows; absence alone is not proof of exploitation.");
  if(cookies.some(c=>c.sameSiteNone&&!c.secure))r.add("samesite_none_without_secure","review","SameSite=None without visible Secure",
    "A redacted cookie declares SameSite=None without a visible Secure attribute.",
    "Verify browser requirements and the intended cross-site cookie flow.");
  return {kind:"static_http_header_review",header_count:count,status_code,...r.result(),limitations:[
    "Local static review of one pasted HTTP response block. No URL is requested; no TLS, redirects, browser policy enforcement, authentication, CORS behavior or vulnerability is tested.",
    "Only redacted/synthetic input; credential-bearing request headers are rejected and Set-Cookie values require placeholders.",
    "No raw header name/value, cookie data, URL or response body is returned. Result is a generic review aid.",
    "Missing or unusual fields may be intentional or irrelevant to the response. No finding count is a security grade or proof of exploitation."
  ]};
}
