export type Tech={name:string;category:string;purpose:string;tradeoff:string;docs:string;pricing:string;guide:string};
const rows=[
  [
    "AWS",
    "Cloud",
    "Wide managed services and global deployment",
    "Cost and permission complexity",
    "https://docs.aws.amazon.com/",
    "https://aws.amazon.com/pricing/",
    "Start with least-privilege IAM and budgets; compare regions, commitments and idle usage."
  ],
  [
    "Google Cloud",
    "Cloud",
    "Analytics, Kubernetes and managed compute",
    "Quotas, service boundaries and egress",
    "https://cloud.google.com/docs",
    "https://cloud.google.com/pricing",
    "Use project budgets and service accounts; isolate dev from production."
  ],
  [
    "Microsoft Azure",
    "Cloud",
    "Enterprise identity, hybrid and managed services",
    "Meter and licensing complexity",
    "https://learn.microsoft.com/azure/",
    "https://azure.microsoft.com/pricing/",
    "Use resource groups, budget alerts and least-privilege managed identities."
  ],
  [
    "Oracle Cloud",
    "Cloud",
    "Compute and Oracle database workloads",
    "Region availability and service-specific limits",
    "https://docs.oracle.com/en-us/iaas/Content/home.htm",
    "https://www.oracle.com/cloud/pricing/",
    "Review tenancy limits; set budget alerts and secure compartments."
  ],
  [
    "Vercel",
    "Hosting",
    "Next.js, edge delivery and preview deployments",
    "Usage-based build, function and transfer limits",
    "https://vercel.com/docs",
    "https://vercel.com/pricing",
    "Check plan terms and logs; protect previews and restrict environment secrets."
  ],
  [
    "Render",
    "Hosting",
    "Managed services, jobs and databases",
    "Always-on instances and scaling floors",
    "https://render.com/docs",
    "https://render.com/pricing",
    "Choose service type; review sleep behavior, storage durability and private networking."
  ],
  [
    "Railway",
    "Hosting",
    "Quick container/application deployments",
    "Resource-metered runtime and storage",
    "https://docs.railway.com",
    "https://railway.com/pricing",
    "Set usage limits and private service networking; avoid unnecessary replicas."
  ],
  [
    "Netlify",
    "Hosting",
    "Static sites and serverless frontend",
    "Usage credits and build limits",
    "https://docs.netlify.com",
    "https://www.netlify.com/pricing/",
    "Cache assets; validate deploy contexts and secret scope."
  ],
  [
    "Hetzner",
    "Hosting",
    "VM hosting and predictable server capacity",
    "You operate OS, firewall, backups and failover",
    "https://docs.hetzner.com/",
    "https://www.hetzner.com/cloud/",
    "Pick region and server capacity; patch, back up and test recovery yourself."
  ],
  [
    "PostgreSQL",
    "Database",
    "Relational app data, transactions, flexible SQL",
    "Needs indexing, capacity and connection management",
    "https://www.postgresql.org/docs/",
    "https://www.postgresql.org/about/licence/",
    "Use native constraints and EXPLAIN; separate roles and verify PITR/backups."
  ],
  [
    "MySQL",
    "Database",
    "Web applications and relational transactions",
    "Check edition features, index and replication behavior",
    "https://dev.mysql.com/doc/",
    "https://www.mysql.com/products/",
    "Tune connection pools, slow query logging, roles and recovery."
  ],
  [
    "MariaDB",
    "Database",
    "Relational apps compatible with many MySQL workflows",
    "Version differences and migration testing",
    "https://mariadb.com/docs/",
    "https://mariadb.com/pricing/",
    "Confirm SQL compatibility, least-privilege users and backup restoration."
  ],
  [
    "MongoDB",
    "Database",
    "Document-oriented flexible schemas",
    "Query/index modeling and storage growth",
    "https://www.mongodb.com/docs/",
    "https://www.mongodb.com/pricing",
    "Define schema validation, selective indexes, access controls and retention."
  ],
  [
    "Redis",
    "Database",
    "Low-latency caches, queues and ephemeral state",
    "Memory cost, eviction, persistence and licensing",
    "https://redis.io/docs/latest/",
    "https://redis.io/pricing/",
    "Set TTL and eviction policy; don't expose publicly; decide durability explicitly."
  ],
  [
    "SQLite",
    "Database",
    "Embedded single-node/local-first apps",
    "Concurrent writer and multi-host limits",
    "https://www.sqlite.org/docs.html",
    "https://www.sqlite.org/copyright.html",
    "Use parameterized SQL, WAL where suitable, local file permissions and backups."
  ],
  [
    "Apache Cassandra",
    "Database",
    "Distributed write-heavy workloads",
    "Partition design and operational complexity",
    "https://cassandra.apache.org/doc/latest/",
    "https://cassandra.apache.org/",
    "Model access patterns, replication and compaction; restrict client network."
  ],
  [
    "Cloud Firestore",
    "Database",
    "Managed document access and realtime clients",
    "Read amplification, index and egress costs",
    "https://firebase.google.com/docs/firestore",
    "https://firebase.google.com/pricing",
    "Design queries/rules together; limit listeners and test security rules."
  ],
  [
    "DynamoDB",
    "Database",
    "Managed key-value/document with scalable throughput",
    "Access-pattern design and request/index costs",
    "https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html",
    "https://aws.amazon.com/dynamodb/pricing/",
    "Model keys, TTL and indexes; choose capacity based on actual usage."
  ],
  [
    "Amazon Aurora",
    "Database",
    "Managed MySQL/Postgres-compatible clustered SQL",
    "I/O and replica costs; not identical to upstream",
    "https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Welcome.html",
    "https://aws.amazon.com/rds/aurora/pricing/",
    "Review cluster failover, version compatibility, connection pooling and storage I/O."
  ],
  [
    "SQL Server",
    "Database",
    "Microsoft enterprise relational workflows",
    "Edition/license and resource requirements",
    "https://learn.microsoft.com/sql/",
    "https://www.microsoft.com/sql-server",
    "Check edition entitlements; monitor query plans and backups."
  ],
  [
    "Oracle Database",
    "Database",
    "Enterprise transactions and established Oracle workloads",
    "Licensing and specialist operations",
    "https://docs.oracle.com/en/database/",
    "https://www.oracle.com/database/pricing/",
    "Verify license conditions and role separation; test restore and performance."
  ],
  [
    "ClickHouse",
    "Database",
    "High-volume analytical OLAP queries",
    "Not a default transactional app database",
    "https://clickhouse.com/docs/",
    "https://clickhouse.com/pricing",
    "Select order key, partition and retention policies; isolate ingest/read credentials."
  ],
  [
    "InfluxDB",
    "Database",
    "Time-series workloads",
    "Retention, cardinality and version-specific features",
    "https://docs.influxdata.com/",
    "https://www.influxdata.com/pricing/",
    "Set retention/downsampling and monitor cardinality; use scoped tokens."
  ],
  [
    "Neo4j",
    "Database",
    "Graph relationships and traversal queries",
    "Graph modeling, memory and edition constraints",
    "https://neo4j.com/docs/",
    "https://neo4j.com/pricing/",
    "Profile traversals, constrain uniqueness and separate users/roles."
  ],
  [
    "Qdrant",
    "Database",
    "Vector search and embedding retrieval",
    "Index memory, embedding costs and data privacy",
    "https://qdrant.tech/documentation/",
    "https://qdrant.tech/pricing/",
    "Tune vector dimensions and filters; protect collections and delete obsolete vectors."
  ],
  [
    "Milvus",
    "Database",
    "Large-scale vector retrieval",
    "Infrastructure footprint and operational complexity",
    "https://milvus.io/docs",
    "https://milvus.io/",
    "Profile recall/latency before scaling; secure credentials and storage."
  ],
  [
    "DuckDB",
    "Database",
    "Embedded columnar analytical queries over files",
    "Not a shared high-write transactional server",
    "https://duckdb.org/docs/",
    "https://duckdb.org/",
    "Use local file access controls and partitioned data; avoid untrusted extensions."
  ],
  [
    "CockroachDB",
    "Database",
    "Distributed SQL across nodes/regions",
    "Latency and commercial license terms",
    "https://www.cockroachlabs.com/docs/",
    "https://www.cockroachlabs.com/pricing/",
    "Design data locality and retries; check edition and backup costs."
  ],
  [
    "Elasticsearch",
    "Database",
    "Search, log retrieval and text analytics",
    "Heap, index, shard and licensing complexity",
    "https://www.elastic.co/docs",
    "https://www.elastic.co/pricing/",
    "Use data lifecycle policies, access controls and calibrated shard sizes."
  ],
  [
    "Supabase",
    "Backend",
    "Managed Postgres, auth and storage APIs",
    "Compute, database/storage usage and RLS design",
    "https://supabase.com/docs",
    "https://supabase.com/pricing",
    "Enable RLS and least-privilege keys; keep service roles server-side."
  ],
  [
    "Firebase",
    "Backend",
    "Managed mobile authentication and app services",
    "Read/storage costs and vendor dependency",
    "https://firebase.google.com/docs",
    "https://firebase.google.com/pricing",
    "Use security rules/App Check, quotas and emulator testing."
  ],
  [
    "Appwrite",
    "Backend",
    "Managed/self-hosted app API platform",
    "Self-hosting operations or managed resource limits",
    "https://appwrite.io/docs",
    "https://appwrite.io/pricing",
    "Scope collection permissions; back up data and configure secrets."
  ],
  [
    "PocketBase",
    "Backend",
    "Small single-node SQLite-based backend",
    "Review production maturity and concurrency requirements",
    "https://pocketbase.io/docs/",
    "https://pocketbase.io/",
    "Review release compatibility; isolate admin access and export backups."
  ],
  [
    "Next.js",
    "Frontend",
    "React full-stack websites and dashboards",
    "Build/runtime hosting and server/client boundaries",
    "https://nextjs.org/docs",
    "https://nextjs.org/",
    "Keep secrets server-only, patch releases and cache only appropriate public data."
  ],
  [
    "React",
    "Frontend",
    "Composable client interface",
    "State management and bundle/runtime budgets",
    "https://react.dev/learn",
    "https://react.dev/",
    "Profile renders, validate accessibility and avoid unsafe HTML."
  ],
  [
    "Vue",
    "Frontend",
    "Progressive reactive frontend",
    "State/build choices across apps",
    "https://vuejs.org/guide/introduction.html",
    "https://vuejs.org/",
    "Use component boundaries; never compile untrusted templates."
  ],
  [
    "TypeScript",
    "Languages",
    "Static typing for JavaScript apps",
    "Runtime validation still necessary",
    "https://www.typescriptlang.org/docs/",
    "https://www.typescriptlang.org/",
    "Use strict mode and runtime schemas at trust boundaries."
  ],
  [
    "Python",
    "Languages",
    "API, analytics and automation",
    "Profiling, concurrency and dependency hygiene",
    "https://docs.python.org/3/",
    "https://www.python.org/",
    "Use virtual environments, pinned dependencies, input validation and tests."
  ],
  [
    "Go",
    "Languages",
    "Network services and compact binaries",
    "Explicit error/concurrency management",
    "https://go.dev/doc/",
    "https://go.dev/",
    "Run race tests and dependency checks; configure request timeouts."
  ],
  [
    "Rust",
    "Languages",
    "Memory-safe systems and local agents",
    "Learning curve and compile time",
    "https://doc.rust-lang.org/book/",
    "https://www.rust-lang.org/",
    "Minimize unsafe code, audit dependencies, isolate scoped secrets."
  ],
  [
    "Docker",
    "DevOps",
    "Portable containers and local deployments",
    "Image maintenance and host security",
    "https://docs.docker.com/",
    "https://www.docker.com/pricing/",
    "Pin verified base images; run non-root, minimal capabilities, no Docker socket."
  ],
  [
    "Kubernetes",
    "DevOps",
    "Orchestration for complex multi-service systems",
    "Control-plane/node overhead and complexity",
    "https://kubernetes.io/docs/",
    "https://kubernetes.io/",
    "Use resource requests/limits, network policies and narrow RBAC."
  ],
  [
    "GitHub Actions",
    "DevOps",
    "CI/CD automation",
    "Runner minutes, storage and supply-chain exposure",
    "https://docs.github.com/actions",
    "https://github.com/pricing",
    "Pin trusted actions, minimal token permissions, protect deployment environments."
  ],
  [
    "OpenTelemetry",
    "Monitoring",
    "Vendor-neutral instrumentation/traces/metrics",
    "Telemetry volume and retention costs",
    "https://opentelemetry.io/docs/",
    "https://opentelemetry.io/",
    "Scrub secrets/PII and tune sampling before exporting."
  ],
  [
    "Prometheus",
    "Monitoring",
    "Pull-based metrics and alerting",
    "Cardinality/storage and cluster operations",
    "https://prometheus.io/docs/",
    "https://prometheus.io/",
    "Avoid unbounded labels; configure retention and authenticate access."
  ],
  [
    "Grafana",
    "Monitoring",
    "Visualization and alert workflows",
    "Backend costs and hosted/self-hosted feature differences",
    "https://grafana.com/docs/",
    "https://grafana.com/pricing/",
    "Restrict data source access, set dashboard roles and retention policies."
  ],
  [
    "Cloudflare",
    "Networking",
    "CDN, edge networking and security",
    "Plan quotas and cache/edge behavior",
    "https://developers.cloudflare.com/",
    "https://www.cloudflare.com/plans/",
    "Review caching rules, origin protection and limits before moving traffic."
  ],
  [
    "Amazon S3",
    "Storage",
    "Object storage and lifecycle policies",
    "Request, transfer and retrieval charges",
    "https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html",
    "https://aws.amazon.com/s3/pricing/",
    "Block public access, use scoped credentials and lifecycle policies."
  ],
  [
    "MinIO",
    "Storage",
    "S3-compatible object data infrastructure",
    "Self-hosted capacity, redundancy and licensing",
    "https://docs.min.io/",
    "https://www.min.io/",
    "Confirm distribution/license, encrypt backups and isolate administrative keys."
  ],
  [
    "Keycloak",
    "Auth",
    "Self-hosted identity/OIDC provider",
    "Operational and patching overhead",
    "https://www.keycloak.org/documentation",
    "https://www.keycloak.org/",
    "Use TLS, MFA, secure redirect patterns and scoped clients."
  ],
  [
    "Auth0",
    "Auth",
    "Managed identity federation",
    "MAU/features and commercial limits",
    "https://auth0.com/docs",
    "https://auth0.com/pricing",
    "Validate redirect URLs, maintain token rotation and protect tenant management."
  ],
  [
    "Ollama",
    "AI",
    "Local model inference and experimentation",
    "Hardware, model licenses and output reliability",
    "https://docs.ollama.com/",
    "https://ollama.com/",
    "Use vetted models, measure memory and latency, don't expose local API publicly."
  ],
  [
    "Hugging Face",
    "AI",
    "Model ecosystem and hosted experimentation",
    "Compute/storage and per-model restrictions",
    "https://huggingface.co/docs",
    "https://huggingface.co/pricing",
    "Check each model license/provenance; don't run arbitrary remote code."
  ],
  [
    "PyTorch",
    "AI",
    "Training/inference research and application ML",
    "GPU resources, dependencies and model governance",
    "https://docs.pytorch.org/docs/stable/",
    "https://pytorch.org/",
    "Pin dependencies, validate data and model artifacts; measure before provisioning."
  ],
  [
    "Flutter",
    "Mobile",
    "Cross-platform app UI",
    "Native bridge and platform release complexity",
    "https://docs.flutter.dev/",
    "https://flutter.dev/",
    "Test Android/iOS permission flows and device performance."
  ],
  [
    "React Native",
    "Mobile",
    "Cross-platform JavaScript native interfaces",
    "Native dependencies and performance variation",
    "https://reactnative.dev/docs/getting-started",
    "https://reactnative.dev/",
    "Use accessibility, safe permissions and native profiling."
  ],
  [
    "Android",
    "Mobile",
    "Native Android apps using Kotlin/Compose",
    "Device compatibility and platform policies",
    "https://developer.android.com/guide",
    "https://developer.android.com/",
    "Minimize permissions, target supported SDKs and test real devices."
  ],
  [
    "FastAPI",
    "Backend",
    "Typed Python HTTP APIs with validation",
    "Operational deployment and async-safe dependencies",
    "https://fastapi.tiangolo.com/",
    "https://fastapi.tiangolo.com/",
    "Validate input schemas, restrict CORS/hosts and run non-root."
  ],
  [
    "Nginx",
    "Networking",
    "Reverse proxy and static content delivery",
    "Configuration/patching and TLS management",
    "https://nginx.org/en/docs/",
    "https://nginx.org/",
    "Use constrained upstreams, request limits and explicit host validation."
  ]
,["Neon","Database","Managed serverless Postgres with branching and scaling choices","Compute, branch storage, network and restore retention costs","https://neon.com/docs","https://neon.com/docs/introduction/plans","Use separate test branches with sanitized data, pooled/scoped connection and verified restore history."],["Turso","Database","SQLite-compatible local/sync or managed database options","Engine/SDK/version compatibility, reads/writes/sync/storage costs","https://docs.turso.tech/introduction","https://turso.tech/pricing","Validate selected engine and sync/conflict semantics, scoped credentials and backups."],["Upstash","Database","Managed Redis-compatible caching and command-metered use cases","Background requests, storage and plan/upgrade charges","https://upstash.com/docs/redis/overall/getstarted","https://upstash.com/docs/redis/overall/billing","Set TTL and scoped server-side credentials; measure command count, persistence and cost."],["IBM Cloud","Cloud","Enterprise VPC and cloud services","Region/capacity/account catalog complexity","https://cloud.ibm.com/docs/overview?topic=overview-get-started-checklist","https://cloud.ibm.com/catalog","Use scoped account/resource groups, test VPC access and price volumes/transfer separately."],["Akamai Cloud / Linode","Hosting","Linux VM and hosted infrastructure","OS maintenance and region/component charges","https://techdocs.akamai.com/cloud-computing/docs/getting-started","https://www.akamai.com/cloud/pricing/cpu","Review SSH/firewall/backups, selected region and actual VM/volume/traffic costs."],["Fly.io","Hosting","Machine-based container application deployments","Region/runtime/volume/network and plan usage","https://docs.fly.io/reference/fly-launch","https://fly.io/pricing/","Review intended config and cost before deploy; ensure data persistence and secret isolation."]];
export const catalog:Tech[]=rows.map(([name,category,purpose,tradeoff,docs,pricing,guide])=>({name,category,purpose,tradeoff,docs,pricing,guide}));
export const categories=["All",...Array.from(new Set(catalog.map(x=>x.category)))];
