# OpenLab public lab

The static public docs and browser-only cost estimator are independent of the localhost-only OpenLab application (formerly OpenCostLab). No cloud credentials, networked API, telemetry, third-party JavaScript, or secrets. Input calculations use BigInt exact fixed-point decimal math, rounded independently to two cents. Estimates are not provider invoices. Browser-local modules are isolated from the private cost engine.

Deployment scope: static `public-lab/` only, project root with Vercel's static preset. Canonical URL is `https://openlab.nsnrfuture.com/lab`; root redirects to `/lab`. The local application must never be deployed as this public surface. Read the repository root README and SECURITY.md to self-host the full tool privately.

CI: Node tests for arithmetic, validation and no-network design; Playwright Chromium desktop/mobile checks and screenshots. All fixtures synthetic. 
