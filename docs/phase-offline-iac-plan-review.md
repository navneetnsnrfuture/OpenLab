# Offline infrastructure plan aggregate review

Optional Python 3.11+ POSIX local CLI reviews a trusted existing full Terraform/OpenTofu plan JSON. This is NOT a plan generator, a shell runner, a provider connector, a cost simulator, a policy/security audit, or an apply/approval tool. It never executes IaC, reads provider config, loads credentials, accesses the network or writes plan state.

**A plan JSON can contain cleartext secrets even if marked sensitive.** Keep it in your private local workspace and never upload it to OpenLab, CI, GitHub, a public API, or chat. Use only an already generated authorized local plan, never state files or plans from strangers. The CLI reads all bounded JSON bytes in-process but outputs only aggregate counts/closed labels, not actual values. It is not a hostile-input sandbox, memory isolation boundary, or secure deletion tool.

```sh
chmod 600 /your/private/local-plan.json
python tools/iac_plan_review.py --file /your/private/local-plan.json --confirm-local-plan-only
```

Plan source is an operator-produced `show -json` full plan file. The CLI never invokes that command, generates a plan or refreshes resources. Actual CI uses OpenTofu 1.12.13 OCI image pinned by digest sha256:7ef3f8e7cef9ea30b53e27a00ddfd9029a03153e45f1135ab0181a7a09de4309 and creates a disposable synthetic OpenTofu built-in terraform_data plan in an isolated network-disabled container, no external provider, backend, cloud API, apply, or user files. Terraform-format synthetic fixtures use official representation; Terraform binary compatibility is not independently tested.

Supported format versions 1.0, 1.1, 1.2 for a narrow known action subset; required configuration, planned_values and terraform_version plan markers, no state-only values marker. Missing change/drift arrays are unknown (null), not zero; present empty arrays yield zero. Multiple actions count as one entry, with replacement order separated: delete→create or create→delete. Delete/create-inclusive counts are number of change entries containing those actions, not unique logical resources or proof of destruction. Data resource delete may be state bookkeeping rather than physical deletion. Duplicate address+deposed keys within an array rejected; these are checked internally but never printed. Unknown action/mode or malformed fields refuse with generic manual-review error. Import/move marker counts only, no ID/address. Resource drift separate from proposed changes, not included in plan totals. Unreviewed deferred/action invocation collection counts reported if present. Other plan flags applyable/complete/errored are only reported booleans or unknown, never proof of readiness. No checks, permissions, actual side-effects or dependencies evaluated.

Mode/type breakdown uses only a small fixed public type-name allowlist and managed/data; every other type is grouped as other_type. Type labels are unverified declarations, not provider attribution. No before/after, sensitive values, provider aliases, configuration, URLs, IDs, addresses, variable/output contents or raw input hash in output. Review aggregate counts before sharing because counts can themselves reveal workload information. File bound 4 MiB, each change array at most 5,000; owner-only regular file, no symlinked components, hardlinks, parent traversal, special files, group/other access. Source identity checked around bounded read. Errors sanitized. Output always manual_review_required; no automatic approval, cost estimate, or execution.

Official references: [OpenTofu JSON output](https://opentofu.org/docs/v1.12/internals/json-format/), [Terraform JSON output](https://developer.hashicorp.com/terraform/internals/json-format), [Terraform show warning](https://developer.hashicorp.com/terraform/cli/commands/show).

## Visual local aggregate workspace

Open IaC plan review in the private workspace and paste only sanitized exact CLI output. Browser clears textarea after submit, strict bounded canonical integer/duplicate-key/schema/count consistency checks, shows planned action totals and separate reported drift/unknown flags, explicit local normalized export. Never import a raw plan or secrets; no apply/approval/cost/security/running cloud connection. Actual network-disabled OpenTofu synthetic fixture through CLI to JS parser tested.
