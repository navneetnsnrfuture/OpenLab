"""Bounded source-only release preflight, not secret detector, audit, signing or deployment."""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path

MAX_ASSET = 2 * 1024 * 1024
MAX_TOTAL = 15 * 1024 * 1024
MAX_FILES = 150
ALLOWED = {".html", ".css", ".mjs", ".js", ".json", ".txt", ".svg", ".webp", ".png", ".ico", ".woff2"}
TEXT = {".html", ".css", ".mjs", ".js", ".json", ".txt", ".svg"}
SECRET_MARKERS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\b(?:sk_live_|ghp_|github_pat_)[A-Za-z0-9_]{20,}\b"),
)
class PreflightError(ValueError): pass

STALE_LINK = re.compile(r"https?://(?:www\.)?open\.nsnrfuture\.com(?:[/:?#]|$)|https?://github\.com/navneetnsnrfuture/OpenCostLab(?:[/?#]|$)", re.I)
def validate_brand_links(readme: str, public_html: str, documents=()):
    if "https://openlab.nsnrfuture.com/" not in readme or "https://github.com/navneetnsnrfuture/OpenLab.git" not in readme:
        raise PreflightError("Canonical README link or clone URL missing.")
    if '<link rel="canonical" href="https://openlab.nsnrfuture.com/lab">' not in public_html:
        raise PreflightError("Public canonical metadata changed.")
    if any(STALE_LINK.search(text) for text in (readme, public_html, *documents)):
        raise PreflightError("Removed hostname or repository link remains in current public source/docs.")


