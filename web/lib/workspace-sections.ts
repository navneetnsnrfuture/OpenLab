export const workspaceGroups=[
  [
    "Start",
    [
      [
        "Build My Project",
        "▣",
        "project wizard beginner idea deployment free hosting"
      ],
      ["Projects","▤","project task checklist progress deployment environment plan"],
      ["Stack review","◇","project code repository manifest frameworks sdk cloud api database usage hints cost review"],
      [
        "Cloud Learning",
        "◇",
        "learn cloud provider service tutorial"
      ],
      [
        "Overview",
        "▦",
        "dashboard home summaries"
      ]
    ]
  ],
  [
    "Cloud & cost",
    [
      [
        "Cost calculator",
        "∑",
        "price calculate cost per user monthly rates"
      ],
      [
        "Billing import",
        "⇩",
        "invoice csv upload"
      ],
      [
        "Billing intelligence",
        "◉",
        "budget mapping trends gross net credits"
      ],
      ["Billing comparison","⇄","before after observed bill comparison cost change net credits variance"],
      [
        "Resource review",
        "▦",
        "cpu ram memory bulk resource inventory utilization"
      ],
      [
        "Optimization",
        "↗",
        "idle rightsizing performance review"
      ],
      [
        "Scenarios",
        "◴",
        "runtime fixed variable scheduling what if"
      ],
      [
        "Rate library",
        "≡",
        "compare equivalent manual rates pricing"
      ],
      ["Rate source review","≡","aws azure gcp public retail native rate source reference exact"],
      [
        "Credit finder",
        "☆",
        "free credits research provider trials"
      ],
      [
        "Free tier planner",
        "∑",
        "zero budget allowance overage credit scenario"
      ],
      [
        "Connections",
        "⌁",
        "read only provider import setup account"
      ]
    ]
  ],
  [
    "Architecture & data",
    [
      [
        "Architecture",
        "⌘",
        "stack advisor workloads design"
      ],
      [
        "Scale planning",
        "↗",
        "1000000 users traffic growth daily annual"
      ],
      [
        "Digital twin",
        "⌬",
        "runtime dependency what if graph"
      ],
      [
        "Failure & traffic",
        "◎",
        "outage cache storage price simulation"
      ],
      [
        "Technology guides",
        "◇",
        "encyclopedia language frontend backend DevOps"
      ],
      [
        "Compare",
        "⇄",
        "technology database comparison"
      ],
      [
        "Project playbooks",
        "▤",
        "project use cases database profiles"
      ],
      [
        "Table preview",
        "▤",
        "csv sample inspect columns duplicates filter database"
      ],
      [
        "SQL advisor",
        "◎",
        "query static SQL optimization"
      ],
      [
        "Migration plan",
        "⇥",
        "database migration rollback checklist"
      ],
      ["Migration metadata review","⇥","database migration readiness offline compare actual metadata reports mapping unknown"],
      ["Database metadata","▤","database manager inspect metadata table column index foreign key redis mongo sqlite postgres mysql duckdb"],
      ["Schema diff","⇄","schema comparison logical type constraints database migration"]
    ]
  ],
  [
    "Developer & security",
    [
      [
        "Repo Explorer",
        "⌘",
        "github repositories open source stars search"
      ],
      [
        "Developer tools",
        "⌘",
        "json jwt uuid cron docker http toolkit"
      ],
      ["API contract review","⌘","openapi swagger api paths methods security declarations"],
      ["Cloud permissions","◇","aws gcp azure iam rbac roles policy authorization static wildcard"],
      ["Diagnostic reports","◎","local certificate tls ssl http hardware cpu ram diagnostic report metadata"],
      ["DNS record review","◎","domain DNS normalized records A AAAA CNAME MX TTL static"],
      [
        "Static review",
        "◇",
        "manifest dockerfile static security review"
      ],
      [
        "Dependency inventory",
        "◈",
        "npm sbom cyclonedx osv advisory component"
      ],
      ["Python dependencies","◈","python pypi pip requirements components library declarations osv security"],
      [
        "Log sample",
        "▥",
        "monitoring latency p95 errors performance"
      ]
    ]
  ],
  [
    "Business & advanced",
    [
      [
        "Personal cloud",
        "⌂",
        "hardware electricity self host energy"
      ],
      [
        "Business analytics",
        "▥",
        "profit profitability burn runway break even payroll"
      ],
      [
        "AI & GPU cost",
        "∑",
        "token model gpu vram memory directory inference"
      ],
      [
        "Report shelf",
        "▧",
        "save local session reports"
      ],
      ["IaC plan review","⇥","terraform opentofu infrastructure plan dry run aggregate change replacement drift review"],
      [
        "Policy preview",
        "◌",
        "automation threshold dry run budget"
      ],
      ["Local agent plan","⌁","rust offline local agent dry run validation plan permissions"],
      ["Signed manifest verification","◇","ed25519 recipe signature manifest public key fingerprint offline verification"],
      [
        "Recipe desk",
        "▣",
        "community declarative recipe validation"
      ]
    ]
  ]
] as const;
export type WorkspaceTab=typeof workspaceGroups[number][1][number][0];
export type WorkspaceSection=readonly [WorkspaceTab,string,string];
export const workspaceSections:readonly WorkspaceSection[]=workspaceGroups.flatMap(([,rows])=>rows as readonly WorkspaceSection[]);
