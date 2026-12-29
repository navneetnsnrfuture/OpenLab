# OpenLab — local developer toolbox and model/GPU references

The toolbox is local browser-side data processing only. No network requests, arbitrary JavaScript/shell/regex execution, SQL execution, container build, JWT verification, job scheduling, model inference or provider credentials. Use synthetic or redacted input. Never transmit tool inputs to a server, telemetry, console, persistent storage or third-party service; render outputs as text, not HTML. Any copy/export should be a deliberate user action.

## Developer-toolbox functions

    import { formatJson, decodeJwt, validateUuid, generateUuid, explainCron,
             reviewDockerfile, reviewHttpHeaders } from "../web/lib/devtools.mjs";

### JSON formatter

    formatJson('{"count":900719925474099312345,"items":[true,null]}', 2)

Returns kind=json_format, top_level_type, formatted and compact JSON strings, assumptions. Indent 2 or 4 spaces. Input ≤128 KiB UTF-8, 64 levels, 50,000 nodes; each output ≤512 KiB. Preserves original numeric lexemes including large numbers, exponents and -0 without JavaScript Number coercion. Strings retain their decoded meaning, with HTML-sensitive characters rendered as JSON escapes. Duplicate decoded keys (including equivalent Unicode escapes), invalid Unicode, malformed JSON and output-limit overflow fail explicitly. Attacker-provided keys remain text rather than being assigned to objects, and no evaluation occurs. This is syntactic formatting, not validation against a schema or an HTML sanitizer. [JSON format reference (RFC 8259)](https://www.rfc-editor.org/rfc/rfc8259).

### JWT decode only

Three-segment compact synthetic JWT input ≤16 KiB. Strict canonical base64url segments, valid UTF-8 object JSON in header and payload; invalid encoding, duplicate keys and oversized structures are rejected. Signature segment may be empty for synthetic unsecured-token inspection; any encoding check is not verification. Return kind=jwt_decode_only, header/payload as lossless formatted JSON **strings**, signature_present, notice, limitations. No raw token, signature bytes, key lookup or cryptographic verification. Never use decoded claims to grant access, authenticate, accept issuer/audience/expiration or trust a token. Use test tokens only; this feature must not collect real secrets. [JWT standard (RFC 7519)](https://www.rfc-editor.org/rfc/rfc7519).

### UUID generation and canonical-format validation

    generateUuid(3)
    validateUuid("550e8400-e29b-41d4-a716-446655440000")

Generation uses the platform's crypto.randomUUID only (1–50 version-4 values, no insecure fallback); if unavailable, fail. Returns kind=uuid_v4_generation, uuids and notice. Validation returns format_valid, valid, normalized (canonical lowercase) or null, version or null, variant, notice. Supports recognizable RFC variant and versions 1–8, plus Nil and Max special values; reserved variants/versions have valid=false even if their hex formatting is canonical. No timestamp, allocation, provenance or global uniqueness verification. Braces, URN forms and surrounding whitespace are outside this subset. [UUID standard (RFC 9562)](https://www.rfc-editor.org/rfc/rfc9562).

### Numeric cron explainer

    explainCron("*/15 8-18/2 1,15 1-12 1-5")

Returns kind=cron_explanation, fields (field, expression, numeric matches[], description), day_semantics and limitations. The public toolkit's bounded numeric five-field subset is retained: minute 0–59, hour 0–23, day-of-month 1–31, month 1–12, day-of-week 0–6 (Sunday=0), ascending ranges, lists, positive wildcard/range steps. Input ≤512 UTF-8 bytes, field ≤100 chars, at most 60 list components. No named days/months, Sunday 7, seconds, time zones, macros, commands or extensions. Day-of-month/day-of-week both restricted conventionally use OR in traditional Vixie/Cronie cron; other schedulers and wildcard-step/list semantics can differ. Field matches are not actual calendar matches (29–31 may be invalid for some months), and DST/time-zone behavior is not simulated. No next-run time, schedule creation or action is performed. See the [Cronie crontab manual](https://github.com/cronie-crond/cronie/blob/master/man/crontab.5).

### Static Dockerfile review

Paste a redacted Dockerfile, up to 64 KiB UTF-8, 1000 lines and 200 logical instructions. Standard simple line continuation supported; unsupported custom escape directives, heredoc/ambiguous shell redirection, unrecognized commands and malformed continuations are rejected. No build, image pull, external frontend request or shell parsing/execution. Returns kind=static_dockerfile_review, instruction_count, stage_count, generic findings (code/severity/title/explanation/recommendation/line), total_findings, findings_truncated and limitations. At most 80 findings displayed.

Prompts cover non-digest-pinned or dynamic base references, visible custom frontend directive, broad context copy, ADD, possible credential-like ARG/ENV text, download-to-shell pattern, deferred ONBUILD, final-stage user and visible health check. No source names/values, actual paths, image references or secrets are echoed. No assessment of actual image CVEs, credential leaks, effective runtime UID, inherited configuration, build context, shell literal meaning, .dockerignore or orchestrator behavior. Review the complete configuration and build in a separately authorized environment. [Dockerfile official reference](https://docs.docker.com/reference/dockerfile/).

### Static HTTP response-header review

Paste **one** response header block (optional textual HTTP/1.x, HTTP/2 or HTTP/3 status line), ≤16 KiB UTF-8 and 100 header fields. Remove authorization, request-cookie and token headers entirely. For Set-Cookie inspection use synthetic cookie values or the placeholder REDACTED (accepted alternatives [REDACTED], <redacted>, synthetic). Do not paste real cookie/credential values. Response body, multiple blocks, folded headers, invalid names/control characters and unsupported status formats are rejected. No URL input or HTTP request. Return kind=static_http_header_review, header_count, status_code or null, generic findings and limitations. No raw header names/values, cookie strings or response body are included in the report.

Prompts consider visible CSP (including exception keywords and report-only limitations), HSTS/zero max-age, nosniff, frame policy, referrer/cache policy, wildcard CORS and credentials, repeated policy fields, redacted cookie attributes and SameSite=None without Secure. Missing policies may be entirely appropriate for particular response types. Wildcard Access-Control-Allow-Origin with credentialed requests is generally not accepted by browsers; it is not automatically proof of data exposure. This tool does not verify actual TLS, CSP enforcement, browser requests, cookies, auth, CORS, proxy configuration, data exposure or exploitability. Use [HTTP semantics (RFC 9110)](https://www.rfc-editor.org/rfc/rfc9110), [Fetch standard](https://fetch.spec.whatwg.org/), [Content Security Policy](https://www.w3.org/TR/CSP3/) and appropriate framework/browser documentation when reviewing the real deployment.

## AI/GPU directory

    import { AI_GPU_DIRECTORY, AI_GPU_DIRECTORY_NOTICE, searchAiGpuDirectory } from "../web/lib/devtools-model-directory.mjs";
    const examples = searchAiGpuDirectory("", "gpu");

A curated static set of 14 primary-source documentation references for model, hosted, GPU and runtime categories. Search by bounded text up to 120 characters or category; no external requests. Each entry contains id, name, provider, category, source_url, purpose, memory_note and cost_note. Source links were reviewed from publisher/vendor pages; no prices, measured memory, performance or claimed fit is cached. Entries are examples rather than the latest or comprehensive inventory. Verify exact checkpoint, license/access, context, quantization, backend, assigned hardware and current rates. No links are opened automatically and no model is downloaded.

- Model sources: [Meta Llama](https://github.com/meta-llama/llama-models), [Google Gemma](https://gemma.ai/), [Qwen3](https://github.com/QwenLM/Qwen3), [Microsoft Phi-3 Mini 4K](https://huggingface.co/microsoft/Phi-3-mini-4k-instruct), [DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1), [Mistral models](https://docs.mistral.ai/models/), [IBM Granite 3.3](https://github.com/ibm-granite/granite-3.3-language-models).
- Hosted references: [OpenAI API models](https://developers.openai.com/api/docs/models), [Claude models](https://platform.claude.com/docs/en/models/overview).
- Hardware references: [NVIDIA A100](https://www.nvidia.com/en-us/data-center/a100/), [NVIDIA H100](https://www.nvidia.com/en-us/data-center/h100/), [AMD MI300X](https://www.amd.com/en/products/accelerators/instinct/mi300/mi300x.html), [RTX 30-series laptop GPUs](https://www.nvidia.com/en-us/geforce/laptops/30-series/).
- Runtime: [Apple MLX](https://github.com/ml-explore/mlx).

Use the separate AI cost planner with verified manual rates/counts. Weight-only calculations are not actual VRAM allocation/fit; use representative workload measurement and official backend/hardware compatibility guidance. Never assume free access, credit eligibility, current prices or actual model performance.

## Verification

From web/: npm run test:unit. Synthetic inputs only. Tests cover exact large-number JSON, duplicate keys, encoding, JWT decode-only limits, UUID v4 generation/validation, bounded cron syntax/day semantics, Docker and HTTP review privacy/limits, and static directory search. No real JWTs, credentials, URLs, command execution, images, databases or model inference are used. The complete dashboard requires separate integrated UI verification; local tests are not evidence of an unhackable or production-secure application.