def read_bounded(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ASSET:
        raise PreflightError("Missing, linked or oversized expected release file.")
    with path.open("rb") as stream:
        data=stream.read(MAX_ASSET+1)
    if len(data)>MAX_ASSET: raise PreflightError("Oversized release file.")
    return data

def static_assets(root: Path):
    base=root/"public-lab"/"lab"
    if not base.is_dir() or base.is_symlink() or base.parent.is_symlink(): raise PreflightError("Missing or linked public asset root.")
    result=[]; total=0
    for p in sorted(base.rglob("*")):
        rel=p.relative_to(base)
        if any(part.startswith(".") for part in rel.parts) or p.is_symlink(): raise PreflightError("Hidden or linked public asset path.")
        if p.is_dir(): continue
        if p.suffix.lower() not in ALLOWED or any(part.lower() in {"secrets","credentials","private"} for part in rel.parts): raise PreflightError("Unexpected public asset type/name.")
        if len(result)>=MAX_FILES: raise PreflightError("Public asset count exceeds bound.")
        data=read_bounded(p);total+=len(data)
        if total>MAX_TOTAL: raise PreflightError("Public assets exceed size bound.")
        if p.suffix.lower() in TEXT:
            try: txt=data.decode("utf-8")
            except UnicodeError: raise PreflightError("Invalid UTF-8 public source.") from None
            if STALE_LINK.search(txt): raise PreflightError("Removed hostname or repository link remains in public asset.")
            if any(pattern.search(txt) for pattern in SECRET_MARKERS): raise PreflightError("Potential credential marker in public source; inspect locally.")
            if re.search(r"\bNEXT_PUBLIC_[A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|KEY)\b",txt): raise PreflightError("Potential public credential environment binding.")
        result.append({"path":"lab/"+rel.as_posix(),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
    if not any(x["path"]=="lab/index.html" for x in result): raise PreflightError("Missing static entrypoint.")
    return result

def validate_public_config(text: str):
    try: cfg=json.loads(text)
    except json.JSONDecodeError: raise PreflightError("Invalid Vercel config JSON.") from None
    if not isinstance(cfg,dict) or set(cfg)-{"cleanUrls","trailingSlash","redirects","headers"}:
        raise PreflightError("Unexpected public runtime/rewrite configuration.")
    if cfg.get("redirects") != [{"source":"/","destination":"/lab","permanent":True}]:
        raise PreflightError("Unexpected public redirects.")
    try:
        rules=cfg["headers"]
        if len(rules)!=1 or rules[0]["source"]!="/(.*)": raise ValueError()
        headers={h["key"].lower():h["value"] for h in rules[0]["headers"]}
        if len(headers)!=len(rules[0]["headers"]): raise ValueError()
        directives={}
        for raw in headers["content-security-policy"].split(";"):
            part=raw.strip().split()
            if not part or part[0] in directives: raise ValueError()
            directives[part[0]]=set(part[1:])
    except (KeyError,ValueError,TypeError,AttributeError,IndexError): raise PreflightError("Missing/invalid security header policy.") from None
    required={"default-src":{"'self'"},"script-src":{"'self'"},"style-src":{"'self'"},"img-src":{"'self'","data:"},"font-src":{"'self'"},"connect-src":{"https://api.github.com"},"object-src":{"'none'"},"base-uri":{"'none'"},"form-action":{"'none'"},"frame-ancestors":{"'none'"}}
    if directives!=required: raise PreflightError("Public CSP differs from reviewed exact static policy.")
    if headers.get("x-content-type-options")!="nosniff" or headers.get("x-frame-options")!="DENY" or headers.get("permissions-policy")!="camera=(), microphone=(), geolocation=()" or not headers.get("referrer-policy"): raise PreflightError("Missing reviewed public browser headers.")

def validate_local_compose(text: str):
    # Deliberately narrow exact current scaffold checks; Compose runtime smoke independently validates behavior.
    api=re.search(r"(?ms)^  api:\s*\n(.*?)(?=^  web:\s*\n)",text)
    web=re.search(r"(?ms)^  web:\s*\n(.*)$",text)
    if not api or not web: raise PreflightError("Expected local service layout not found.")
    a,w=api.group(1),web.group(1)
    if re.search(r"(?m)^\s+ports:",a) or not re.search(r'(?m)^    expose: \["8000"\]$',a) or not re.search(r'(?m)^    ports: \["127\.0\.0\.1:3000:3000"\]$',w) or "NEXT_TELEMETRY_DISABLED: \"1\"" not in w: raise PreflightError("Local API/loopback network or telemetry baseline changed.")
    for s in (a,w):
        if 'read_only: true' not in s or 'cap_drop: ["ALL"]' not in s or 'security_opt: ["no-new-privileges:true"]' not in s or re.search(r"(?m)^\s+(?:privileged|network_mode|volumes):",s): raise PreflightError("Local container privilege baseline changed.")

def run(root: Path):
    assets=static_assets(root)
    docs=sorted((root/'docs').rglob('*.md'))
    if len(docs)>250: raise PreflightError('Docs count exceeds preflight bound.')
    validate_brand_links(read_bounded(root/'README.md').decode('utf-8'),read_bounded(root/'public-lab/lab/index.html').decode('utf-8'),[read_bounded(path).decode('utf-8') for path in docs])
    config=read_bounded(root/"public-lab"/"vercel.json")
    validate_public_config(config.decode("utf-8"))
    local=read_bounded(root/"compose.yaml")
    validate_local_compose(local.decode("utf-8"))
    api=read_bounded(root/"backend"/"Dockerfile").decode("utf-8")
    web=read_bounded(root/"web"/"Dockerfile").decode("utf-8")
    if "USER 10001" not in api or '"--no-access-log"' not in api or "USER node" not in web: raise PreflightError("Nonroot/log baseline changed.")
    required=["web/package-lock.json","backend/requirements.txt","local-agent/Cargo.lock","local-agent/rust-toolchain.toml"]
    locks=[]
    for rel in required:
        raw=read_bounded(root/rel)
        locks.append({"path":rel,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
    return {"kind":"openlab_source_release_preflight","status":"passed reviewed static checks","canonical_public_url":"https://openlab.nsnrfuture.com/lab","public_assets":assets,"public_config_sha256":hashlib.sha256(config).hexdigest(),"dependency_file_hashes":locks,"limitations":["Exact reviewed configuration checks and narrow common credential marker screen only, not an exhaustive secret scan, penetration test, installed artifact SBOM, independent security audit or signature.","Hashes identify source bytes in this repository, not deployed bytes or provenance signatures. Never infer production safety from this report.","No network, provider call, user files, credentials, deployment or scanning outside the explicit release paths. Existing CI runtime/browser tests are separate."]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1],help="Explicit trusted repository checkout")
    args=parser.parse_args()
    try: report=run(args.root)
    except (PreflightError,OSError,UnicodeError):
        print("Release preflight failed. Inspect the trusted checkout locally; no raw file contents emitted.")
        return 1
    print(json.dumps(report,indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
