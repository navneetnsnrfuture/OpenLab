# OpenLab static public workspace

Canonical URL: https://openlab.nsnrfuture.com/lab (the same site's root redirects to /lab).

This is a separate static browser workspace, not the localhost-only private OpenLab application. It provides 59 technology guides, 20 detailed database profiles, 10 project playbooks, an exact decimal estimate, a bounded normalized CSV analysis, and static screening of redacted npm manifests or Dockerfile text. No uploads, server persistence, provider account connections, package installs or code execution. Never paste credentials or sensitive billing data. CSV analysis is a limited subset: 256 KiB, 2,000 rows, 6 decimal places, exact per-currency net/gross/credits and top provider/service groups; no conversion, mapping, budgets, forecasts or invoice verification.

Repo Explorer makes explicit public GitHub HTTPS requests only after the user clicks lookup/search. No token, private repository, repository clone or working-status claim. GitHub sees public search terms, repo names and the visitor's network address. No other browser network interactions. The CSP restricts outbound connections to api.github.com; the static review never fetches or executes code. A missing finding does not establish safety.

The source catalog, project/database playbooks and static review are browser-compatible copies from verified local v0.2 main 171f9d8b6f392cbe3d35ad50c1fd321dc997ccba; Repo Explorer removes Node User-Agent and uses no credentials or referrer. The full local application remains private (localhost); do not deploy those API endpoints publicly.

Verification: node tests, static local server and Playwright desktop/mobile synthetic fixtures, including request allowlisting and no external calls before explicit GitHub button. Static deployment publishes only reviewed lab/ assets and vercel.json, not the local app or runtime files.

Developer Toolkit adds bounded browser-only JSON formatting, synthetic JWT header/payload decoding (no signature verification), secure browser UUID v4 and numeric five-field cron explanation (no scheduling/execution). No regex execution or credentials. Theme is neutral light/dark; no theme state stored. OpenEdit is a concept guide with curated public repo presets, not an autonomous editing agent.
