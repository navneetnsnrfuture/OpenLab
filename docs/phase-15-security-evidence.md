# Phase 15 security evidence — bounded release preflight

**Status: partial self-check, not independently audited or production-ready.** The public static site and localhost-only private app have intentionally different threat models. The public deployment must not contain private FastAPI/Next API or credential collectors. Preflight validates the exact reviewed Vercel static-only redirect/header/CSP (self scripts/styles/fonts, connect only explicit public GitHub, object/base/form/frame none), bounded public asset types/names/size, rejects hidden/linked files and narrow common credential markers, checks existing local Compose loopback API/no host port and nonroot/read-only/cap-drop/no-new-privileges/telemetry/log baseline, creates deterministic SHA256 source hashes of public assets/config and dependency files. GitHub workflow uses read-only checkout, no deployment or secrets. Actual runtime/browser CI separately exercises policy and application workflows. This is a narrow regression screen, not full secret detection, exhaustive static analysis, license verification, complete deployed SBOM, signed release or proof of secure deployment.

## Self-check coverage (not ASVS certification)

| Security area | Evidence / limitations |
|---|---|
| Public trust boundary | Exact static CSP and asset preflight; browser synthetic tests reject unintended requests; canonical HTTPS checked separately. No hosted private engine. |
| Local threat boundary | Loopback-only Compose and nonroot/read-only containers; existing token/origin/Host/size tests. Single-user localhost only; no MFA/passkeys/RBAC/multitenancy. |
| Credentials | No credential fields in public/private dashboards; optional explicit local AWS CLI separately mock-tested; Rust dry-run validator rejects credential/network/cloud-write operations. Vault/OS keychain, rotation/revocation, independently reviewed executor and key lifecycle planned. |
| Data/validation | Bounded file/text parsing, duplicate key tests where applicable, browser memory, explicit exports, CSV formula guard, source provenance and no fabricated metrics. No production user data used. Need comprehensive adversarial fuzz, tenancy, encryption/backup review before hosted use. |
| Dependencies/release | npm audit in CI, exact package/requirements/Cargo lock inputs, source preflight SHA256 and component-only unsigned BOM draft/exact supplied advisory match. No exhaustive current CVE/license/SBOM coverage, signing, verified provenance, pinned complete upstream workflow supply chain or independent audit. |
| Operations | No write execution, automation/migration/failure tests only declarative planning. No production incident response, privileged audit trail, restore drills, multi-account auth or operational kill switch yet. |

Independent threat modeling and an ASVS2-aligned assessment covering actual application and deployment are required before any privileged internet-facing product. No unresolved critical security findings should be waived for publication. Public static low-risk scope is not equivalent to private multi-user readiness.

Canonical-link regression now also validates current README clone/home URLs, exact public canonical metadata, and rejects removed hostname/repository links in current public assets/docs; actual [CI 52440404376](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52440404376). Narrow source check only, not DNS/TLS/branding ownership validation.
