import learning from "./cloud-learning.json";import {listProjectTypes} from "./project-wizard.mjs";
const supported={
  "AWS": {
    "frontend": [
      "EC2"
    ],
    "api": [
      "EC2",
      "Lambda"
    ],
    "database": [
      "RDS"
    ],
    "storage": [
      "S3"
    ],
    "jobs": [
      "Lambda",
      "EC2"
    ],
    "security": [
      "IAM / Billing"
    ]
  },
  "Google Cloud": {
    "frontend": [
      "Cloud Run"
    ],
    "api": [
      "Cloud Run"
    ],
    "database": [
      "Cloud SQL"
    ],
    "storage": [
      "Cloud Storage"
    ],
    "jobs": [
      "Cloud Run"
    ],
    "analytics": [
      "BigQuery"
    ],
    "security": [
      "IAM / Cloud Billing"
    ]
  },
  "Microsoft Azure": {
    "frontend": [
      "App Service"
    ],
    "api": [
      "App Service",
      "Azure Virtual Machines"
    ],
    "database": [
      "Azure SQL"
    ],
    "storage": [
      "Blob Storage"
    ],
    "jobs": [
      "Azure Virtual Machines"
    ],
    "security": [
      "Cost Management"
    ]
  },
  "Oracle Cloud": {
    "frontend": [
      "Compute"
    ],
    "api": [
      "Compute"
    ],
    "database": [
      "Autonomous Database"
    ],
    "storage": [
      "Object Storage"
    ],
    "jobs": [
      "Compute"
    ],
    "security": [
      "VCN / IAM"
    ]
  },
  "Vercel": {
    "frontend": [
      "Projects / Deployments",
      "Domains"
    ],
    "api": [
      "Functions"
    ],
    "security": [
      "Projects / Deployments"
    ]
  },
  "Supabase": {
    "database": [
      "Database"
    ],
    "auth": [
      "Auth"
    ],
    "storage": [
      "Storage"
    ],
    "security": [
      "Local development"
    ]
  },
  "Cloudflare": {
    "frontend": [
      "Pages / Workers Static Assets",
      "DNS / CDN"
    ],
    "api": [
      "Workers"
    ],
    "storage": [
      "R2"
    ],
    "security": [
      "DNS / CDN"
    ]
  },
  "Firebase": {
    "database": [
      "Cloud Firestore"
    ],
    "auth": [
      "Authentication"
    ],
    "storage": [
      "Cloud Storage"
    ],
    "security": [
      "Emulator Suite"
    ]
  },
  "Render": {
    "frontend": [
      "Static Site"
    ],
    "api": [
      "Web Service"
    ],
    "database": [
      "Datastore / Worker"
    ],
    "jobs": [
      "Datastore / Worker"
    ],
    "security": [
      "Web Service"
    ]
  },
  "Railway": {
    "frontend": [
      "Service"
    ],
    "api": [
      "Service"
    ],
    "database": [
      "Database / volume"
    ],
    "jobs": [
      "Service"
    ],
    "security": [
      "Service"
    ]
  },
  "DigitalOcean": {
    "frontend": [
      "App Platform"
    ],
    "api": [
      "App Platform",
      "Droplets"
    ],
    "database": [
      "Managed Databases"
    ],
    "jobs": [
      "Droplets"
    ],
    "security": [
      "App Platform"
    ]
  },
  "Hetzner": {
    "frontend": [
      "Cloud Servers"
    ],
    "api": [
      "Cloud Servers"
    ],
    "jobs": [
      "Cloud Servers"
    ],
    "security": [
      "Firewalls"
    ]
  },
  "Local / self-hosted": {
    "frontend": [
      "Docker / Compose",
      "Local reverse proxy"
    ],
    "api": [
      "Docker / Compose"
    ],
    "database": [
      "SQLite"
    ],
    "jobs": [
      "Docker / Compose"
    ],
    "security": [
      "Local reverse proxy"
    ]
  },
  "IBM Cloud": {
    "frontend": [
      "VPC Virtual Server"
    ],
    "api": [
      "VPC Virtual Server"
    ],
    "jobs": [
      "VPC Virtual Server"
    ],
    "security": [
      "IAM / Billing"
    ]
  },
  "Akamai Cloud / Linode": {
    "frontend": [
      "Linode Compute"
    ],
    "api": [
      "Linode Compute"
    ],
    "jobs": [
      "Linode Compute"
    ],
    "security": [
      "Cloud Manager"
    ]
  },
  "Netlify": {
    "frontend": [
      "Projects / Deploy previews"
    ],
    "api": [
      "Functions / runtime"
    ],
    "security": [
      "Projects / Deploy previews"
    ]
  },
  "Fly.io": {
    "frontend": [
      "Machines",
      "Fly Launch"
    ],
    "api": [
      "Machines"
    ],
    "jobs": [
      "Machines"
    ],
    "security": [
      "Fly Launch"
    ]
  }
} as const;
const requirements={
  "ecommerce": [
    "frontend",
    "api",
    "database",
    "auth",
    "storage",
    "payment",
    "security"
  ],
  "delivery": [
    "frontend",
    "api",
    "database",
    "auth",
    "storage",
    "realtime",
    "maps",
    "payment",
    "security"
  ],
  "saas": [
    "frontend",
    "api",
    "database",
    "auth",
    "jobs",
    "security"
  ],
  "seo": [
    "frontend",
    "api",
    "jobs",
    "externaldata",
    "security"
  ],
  "payments": [
    "frontend",
    "api",
    "database",
    "auth",
    "payment",
    "security"
  ],
  "editing": [
    "frontend",
    "api",
    "storage",
    "jobs",
    "gpu",
    "security"
  ],
  "ai": [
    "frontend",
    "api",
    "database",
    "gpu",
    "jobs",
    "security"
  ],
  "website": [
    "frontend",
    "security"
  ],
  "qrparking": [
    "frontend",
    "api",
    "database",
    "auth",
    "realtime",
    "maps",
    "telephony",
    "payment",
    "security"
  ],
  "mobile": [
    "frontend",
    "api",
    "database",
    "auth",
    "storage",
    "security"
  ]
};
const capabilityLabels={
  "frontend": "User interface / delivery",
  "api": "Server API",
  "database": "Data storage / database",
  "auth": "End-user authentication",
  "storage": "Media / object storage",
  "jobs": "Background work",
  "analytics": "Analytical queries",
  "security": "Access, cost and deployment review",
  "payment": "Payment processing (external)",
  "realtime": "Realtime updates",
  "maps": "Location / maps / routing",
  "telephony": "Masked telephony",
  "externaldata": "Authorized external data",
  "gpu": "Local or hosted AI/GPU workload"
} as const;
type Capability=keyof typeof capabilityLabels;
type Key=keyof typeof requirements;
type Provider=keyof typeof supported;
export function deploymentRecipe(projectId:string,providerName:string){const project=listProjectTypes().find(p=>p.id===projectId);const provider=learning.find(p=>p.name===providerName);if(!project||!provider||!Object.hasOwn(supported,providerName)||!Object.hasOwn(requirements,projectId)||!project.candidates.includes(provider.name))throw Error("Choose an actual project hosting candidate");const serviceMapping=supported[providerName as Provider] as Partial<Record<Capability,readonly string[]>>;const required=requirements[projectId as Key] as Capability[];const rows=required.map(key=>{const mapped=serviceMapping[key]??[];const services=mapped.map(name=>{const row=provider.services.find(s=>s[0]===name);if(!row)throw Error("Missing source walkthrough");return {name:row[0],purpose:row[1],cost:row[2],security:row[3],docs:row[4]}});return {capability:capabilityLabels[key],services,coverage:services.length?"guide_available":"separate_design_required"}});return {project:project.label,provider:provider.name,provider_pricing:provider.pricing,provider_free:provider.free,eligibility:provider.eligibility,rows,local_steps:project.setup,provider_steps:provider.beginner,advanced_steps:provider.advanced,limitations:["This is a source-linked deployment walkthrough for a hosting candidate, not a complete production architecture or live provisioning.","Guide available means the learning center contains a relevant service, not a guarantee it meets the workload. Separate design required means the selected provider guide does not cover the capability; choose/check separately and price it.","Frontend for mobile means app/backend integration guidance; actual mobile store distribution, device testing and client builds are separate. Cloud compute is generic, not verified workload/GPU suitability.","RLS/auth, private data, permissions, region, availability, scale, exact service quota, eligible commercial free tier and rates must be verified before any deployment. No provider access or automatic actions."]};}
export const allRecipePairs=()=>listProjectTypes().flatMap(p=>p.candidates.map(provider=>({project:p.id,provider})));
