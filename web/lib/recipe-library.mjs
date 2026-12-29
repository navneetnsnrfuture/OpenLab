import {validateRecipe} from "./planning-helpers.mjs";import {formatJson} from "./devtools.mjs";
const rows=[
  [
    "first-project",
    "Build first project",
    "Start",
    "Build a small web app with minimal scope.",
    "docs/project-deployment-recipes.md",
    [
      "Choose one real product use case and list expected active users and actual workload assumptions.",
      "Use Build My Project and compare equivalent manually verified rates without assuming free eligibility.",
      "Select source-linked hosting walkthrough and note uncovered capabilities separately.",
      "Prototype local with synthetic data, make a tested backup and reviewed release plan."
    ]
  ],
  [
    "zero-budget",
    "Zero-budget planning",
    "Cost",
    "Verify recurring allowances and credits.",
    "docs/allowance-planning.md",
    [
      "Set a zero or custom monthly budget and same-currency verified equivalent workload.",
      "Check provider commercial-use terms, region, account eligibility, fixed fees, overages and tax separately.",
      "Enter confirmed recurring allowance and overage rates, otherwise leave unknown.",
      "Treat verified one-time credit as one selected month only, recheck after expiry."
    ]
  ],
  [
    "billing-review",
    "Observed cloud bill review",
    "Cost",
    "Reconcile actual sanitized billing export.",
    "docs/phase-2-billing-intelligence.md",
    [
      "Use an authorized invoice export, preserve exact currency and billed period, redact private identifiers.",
      "Map actual header semantics; choose gross/net/amortized basis deliberately and avoid duplicated total and component charges.",
      "Review missing periods, credits, cost hotspots and declared budgets without inferring unknown values.",
      "Reconcile modeled/normalized records against original bill and confirm any proposed spend change separately."
    ]
  ],
  [
    "resource-review",
    "Resource cost review",
    "Cost",
    "Use observed utilization before resizing.",
    "docs/bulk-resource-review.md",
    [
      "Collect measured CPU/RAM averages and peaks plus runtime hours and actual monthly cost.",
      "Review zero/missing values and observation coverage before low-utilization candidates.",
      "Check disk/network bottlenecks, failover, workload peaks and contractual costs against load tests.",
      "Only compare equivalent replacement cost from source/region/date; no automatic changes."
    ]
  ],
  [
    "private-lms",
    "Learning app or SaaS access design",
    "Product",
    "Role-aware school/customer records.",
    "docs/phase-03-playbooks.md",
    [
      "Define teacher/student/admin or tenant roles with synthetic records and least privilege.",
      "Separate private files, tenant ownership, consent and authentication from public frontend.",
      "Measure storage/requests/database workload and test actor-specific permissions.",
      "Verify data deletion/retention, backup restore, accessibility and mobile end-to-end flow before release."
    ]
  ],
  [
    "qr-market",
    "Vehicle QR and parking/tow prototype",
    "Product",
    "Privacy-preserving account and booking lifecycle.",
    "docs/project-deployment-recipes.md",
    [
      "Build synthetic sticker IDs and public QR lookup without owner direct phone or address exposure.",
      "Separate owner/vendor/assistant/driver roles, authorization and duplicate-scan/booking guards.",
      "Test consented location and masked-contact/tow lifecycle in isolated fixtures, no real calls or dispatch.",
      "Price actual telephony/maps/payment services separately; no emergency safety guarantee or live dispatch before approval."
    ]
  ],
  [
    "payments",
    "Payment integration review",
    "Product",
    "No raw card data; test-only workflow.",
    "docs/project-deployment-recipes.md",
    [
      "Use payment provider test mode and synthetic orders only.",
      "Create server-authorized order IDs, validate callback/webhook signature server-side and confirm capture status.",
      "Make fulfillment idempotent; reconcile records and protect sensitive data. Do not store raw card details.",
      "Review fees, refund policy, security, legal/compliance and explicit approval before real payments."
    ]
  ],
  [
    "safe-db",
    "Database migration review",
    "Database",
    "Validate before/proposed logical changes and recovery.",
    "docs/schema-diff.md",
    [
      "Inspect trusted local metadata or authorized sanitized sample; compare logical schema manifests.",
      "Review potential breaking table, type, nullability, PK/index/FK differences; do not infer renames.",
      "Test exact target dialect/conversions, data integrity and restore on isolated synthetic/authorized copy.",
      "Plan downtime/rollback and get explicit approval; never automatically execute live migration."
    ]
  ],
  [
    "dependency-check",
    "Dependency inventory review",
    "Security",
    "Component inventory and public advisory evidence.",
    "docs/dependency-inventory.md",
    [
      "Inspect sanitized own npm manifest and lockfile; keep private package metadata and credentials out.",
      "Review omitted/ambiguous entries and unsigned component-only BOM against actual built artifact.",
      "Use only independently acquired public advisory data; exact OSV listed-version match is limited and no matches never means safe.",
      "Require independently reviewed dependencies, provenance, full SBOM and appropriate security testing before production."
    ]
  ],
  [
    "observed-logs",
    "Observed performance review",
    "Developer",
    "Understand sample latency and HTTP errors.",
    "docs/log-sample-monitoring.md",
    [
      "Collect a bounded sanitized sample using generic service labels, UTC timestamp, status and duration.",
      "Review date coverage, counts and nearest-rank latency percentiles; assess 4xx/5xx separately.",
      "Do not infer uptime or completeness from sample records alone.",
      "Test relevant workloads and compare equivalent observed periods before any tuning."
    ]
  ],
  [
    "local-hardware",
    "Personal cloud and AI memory estimate",
    "Cost",
    "Measure workload and local hardware energy.",
    "docs/phase-personal-business-ai.md",
    [
      "Measure average system watts and runtime with your own authorized hardware and verified electricity tariff.",
      "Enter incremental internet/storage/hardware allocation and fixed expenses, unknowns blank.",
      "Use parameter-weight lower bound and actual model runtime tests; memory fit/latency not guaranteed.",
      "Compare manually sourced equivalent hosted rates and local measured workload before spending."
    ]
  ],
  [
    "video-edit",
    "Local video editing workflow",
    "Creative",
    "Use authorized media and open tooling.",
    "docs/openedit-agent-use-case.md",
    [
      "Work with authorized media copies; keep face/voice and private footage local unless explicit consent.",
      "Review FFmpeg/editor/timeline tools and codec support; use proxies and measure render/transcript cost.",
      "Choose supported small models only after actual VRAM/runtime tests; use CPU/proxy fallback if needed.",
      "Inspect output quality, privacy/rights and final export before sharing; no autonomous editing execution."
    ]
  ]
];
export const curatedRecipeCategories=["All",...new Set(rows.map(r=>r[2]))];
function bare(r){return {title:r.title,description:r.description,version:r.version,license:r.license,source_url:r.source_url,steps:r.steps}}
export function curatedRecipes(query="",category="All"){if(typeof query!=="string"||query.length>150||!curatedRecipeCategories.includes(category))throw Error("Invalid recipe filter.");const q=query.trim().toLowerCase();return rows.filter(([id,title,cat,desc])=>(category==="All"||category===cat)&&[id,title,desc,cat].join(" ").toLowerCase().includes(q)).map(([id,title,category,description,path,steps])=>({id,category,recipe:validateRecipe({title,description,version:"1.0.0",license:"Apache-2.0",source_url:"https://github.com/navneetnsnrfuture/OpenLab/blob/main/"+path,steps})}));}
export function parseRecipeText(text){if(typeof text!=="string"||!text.trim()||new TextEncoder().encode(text).length>20000)throw Error("Recipe must be nonempty and at most 20 KiB.");try{return validateRecipe(JSON.parse(formatJson(text).compact));}catch(e){throw Error("Invalid declarative recipe format; only title, description, version, declared license, public HTTPS source and text steps.");}}
export function collectRecipe(collection,recipe){if(!Array.isArray(collection)||collection.length>=20)throw Error("Session collection limited to 20 recipes.");const next=validateRecipe(bare(recipe));if(collection.some(r=>r.title===next.title&&r.version===next.version&&r.source_url===next.source_url))throw Error("This recipe title/version/source is already in the session.");return [...collection,next];}
export function exportRecipeCollection(collection){if(!Array.isArray(collection)||collection.length>20)throw Error("Invalid session collection.");return {kind:"declarative_recipe_collection",schema_version:1,recipes:collection.map(r=>bare(validateRecipe(bare(r)))),notice:"Text checklists only. Declared licenses, sources and safety not independently verified; no executable code or automated actions."};}
