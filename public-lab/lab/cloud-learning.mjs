export const providers=[
  {
    "name": "AWS",
    "kind": "General cloud",
    "best": "Managed infrastructure, private networks, storage, serverless and relational databases.",
    "avoid": "If a simple static site or local prototype is enough, avoid operating a full cloud stack.",
    "pricing": "https://aws.amazon.com/pricing/",
    "free": "https://aws.amazon.com/free/offers/",
    "docs": "https://docs.aws.amazon.com/getting-started/",
    "checked": "2026-12-29",
    "eligibility": "Verify account/free or paid plan, region, per-service quotas, credit expiry and transfer/API fees; budget alerts are not a universal hard cap.",
    "services": [
      [
        "EC2",
        "Virtual machines where you manage OS/runtime.",
        "Choose for long-running custom workloads; estimate instance-hours, disk, snapshots, IP and egress.",
        "Use scoped IAM, private ingress/firewall, patched OS and recovery.",
        "https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/concepts.html"
      ],
      [
        "S3",
        "Object storage for media, files and backups.",
        "Use objects rather than a relational database; include storage, requests, transfer and retrieval.",
        "Block public access by default, restrict IAM and lifecycle.",
        "https://docs.aws.amazon.com/AmazonS3/latest/userguide/GetStartedWithS3.html"
      ],
      [
        "Lambda",
        "Run event-driven functions without maintaining servers.",
        "Use bounded short-lived events; estimate requests, execution duration/memory and logs.",
        "Narrow execution role, input validation, timeouts and concurrency.",
        "https://docs.aws.amazon.com/lambda/latest/dg/welcome.html"
      ],
      [
        "RDS",
        "Managed relational database engines.",
        "Use when transactional SQL is required; estimate instance, storage/I/O, backups, HA.",
        "Private database, scoped auth/TLS and tested restores.",
        "https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html"
      ],
      [
        "IAM / Billing",
        "Identity, permissions and cost visibility.",
        "Separate identities and scopes; cost export/alerts support review, not automatic caps.",
        "MFA, least privilege, no root credentials in tools; review authorized billing view.",
        "https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html"
      ]
    ],
    "beginner": [
      "Read AWS Getting Started and pricing before signing up; if you already have an authorized account, verify region and budget/account plan.",
      "Use a separate test scope with MFA and least-privilege access. Confirm any billable actions before creating resources.",
      "Decide whether the task is a static page, persistent web/API service, object storage or transaction database. Use the service cards to choose.",
      "For a private S3 practice exercise, follow official tutorial using non-sensitive synthetic files only after approving storage/request costs; leave public access blocked. Verify upload/download within your scope.",
      "Check Billing/Cost Management for actual charges. Only remove test resources you created and are authorized to remove; review storage/backups and remaining charges. OpenLab performs none of these actions."
    ],
    "advanced": [
      "Model explicit resource quantities in OpenLab calculator; distinguish fixed instance charges from usage-based compute.",
      "Review subnet/security group, IAM roles and encrypted storage; use CloudWatch metrics/log retention only after checking price.",
      "Test backup restoration and rollback in isolated staging; validate p95 latency, memory and transfer rather than using user count alone."
    ]
  },
  {
    "name": "Google Cloud",
    "kind": "General cloud",
    "best": "Managed container API, analytics, object storage and SQL/document databases.",
    "avoid": "Avoid enabling BigQuery or managed compute on a new billing project merely to learn pricing; use local samples first.",
    "pricing": "https://cloud.google.com/pricing",
    "free": "https://cloud.google.com/free",
    "docs": "https://docs.cloud.google.com/docs/get-started",
    "checked": "2026-12-29",
    "eligibility": "Check region, billing account, enabled APIs and current free/credit conditions; build, registry, database, logs and transfers can be billed separately.",
    "services": [
      [
        "Cloud Run",
        "Run containerized HTTP services with managed runtime.",
        "Evaluate variable requests and concurrency; estimate duration, CPU/RAM, minimum instances and egress.",
        "Use authenticated ingress by default and scoped service account.",
        "https://docs.cloud.google.com/run/docs/overview/what-is-cloud-run"
      ],
      [
        "Cloud Storage",
        "Object storage for backups and user files.",
        "Model data size, operations, storage class/retrieval and transfer.",
        "Restrict access and use scoped permissions; verify retention.",
        "https://cloud.google.com/storage/docs/introduction"
      ],
      [
        "Cloud SQL",
        "Managed relational database.",
        "Use SQL transactions; model instance, disk, backups, HA/egress.",
        "Private connectivity or authorized connectors, least privilege.",
        "https://docs.cloud.google.com/sql/docs/postgres/connect-run"
      ],
      [
        "BigQuery",
        "Analytical data warehouse.",
        "Use for analytics with query-byte/slot budget; not transactional default.",
        "Limit dataset access and query scope/retention.",
        "https://cloud.google.com/bigquery/docs/introduction"
      ],
      [
        "IAM / Cloud Billing",
        "Project and resource scopes, billing monitoring.",
        "Use budgets/export with conscious activation and cost safeguards.",
        "Dedicated scoped roles and billing account access.",
        "https://cloud.google.com/billing/docs/how-to/budgets"
      ]
    ],
    "beginner": [
      "Start with a local web service; run its health check locally. Read Google Cloud Getting Started and pricing.",
      "Review test project billing account and region; budgets/alerts and API activation may incur charges, so obtain approval first.",
      "Select Cloud Run for a containerized HTTP service, or Cloud Storage for private objects, not both by habit.",
      "Follow official Cloud Run container quickstart, after cost approval; choose a test project, intended image, region and authenticated ingress, verify the resulting service endpoint privately.",
      "Check actual usage/billing; review running instances, registry images, logs and other resources before authorized cleanup."
    ],
    "advanced": [
      "Tune Cloud Run max instance/concurrency, request vs instance billing; evaluate cold-start and minimum instance tradeoff.",
      "Use Cloud SQL only when relational state is necessary; pool connections, private access, backups and restore tests.",
      "Review scoped service accounts, project isolation and data retention; model query bytes and reserved resources separately."
    ]
  },
  {
    "name": "Microsoft Azure",
    "kind": "General cloud",
    "best": "Managed apps, Azure SQL, object storage and identity integration in enterprise workflows.",
    "avoid": "Avoid enterprise tier/VM unless workload and license justify operational spend.",
    "pricing": "https://azure.microsoft.com/pricing/",
    "free": "https://azure.microsoft.com/free/",
    "docs": "https://learn.microsoft.com/azure/",
    "checked": "2026-12-29",
    "eligibility": "Verify subscription, selected region and tier, credits, quotas and separate network/backups/monitoring charges. Budget alerts do not necessarily stop services.",
    "services": [
      [
        "App Service",
        "Managed web service and API host.",
        "Use for supported runtime or containers; compare plan capacity, instance count and fixed baseline.",
        "Restrict deployment access, secrets via server-side configuration, auth and TLS.",
        "https://learn.microsoft.com/azure/app-service/"
      ],
      [
        "Azure Virtual Machines",
        "VMs with OS control.",
        "Use custom OS/long-running apps; disks, IP, backup and network separate.",
        "Network security groups, scoped login, patching, private ingress.",
        "https://learn.microsoft.com/azure/virtual-machines/"
      ],
      [
        "Blob Storage",
        "Object storage for files and archives.",
        "Model storage tier, read/write, retrieval and egress.",
        "Private containers, scoped SAS/managed identities, lifecycle.",
        "https://learn.microsoft.com/azure/storage/blobs/"
      ],
      [
        "Azure SQL",
        "Managed relational SQL.",
        "Consider license/tier, compute, storage, backups and HA.",
        "Private network or scoped connectivity, Entra identity/TLS.",
        "https://learn.microsoft.com/azure/azure-sql/database/"
      ],
      [
        "Cost Management",
        "Cost reports/budgets and usage exports.",
        "Analyze actual incurred costs; review API/storage export costs.",
        "Scope billing and resource group permissions.",
        "https://learn.microsoft.com/azure/cost-management-billing/"
      ]
    ],
    "beginner": [
      "Read Azure Learn and pricing; verify subscription and regional constraints.",
      "Use an isolated learning resource group, MFA and least privileges; review price of intended SKU before creating it.",
      "Prepare a basic web app locally and choose App Service if it fits the runtime.",
      "Follow official App Service getting-started guide only after approval: choose appropriate region/plan, deploy a test app, check endpoint/auth and logs.",
      "Review Cost Management and actual usage; confirm remaining plan/disk/storage charges. Only delete your test resources after explicit permission."
    ],
    "advanced": [
      "Review plan scaling, CPU and memory peaks; consider consolidating apps only when isolation and availability permit.",
      "Use managed identity and private access for storage/database; review backup restore, RPO/RTO and region.",
      "Link actual usage exports to OpenLab; reconcile taxes/credits and model fixed vs variable components."
    ]
  },
  {
    "name": "Oracle Cloud",
    "kind": "General cloud",
    "best": "VMs, object storage and managed database workloads, including Oracle-dependent systems.",
    "avoid": "Do not assume Always Free capacity, trial eligibility or continuous availability; verify tenancy and region.",
    "pricing": "https://www.oracle.com/cloud/pricing/",
    "free": "https://www.oracle.com/cloud/free/faq/",
    "docs": "https://docs.oracle.com/en-us/iaas/Content/home.htm",
    "checked": "2026-12-29",
    "eligibility": "Check tenancy eligibility, region, available shapes, Always Free quotas vs finite trial, licensing and post-credit costs.",
    "services": [
      [
        "Compute",
        "VMs and compute shapes.",
        "Select architecture, capacity and license appropriate to code; estimate compute/block/network.",
        "Use compartments, IAM policies, secure SSH and network security rules.",
        "https://docs.oracle.com/en-us/iaas/Content/Compute/Concepts/computeoverview.htm"
      ],
      [
        "Object Storage",
        "Regional object buckets.",
        "Store archives/media; check storage, operations and retrieval.",
        "Private bucket scoped to compartment and IAM access.",
        "https://docs.oracle.com/en-us/iaas/Content/Object/Concepts/objectstorageoverview.htm"
      ],
      [
        "Autonomous Database",
        "Managed Oracle database service.",
        "Evaluate workload and edition/licensing; not generic SQL substitute.",
        "Least privileges, access restrictions, backups and recovery.",
        "https://docs.oracle.com/en/cloud/paas/autonomous-database/"
      ],
      [
        "VCN / IAM",
        "Virtual network and compartment security.",
        "Plan private and public subnet, scopes, routing and service access.",
        "No root/tenancy-wide keys in app; explicit access policies.",
        "https://docs.oracle.com/en-us/iaas/Content/Identity/home.htm"
      ]
    ],
    "beginner": [
      "Read OCI price and Free Tier FAQ; confirm available tenancy/region and quota before using credits.",
      "Choose a compartment and scoped identity; verify network and budget controls.",
      "For a local test app decide whether VM or static hosting is actually required.",
      "Follow official OCI Compute overview/quickstart for a small chosen configuration only after reviewing cost approval; use secure access and private services.",
      "Test app, monitor usage and verify remaining boot volumes, IPs and backups. Never assume stopping a VM stops all associated charges."
    ],
    "advanced": [
      "Compare shapes/architectures and actual sustained CPU/RAM. Account for storage and network separately.",
      "Use VCN/IAM design, private DB endpoints and tested restores; separate licensing assumptions.",
      "Check service limits, HA and region availability before relying on any free quota."
    ]
  },
  {
    "name": "Vercel",
    "kind": "Frontend / web hosting",
    "best": "Static sites, Next.js and supported web frameworks with Git preview workflows.",
    "avoid": "Avoid assuming Hobby supports commercial use or that a persistent worker/database fits serverless functions.",
    "pricing": "https://vercel.com/docs/pricing",
    "free": "https://vercel.com/pricing",
    "docs": "https://vercel.com/docs/getting-started-with-vercel",
    "checked": "2026-12-29",
    "eligibility": "Verify plan terms, included usage/shared limits, build/runtime/transfer and add-on costs. Public hosting may require a different plan; no assumed free commercial hosting.",
    "services": [
      [
        "Projects / Deployments",
        "Build a site from authorized Git repo or prebuilt output.",
        "Static pages usually need fewer runtime resources; review build usage and delivery cost.",
        "Scope repository access and use private previews when available.",
        "https://vercel.com/docs/projects"
      ],
      [
        "Functions",
        "Server-side request handlers for supported runtimes.",
        "Use bounded stateless APIs; estimate invocations, runtime resources and transfer.",
        "Keep secrets server-only, validation/rate limits and auth.",
        "https://vercel.com/docs/functions"
      ],
      [
        "Domains",
        "Route HTTPS hostname to intended project.",
        "Check domain ownership and supported plan/quota.",
        "Do not change unrelated DNS; verify exact host, TLS and redirect behavior.",
        "https://vercel.com/docs/domains"
      ]
    ],
    "beginner": [
      "Build your site locally; use static output if all content can run in browser.",
      "Review official pricing/plan conditions and repo authorization. Never upload secrets into public frontend code.",
      "In Vercel New Project select only your authorized repository, configure build command/output and region if needed.",
      "Deploy a reviewed preview after checking terms and costs; verify mobile layout, actual API flow and logs privately.",
      "Promote only after approval and tests. Review usage regularly; avoid extra project integrations unless needed."
    ],
    "advanced": [
      "Choose static/SSR/function boundaries deliberately; cache public data safely, avoid caching private records.",
      "Review runtime region vs database, CPU/build limits, traffic usage and spend controls.",
      "Use preview protection, scoped environment variables and tested rollback."
    ]
  },
  {
    "name": "Supabase",
    "kind": "Backend / database",
    "best": "PostgreSQL with managed Auth, client-safe API and storage, or local development stack.",
    "avoid": "Do not put service_role key in browser, disable RLS or create a hosted project solely to learn.",
    "pricing": "https://supabase.com/pricing",
    "free": "https://supabase.com/docs/guides/platform/billing-on-supabase",
    "docs": "https://supabase.com/docs/guides/local-development",
    "checked": "2026-12-29",
    "eligibility": "Review hosted project quotas, compute, storage, egress, active users and backup/restore availability; local Docker avoids hosted account access but needs machine resources.",
    "services": [
      [
        "Database",
        "Managed PostgreSQL and client-facing data APIs.",
        "Use transactional relational data with measured query/index patterns.",
        "RLS policies, scoped grants, parameterized SQL.",
        "https://supabase.com/docs/guides/database/overview"
      ],
      [
        "Auth",
        "Application identity and sessions.",
        "Use supported identity providers; check email/MAU and OAuth configuration.",
        "Secure redirects, token lifecycle, server-only secrets.",
        "https://supabase.com/docs/guides/auth"
      ],
      [
        "Storage",
        "Object files linked to policy-controlled access.",
        "Model storage, downloads/transformations and transfer.",
        "Private buckets, object policies, signed URLs with expiry where needed.",
        "https://supabase.com/docs/guides/storage"
      ],
      [
        "Local development",
        "Docker-based local stack for learning and test.",
        "Use synthetic users/rows/fixtures before hosted deployment.",
        "Never expose local environment publicly; local credentials differ from production.",
        "https://supabase.com/docs/guides/local-development"
      ]
    ],
    "beginner": [
      "Install supported local CLI and Docker from official docs; read resource requirements first.",
      "Initialize a separate learning project locally following CLI documentation, then start local stack. It may download containers; no hosted cloud project is required.",
      "Create a synthetic table locally, enable RLS and write precise policies for owner-only access. Verify signed-in vs signed-out behaviors.",
      "Try auth and storage only with test users/content; use local public client key, never expose service role.",
      "Review official pricing and project limits before creating hosted project; deploy reviewed migrations only after approval."
    ],
    "advanced": [
      "Index based on measured query patterns, inspect EXPLAIN and connection pool behavior.",
      "Test policies with authorized role cases, backup/restore and data deletion. Avoid default broad grants.",
      "Review Egress/storage/compute and auth limits; use local-first development and carefully staged migrations."
    ]
  },
  {
    "name": "Cloudflare",
    "kind": "Edge / CDN / DNS",
    "best": "Static assets, edge compute, CDN, domain/DNS and secure routing.",
    "avoid": "Do not alter nameservers or existing production domain without approval; edge functions differ from persistent servers.",
    "pricing": "https://www.cloudflare.com/plans/",
    "free": "https://developers.cloudflare.com/workers/platform/pricing/",
    "docs": "https://developers.cloudflare.com/pages/get-started/",
    "checked": "2026-12-29",
    "eligibility": "Review static vs Worker request limits/pricing, build/asset restrictions, R2/D1 operations and custom-domain requirements. Do not assume all edge features free.",
    "services": [
      [
        "Pages / Workers Static Assets",
        "Deliver static sites with optional server-side edge functions.",
        "Choose prebuilt static assets if no backend required; check official current recommendation.",
        "Keep secrets out of assets; scoped build permissions.",
        "https://developers.cloudflare.com/pages/framework-guides/deploy-anything/"
      ],
      [
        "Workers",
        "Edge functions for bounded requests.",
        "Model requests, CPU time and data bindings.",
        "Validate auth/input, restrict bindings and rate limits.",
        "https://developers.cloudflare.com/workers/"
      ],
      [
        "R2",
        "Object storage API.",
        "Compare storage/operation and retrieval/transfer terms; verify current conditions.",
        "Least-privilege access and private buckets.",
        "https://developers.cloudflare.com/r2/"
      ],
      [
        "DNS / CDN",
        "Route and cache domain traffic.",
        "Cache only public appropriate data, review origin and TLS.",
        "Exact DNS changes, protect origin/restrict privileged API tokens.",
        "https://developers.cloudflare.com/dns/"
      ]
    ],
    "beginner": [
      "Create a static HTML sample locally and verify it at localhost.",
      "Read official static asset/Pages/Workers guides and current pricing; select the recommended hosting mode for your workload.",
      "Use only an authorized repository and deployment target. Confirm cost/permissions before linking a cloud account.",
      "Follow official guide to choose build output or upload prebuilt files; verify preview/site routes without changing other domains.",
      "Review usage/limits and TLS. Only configure exact intended domain after authorization and DNS review."
    ],
    "advanced": [
      "Review cache keys/TTL, origin authentication and rate limits; do not cache sensitive user data.",
      "Model Workers CPU/requests, R2/D1 operation costs and data consistency under actual traffic.",
      "Test access policies, rollback and DNS/TLS on staging before production routing."
    ]
  },
  {
    "name": "Firebase",
    "kind": "Backend / mobile",
    "best": "Managed client auth, document/realtime databases, storage and hosting for mobile/web.",
    "avoid": "Do not deploy production rules permissively; don't treat emulators as self-hosted production Firebase.",
    "pricing": "https://firebase.google.com/pricing",
    "free": "https://firebase.google.com/pricing",
    "docs": "https://firebase.google.com/docs/emulator-suite",
    "checked": "2026-12-29",
    "eligibility": "Check plan/service-specific requirements, reads/writes, listeners, storage/egress and function usage; emulator capabilities differ from hosted services.",
    "services": [
      [
        "Authentication",
        "Identity providers and tokens.",
        "Choose login options by user requirements; check account/service terms.",
        "Secure tokens, provider credentials, redirect configuration.",
        "https://firebase.google.com/docs/auth"
      ],
      [
        "Cloud Firestore",
        "Document-oriented managed database.",
        "Model read/write and realtime subscription volume.",
        "Deny by default rules, local rules tests and scoped queries.",
        "https://firebase.google.com/docs/firestore"
      ],
      [
        "Cloud Storage",
        "File/object access via rules.",
        "Model storage, operations and transfer.",
        "Validate authenticated users and file size/content.",
        "https://firebase.google.com/docs/storage"
      ],
      [
        "Emulator Suite",
        "Local development and rules testing environment.",
        "Use isolated synthetic fixtures; not production hosting.",
        "Keep local ports private and verify production endpoint isn't used.",
        "https://firebase.google.com/docs/emulator-suite/install_and_configure"
      ]
    ],
    "beginner": [
      "Choose supported Firebase products based on app workload, and review billing conditions.",
      "Use official emulator install/config guide in a clean local test project or demo scope; avoid production credentials/data.",
      "Connect a local app to emulator authentication/database services; write synthetic records and test rules.",
      "Review unauthorized read/write denial and local logs; emulator success does not establish production security.",
      "Verify deployed rules and usage/plan limits only in an approved hosted project."
    ],
    "advanced": [
      "Calculate listener/read amplification, indexes and security rules based on actual request volume.",
      "Separate staging and production identifiers; set quotas/alerts, retention and least privileges.",
      "Compare managed Firebase vs Postgres/local alternatives for relational queries and data portability."
    ]
  },
  {
    "name": "Render",
    "kind": "Managed app hosting",
    "best": "Static frontends, long-running web APIs, worker and managed datastore options.",
    "avoid": "Don't assume free web instance remains awake or local filesystem persists; check per-service plans.",
    "pricing": "https://render.com/pricing",
    "free": "https://render.com/docs/free",
    "docs": "https://render.com/docs/your-first-deploy",
    "checked": "2026-12-29",
    "eligibility": "Check service-type eligibility, sleep/expiry, workspace build/bandwidth limits and disk/database charges.",
    "services": [
      [
        "Static Site",
        "Deploy HTML/CSS/JS output.",
        "Use for frontend-only apps; check build/transfer.",
        "No secrets in generated output.",
        "https://render.com/docs/static-sites"
      ],
      [
        "Web Service",
        "Run supported APIs and full-stack apps.",
        "Model compute plan/runtime and outbound usage.",
        "Use auth, validated inputs, secrets and scoped networking.",
        "https://render.com/docs/web-services"
      ],
      [
        "Datastore / Worker",
        "Managed database/worker when required.",
        "Price persistence, concurrency and backup separately.",
        "Review durable storage and private service access.",
        "https://render.com/docs/service-types"
      ]
    ],
    "beginner": [
      "Build sample locally and choose static site vs web service based on runtime requirements.",
      "Read current free/paid limits and review workspace allowances.",
      "Connect authorized Git repo and configure correct output folder or run command, without uploading secrets to frontend.",
      "Select service plan only after reviewing cost, deploy preview/test and verify logs/health.",
      "Review actual usage; verify data persistence before any production traffic."
    ],
    "advanced": [
      "Account for cold starts, storage persistence and availability; do not depend on ephemeral filesystem for database.",
      "Measure CPU/RAM/transfer and right-size service with staged performance test.",
      "Separate background workers, migrations and backups; confirm plan/region before deploy."
    ]
  },
  {
    "name": "Railway",
    "kind": "Managed app hosting",
    "best": "Quick deployment of container or Git-based services and optional database.",
    "avoid": "Avoid assuming a trial or included usage covers continuously running app/database and egress.",
    "pricing": "https://docs.railway.com/pricing",
    "free": "https://docs.railway.com/pricing/plans",
    "docs": "https://docs.railway.com/",
    "checked": "2026-12-29",
    "eligibility": "Check subscription, resource usage, trial grant/expiry, plan and retention; actual usage can exceed included allocation.",
    "services": [
      [
        "Service",
        "Runtime built from repository/container.",
        "Model CPU/RAM/time/egress; distinguish worker vs public app.",
        "Use scoped repository access and private network where appropriate.",
        "https://docs.railway.com/"
      ],
      [
        "Database / volume",
        "Optional stateful services and durable storage.",
        "Price storage, database runtime and backup separately.",
        "Verify backup restoration and database credentials server-side.",
        "https://docs.railway.com/"
      ]
    ],
    "beginner": [
      "Verify plan and quota before cloud sign-in; prepare sample locally.",
      "Select only authorized project/repository; decide build/run and required port.",
      "Review resource estimate, secrets and service networking before deployment; no database by default.",
      "Deploy test with approved plan, inspect logs and endpoint health.",
      "Review billed usage and any worker/volume/database still running."
    ],
    "advanced": [
      "Review runtime/usage rates, sleeping behavior and traffic peaks.",
      "Measure per-service capacity and private connectivity, rollback and backup.",
      "Use separate environments and explicit secret scope."
    ]
  },
  {
    "name": "DigitalOcean",
    "kind": "Managed app / VM",
    "best": "App Platform, Droplets and managed databases/object storage.",
    "avoid": "Do not create VM, DB or public IP before reviewing all component charges.",
    "pricing": "https://www.digitalocean.com/pricing",
    "free": "https://docs.digitalocean.com/products/app-platform/details/pricing/",
    "docs": "https://docs.digitalocean.com/products/app-platform/getting-started/quickstart/",
    "checked": "2026-12-29",
    "eligibility": "Check standard vs paid service type, static site limits, region, transfer and DB separate charges.",
    "services": [
      [
        "App Platform",
        "Managed Git/container applications.",
        "Use if you need less server administration; review compute/build and egress.",
        "Scope repo permissions, server-side env values, HTTPS.",
        "https://docs.digitalocean.com/products/app-platform/getting-started/"
      ],
      [
        "Droplets",
        "VMs with OS access.",
        "Use for long runtime/control; model instance hours, volume, snapshots and network.",
        "SSH keys, firewall and updates; restrict public ports.",
        "https://docs.digitalocean.com/products/droplets/"
      ],
      [
        "Managed Databases",
        "Hosted databases.",
        "Price DB runtime, storage and backup/recovery.",
        "Restricted connectivity and credentials.",
        "https://docs.digitalocean.com/products/databases/"
      ]
    ],
    "beginner": [
      "Read App Platform quickstart and pricing; prepare local static or API sample.",
      "Review authorized account/region and resource costs. Select project only if approved.",
      "Choose Git repo/component type, review detected build/run commands and environment variables before create.",
      "Deploy a test instance after cost approval; inspect logs and health.",
      "Review billing and actual resource state; confirm additional DB/volume/server charge status."
    ],
    "advanced": [
      "Choose PaaS vs VM after comparing operations, capacity and data requirements.",
      "Use private DB access and backup restore tests; model egress and storage.",
      "Measure workload rather than upgrading from user count alone."
    ]
  },
  {
    "name": "Hetzner",
    "kind": "Virtual machines",
    "best": "Self-operated long-running VM capacity with explicit server and add-on pricing.",
    "avoid": "No managed server guarantee; you own OS, firewall, backups and incident response.",
    "pricing": "https://www.hetzner.com/cloud/",
    "free": "https://docs.hetzner.com/cloud/billing/faq/",
    "docs": "https://docs.hetzner.com/cloud/servers/overview/",
    "checked": "2026-12-29",
    "eligibility": "Generally review actual priced server, region/architecture, IP, storage/backups and traffic; no blanket free server guarantee.",
    "services": [
      [
        "Cloud Servers",
        "VMs with OS control.",
        "Model billed hours, caps, disk, Primary IP and traffic separately.",
        "Patching, least-privilege SSH and restricted firewall.",
        "https://docs.hetzner.com/cloud/servers/overview/"
      ],
      [
        "Firewalls",
        "Network traffic access rules.",
        "Restrict ingress to required source/ports; review provider configuration.",
        "Never expose database/management port broadly.",
        "https://docs.hetzner.com/cloud/firewalls/overview/"
      ]
    ],
    "beginner": [
      "Run sample locally, decide if a persistent VM is worth responsibility.",
      "Read pricing/billing FAQ and review regional server, IP and storage costs.",
      "Plan SSH access, firewall, patching and backups before creating VM.",
      "If explicitly approved, create only intended test VM using provider documentation; deploy vetted app, test health and TLS privately.",
      "Review actual resources, IP/volumes/storage and billing; authorized cleanup only."
    ],
    "advanced": [
      "Automate reproducible configuration in dry-run first; least privileges, updates and backup restore.",
      "Compare fixed capacity vs metered managed options after measuring workload and maintenance labor.",
      "Test failure, resource saturation and recovery; avoid public admin endpoints."
    ]
  },
  {
    "name": "Local / self-hosted",
    "kind": "No mandatory cloud",
    "best": "Private learning, small internal workflow, local development and explicit offline processing.",
    "avoid": "A laptop is not guaranteed always-on production infrastructure; consider electricity, uptime, backups and network.",
    "pricing": "https://docs.docker.com/",
    "free": "https://docs.docker.com/get-started/",
    "docs": "https://docs.docker.com/get-started/",
    "checked": "2026-12-29",
    "eligibility": "No provider subscription required to learn locally, but hardware/electricity/internet, software licensing and optional services matter. Do not equate local with zero total cost.",
    "services": [
      [
        "Docker / Compose",
        "Run isolated local service components.",
        "Use supported images and measured runtime/CPU/RAM.",
        "Non-root, no privileged flag or host Docker socket, bind localhost.",
        "https://docs.docker.com/compose/"
      ],
      [
        "SQLite",
        "Local file-backed database.",
        "Use embedded low-concurrency/local data; review disk/backup.",
        "Owner-only files, parameterized SQL and tested backup.",
        "https://www.sqlite.org/docs.html"
      ],
      [
        "Local reverse proxy",
        "Optional internal routing/TLS for reviewed local environments.",
        "No need for public domain in early learning.",
        "Never expose admin/DB ports publicly; independent public readiness review.",
        "https://nginx.org/en/docs/"
      ]
    ],
    "beginner": [
      "Create local sample app and test on 127.0.0.1. No cloud account needed.",
      "Review Docker licensing/requirements, trusted image sources and .dockerignore.",
      "Use private Compose network for app/database only as needed; publish app port to localhost. No privileged containers.",
      "Load synthetic fixtures, test workflow, export reports; verify backup and restart.",
      "Measure actual runtime/power/hardware requirements. Do not publish the local service on internet without security review."
    ],
    "advanced": [
      "Pin reviewed image/dependency versions, run non-root with minimal capabilities and read-only files where possible.",
      "Observe CPU/RAM/IO and backup/recovery; estimate electricity from measured watts×hours×actual tariff.",
      "Review identity, tenant isolation, TLS and firewall before introducing any shared/public service."
    ]
  },
  {
    "name": "IBM Cloud",
    "kind": "General cloud",
    "best": "Enterprise cloud services, VPC compute, storage and cloud-native deployment.",
    "avoid": "Do not choose enterprise infrastructure for a simple local/static project without evaluating cost.",
    "pricing": "https://cloud.ibm.com/catalog",
    "free": "https://cloud.ibm.com/docs/overview?topic=overview-get-started-checklist",
    "docs": "https://cloud.ibm.com/docs/overview?topic=overview-get-started-checklist",
    "checked": "2026-12-29",
    "eligibility": "Review account type, catalog plan, regions, quotas, service dependencies, usage notifications and required enterprise/security features before activation.",
    "services": [
      [
        "VPC Virtual Server",
        "Virtual compute in private network.",
        "Model instance profile, boot/storage/network and operating costs.",
        "Use private networks, scoped access groups and firewall/security groups.",
        "https://cloud.ibm.com/docs/vpc?topic=vpc-getting-started"
      ],
      [
        "IAM / Billing",
        "Scoped identity and account/cost management.",
        "Review catalog pricing and usage scope before resources.",
        "MFA, narrowly scoped roles, audit; never collect credentials in OpenLab.",
        "https://cloud.ibm.com/docs/overview?topic=overview-get-started-checklist"
      ]
    ],
    "beginner": [
      "Read IBM onboarding checklist and account pricing options.",
      "Select authorized account/resource group/region; review IAM and spending limits.",
      "Design a local test service first; choose VPC instance only if machine control required.",
      "Follow official VPC getting started guide after reviewing cost, security and approval; verify test service safely.",
      "Review active resources, billing and authorized cleanup; associated volumes/network can cost separately."
    ],
    "advanced": [
      "Design subnets, access controls and scoped service identity first.",
      "Measure capacity and availability, test backup/rollback, separate logs and transfer charges.",
      "Review catalog plan/license and service region constraints."
    ]
  },
  {
    "name": "Akamai Cloud / Linode",
    "kind": "Virtual machines",
    "best": "Persistent VM hosting with configurable Linux server sizes and optional storage.",
    "avoid": "Avoid operating your own server if a static site or managed runtime meets needs; don't assume promotional credits.",
    "pricing": "https://www.akamai.com/cloud/pricing/cpu",
    "free": "https://techdocs.akamai.com/cloud-computing/docs/getting-started",
    "docs": "https://techdocs.akamai.com/cloud-computing/docs/create-a-compute-instance",
    "checked": "2026-12-29",
    "eligibility": "Review region/CPU plan, volume/backup/traffic and promotions directly. Actual price varies by region/resources, no assumed perpetual free VM.",
    "services": [
      [
        "Linode Compute",
        "Linux VM instances.",
        "Price shared/dedicated CPU and storage/transfer; benchmark workload.",
        "Secure SSH keys, scoped access, patching/firewall and backups.",
        "https://techdocs.akamai.com/cloud-computing/docs/compute-instance"
      ],
      [
        "Cloud Manager",
        "Manage server and resources and view authorized configuration.",
        "Use for approved scoped resource inspection and billing review.",
        "Least privileges; no root/shared keys in browser tools.",
        "https://techdocs.akamai.com/cloud-computing/docs/getting-started"
      ]
    ],
    "beginner": [
      "Build/test a local app and choose whether a VM is necessary.",
      "Review official plan prices and authorized cloud account; determine region, OS and SSH/firewall policy.",
      "Follow official Create a Linode guide only after approving charges, choose reviewed plan with explicit scope.",
      "Deploy a test app and verify health via secure path; keep management/database ports private.",
      "Monitor actual charges, storage/backup/network and authorized cleanup."
    ],
    "advanced": [
      "Measure sustained CPU/RAM and I/O, price capacity vs PaaS, account for maintenance.",
      "Use scoped keys, backups and tested restore; confirm network segmentation.",
      "Test uptime/failover and security before public exposure."
    ]
  },
  {
    "name": "Netlify",
    "kind": "Frontend / web hosting",
    "best": "Static frontend deployments, build previews and supported managed web runtime.",
    "avoid": "Don't assume credit-based plan permits unlimited deploys/API/traffic or meets persistent worker needs.",
    "pricing": "https://www.netlify.com/pricing/",
    "free": "https://docs.netlify.com/manage/billing/billing-for-credit-based-plans/credit-based-pricing-plans/",
    "docs": "https://docs.netlify.com/start/quickstarts/deploy-from-repository/",
    "checked": "2026-12-29",
    "eligibility": "Review credit-based pricing, included deploy/compute/traffic limits and auto-recharge setting; no blanket free guarantee.",
    "services": [
      [
        "Projects / Deploy previews",
        "Git-connected frontend build and preview.",
        "Static output when no backend; review build/credit consumption.",
        "Scope Git permissions, preview access and no frontend secrets.",
        "https://docs.netlify.com/deploy/create-deploys/"
      ],
      [
        "Functions / runtime",
        "Server-side web capabilities for supported runtimes.",
        "Review runtime/requests, credit plan and database dependencies.",
        "Protect private APIs with auth/input validation/limits.",
        "https://docs.netlify.com/"
      ]
    ],
    "beginner": [
      "Build static site locally and confirm output directory.",
      "Review credit-based plan and eligibility, disable unneeded automatic paid top-ups.",
      "Import only authorized Git repository or reviewed generated static files.",
      "Select build command/publish folder and review deployment before making it public.",
      "Test preview/routes and review usage; add a domain only with explicit exact-host authorization."
    ],
    "advanced": [
      "Separate static, server runtime and DB costs; measure build traffic and runtime.",
      "Review preview protection, secrets and data access; cache appropriate public assets only.",
      "Use rollback, source-controlled config and scoped deployment permissions."
    ]
  },
  {
    "name": "Fly.io",
    "kind": "Managed VM / container",
    "best": "Container workloads with configurable regions and Machines.",
    "avoid": "Don't assume finite credits or free allocation covers storage, VM or networking.",
    "pricing": "https://fly.io/pricing/",
    "free": "https://docs.fly.io/getting-started/sign-up-sign-in",
    "docs": "https://docs.fly.io/reference/fly-launch",
    "checked": "2026-12-29",
    "eligibility": "Read plan usage/credit conditions, post-credit billing, machine/storage/transfer and region limits; no auto activation.",
    "services": [
      [
        "Machines",
        "Run apps on configurable machine sizes and regions.",
        "Estimate runtime, RAM/CPU, volume, networking and scaled replicas.",
        "Scoped deployment authority, secrets, app routing and private service network.",
        "https://docs.fly.io/machines/"
      ],
      [
        "Fly Launch",
        "Config and deployment helper.",
        "Inspect generated configuration and resource plan before actually launching.",
        "No automated provisioning from OpenLab; review app exposure and permissions.",
        "https://docs.fly.io/reference/fly-launch"
      ]
    ],
    "beginner": [
      "Prepare and test container locally.",
      "Review account plan, price estimates and intended region; decide if machine deployment fits.",
      "Read official Fly Launch guide and inspect intended config rather than creating resources blindly.",
      "Only after explicit approval deploy a private/test app, verify health and runtime logs.",
      "Review machine/volume/DB/transfer billing and authorized cleanup before using production."
    ],
    "advanced": [
      "Tune selected machine size, region, scaling and storage based on actual metrics.",
      "Test availability, secure network/secret boundaries and restoration.",
      "Price always-on vs suspended runtime and residual storage/network charges separately."
    ]
  }
];
