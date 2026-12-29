#![forbid(unsafe_code)]
//! OpenLab's offline, declarative plan validator starter. There is no executor.

use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;

pub const MAX_INPUT_BYTES: usize = 64 * 1024;
pub const SCHEMA_VERSION: u8 = 1;
const MAX_OPERATIONS: usize = 8;

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum ScopeMode {
    LocalOnly,
    HypotheticalAwsBillingOnly,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Scope {
    mode: ScopeMode,
    network: bool,
    cloud_mutations: bool,
    credential_access: bool,
    filesystem_access: bool,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum CostAssumption {
    NoProviderRequest,
    ProviderFeesUnknown,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
enum Grant {
    BillingFileMapping,
    InventoryReview,
    MetricsReview,
    LocalReportExport,
    AwsBillingReview,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum BillingProvider {
    Manual,
    AwsExport,
    AzureExport,
    GoogleCloudExport,
    OtherExport,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum Layout {
    Normalized,
    Long,
    Wide,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum InventoryCategory {
    Compute,
    Storage,
    Database,
    Network,
    Other,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum MetricSet {
    CpuRamHours,
    CostUsage,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum ReportFormat {
    Json,
    Csv,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum Destination {
    StdoutOnly,
}

/// Closed tagged schema. Every field is an enum, bounded integer or boolean.
/// No paths, arbitrary labels, account IDs, URLs, tokens or executable text.
#[derive(Debug, Deserialize, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum Operation {
    BillingFileMapping {
        provider: BillingProvider,
        layout: Layout,
    },
    InventoryReview {
        category: InventoryCategory,
    },
    MetricsReview {
        metric_set: MetricSet,
    },
    LocalReportExport {
        format: ReportFormat,
        destination: Destination,
    },
    AwsBillingReview {
        max_pages: u8,
        fee_acknowledged: bool,
    },
}

impl Operation {
    fn grant(&self) -> Grant {
        match self {
            Self::BillingFileMapping { .. } => Grant::BillingFileMapping,
            Self::InventoryReview { .. } => Grant::InventoryReview,
            Self::MetricsReview { .. } => Grant::MetricsReview,
            Self::LocalReportExport { .. } => Grant::LocalReportExport,
            Self::AwsBillingReview { .. } => Grant::AwsBillingReview,
        }
    }
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema_version: u8,
    dry_run: bool,
    scope: Scope,
    cost_assumption: CostAssumption,
    grants: Vec<Grant>,
    operations: Vec<Operation>,
}

/// Only fixed messages and enum labels may escape validation. In particular,
/// never surface serde's error text, which may contain arbitrary input strings.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PlanError {
    InputLimit,
    InvalidSchema,
    UnsupportedVersion,
    DryRunRequired,
    ForbiddenScope,
    OperationCount,
    GrantMismatch,
    ScopeMismatch,
    InvalidFeeAssumption,
    AwsPageLimit,
    AwsFeeAcknowledgment,
}

impl PlanError {
    pub fn code(self) -> &'static str {
        match self {
            Self::InputLimit => "input_limit",
            Self::InvalidSchema => "invalid_schema",
            Self::UnsupportedVersion => "unsupported_version",
            Self::DryRunRequired => "dry_run_required",
            Self::ForbiddenScope => "forbidden_scope",
            Self::OperationCount => "operation_count",
            Self::GrantMismatch => "grant_mismatch",
            Self::ScopeMismatch => "scope_mismatch",
            Self::InvalidFeeAssumption => "invalid_fee_assumption",
            Self::AwsPageLimit => "aws_page_limit",
            Self::AwsFeeAcknowledgment => "aws_fee_acknowledgment",
        }
    }

    pub fn message(self) -> &'static str {
        match self {
            Self::InputLimit => "Plan exceeds the 64 KiB input limit.",
            Self::InvalidSchema => "Invalid plan structure or unsupported field/value.",
            Self::UnsupportedVersion => "Only plan schema version 1 is supported.",
            Self::DryRunRequired => "dry_run must be true. No execution mode is supported.",
            Self::ForbiddenScope => "Scope must prohibit network, cloud mutations, credential and filesystem access.",
            Self::OperationCount => "Provide 1–8 unique operation kinds in this limited plan.",
            Self::GrantMismatch => "Plan grant labels must be unique and exactly match requested operation kinds.",
            Self::ScopeMismatch => "Operation kinds are incompatible with the selected scope mode.",
            Self::InvalidFeeAssumption => "Use the explicit cost assumption for this scope. No free-provider claim is accepted.",
            Self::AwsPageLimit => "Hypothetical AWS billing page cap must be 1–5.",
            Self::AwsFeeAcknowledgment => "A hypothetical AWS billing-only plan requires acknowledging possible provider fees.",
        }
    }
}

#[derive(Debug, Serialize)]
pub struct ValidationReport {
    kind: &'static str,
    schema_version: u8,
    valid: bool,
    dry_run: bool,
    scope_mode: ScopeMode,
    cost_assumption: CostAssumption,
    operation_count: usize,
    operation_kinds: Vec<Grant>,
    matched_grant_labels: Vec<Grant>,
    declarative_operations: Vec<Operation>,
    execution_status: &'static str,
    provider_requests_sent: u32,
    filesystem_paths_accessed: u32,
    credentials_accessed: bool,
    cloud_mutations_performed: u32,
    authorization_verified: bool,
    provider_fees_may_apply_if_separately_executed: bool,
    notice: &'static str,
}

/// Validate only the exact closed schema. The returned report is not an
/// approval token, credential, authorization decision or executable plan.
pub fn validate_plan(input: &[u8]) -> Result<ValidationReport, PlanError> {
    if input.len() > MAX_INPUT_BYTES {
        return Err(PlanError::InputLimit);
    }
    let plan: Plan = serde_json::from_slice(input).map_err(|_| PlanError::InvalidSchema)?;
    if plan.schema_version != SCHEMA_VERSION {
        return Err(PlanError::UnsupportedVersion);
    }
    if !plan.dry_run {
        return Err(PlanError::DryRunRequired);
    }
    if plan.scope.network
        || plan.scope.cloud_mutations
        || plan.scope.credential_access
        || plan.scope.filesystem_access
    {
        return Err(PlanError::ForbiddenScope);
    }
    if plan.operations.is_empty() || plan.operations.len() > MAX_OPERATIONS {
        return Err(PlanError::OperationCount);
    }
    let expected: BTreeSet<Grant> = plan.operations.iter().map(Operation::grant).collect();
    if expected.len() != plan.operations.len() {
        return Err(PlanError::OperationCount);
    }
    let actual: BTreeSet<Grant> = plan.grants.iter().copied().collect();
    if plan.grants.len() != actual.len() || actual != expected {
        return Err(PlanError::GrantMismatch);
    }
    let hypothetical = plan.scope.mode == ScopeMode::HypotheticalAwsBillingOnly;
    if hypothetical {
        if plan.operations.len() != 1 || !expected.contains(&Grant::AwsBillingReview) {
            return Err(PlanError::ScopeMismatch);
        }
        if plan.cost_assumption != CostAssumption::ProviderFeesUnknown {
            return Err(PlanError::InvalidFeeAssumption);
        }
    } else {
        if expected.contains(&Grant::AwsBillingReview) {
            return Err(PlanError::ScopeMismatch);
        }
        if plan.cost_assumption != CostAssumption::NoProviderRequest {
            return Err(PlanError::InvalidFeeAssumption);
        }
    }
    for operation in &plan.operations {
        if let Operation::AwsBillingReview {
            max_pages,
            fee_acknowledged,
        } = operation
        {
            if !(1..=5).contains(max_pages) {
                return Err(PlanError::AwsPageLimit);
            }
            if !*fee_acknowledged {
                return Err(PlanError::AwsFeeAcknowledgment);
            }
        }
    }
    let operation_kinds = plan.operations.iter().map(Operation::grant).collect();
    Ok(ValidationReport {
        kind: "openlab_dry_run_plan_validation",
        schema_version: SCHEMA_VERSION,
        valid: true,
        dry_run: true,
        scope_mode: plan.scope.mode,
        cost_assumption: plan.cost_assumption,
        operation_count: plan.operations.len(),
        operation_kinds,
        matched_grant_labels: actual.into_iter().collect(),
        declarative_operations: plan.operations,
        execution_status: "not_executed",
        provider_requests_sent: 0,
        filesystem_paths_accessed: 0,
        credentials_accessed: false,
        cloud_mutations_performed: 0,
        authorization_verified: false,
        provider_fees_may_apply_if_separately_executed: hypothetical,
        notice: "Schema and self-declared plan scope checked only. Grant labels are not authorization, no operation was executed, and no provider cost was verified.",
    })
}

#[derive(Debug, Serialize)]
pub struct AgentStatus {
    kind: &'static str,
    version: &'static str,
    schema_version: u8,
    mode: &'static str,
    max_input_bytes: usize,
    max_operation_kinds: usize,
    supported_plan_kinds: [Grant; 5],
    provider_execution_supported: bool,
    filesystem_scan_supported: bool,
    arbitrary_commands_supported: bool,
    credential_access_supported: bool,
    credential_vault_supported: bool,
    signed_updates_supported: bool,
    authorization_verified: bool,
    notice: &'static str,
}

pub fn status() -> AgentStatus {
    AgentStatus {
        kind: "openlab_local_agent_status",
        version: env!("CARGO_PKG_VERSION"),
        schema_version: SCHEMA_VERSION,
        mode: "offline_declarative_plan_validator",
        max_input_bytes: MAX_INPUT_BYTES,
        max_operation_kinds: MAX_OPERATIONS,
        supported_plan_kinds: [
            Grant::BillingFileMapping, Grant::InventoryReview, Grant::MetricsReview,
            Grant::LocalReportExport, Grant::AwsBillingReview,
        ],
        provider_execution_supported: false,
        filesystem_scan_supported: false,
        arbitrary_commands_supported: false,
        credential_access_supported: false,
        credential_vault_supported: false,
        signed_updates_supported: false,
        authorization_verified: false,
        notice: "Local prototype for structural dry-run validation, not a production agent, connector, permission broker or execution engine.",
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{json, Value};

    fn local() -> Value {
        json!({
            "schema_version": 1, "dry_run": true,
            "scope": {"mode":"local_only","network":false,"cloud_mutations":false,
                      "credential_access":false,"filesystem_access":false},
            "cost_assumption":"no_provider_request",
            "grants":["billing_file_mapping","inventory_review","metrics_review","local_report_export"],
            "operations":[
                {"kind":"billing_file_mapping","provider":"aws_export","layout":"wide"},
                {"kind":"inventory_review","category":"compute"},
                {"kind":"metrics_review","metric_set":"cpu_ram_hours"},
                {"kind":"local_report_export","format":"json","destination":"stdout_only"}
            ]
        })
    }

    fn aws() -> Value {
        json!({
            "schema_version": 1, "dry_run": true,
            "scope":{"mode":"hypothetical_aws_billing_only","network":false,"cloud_mutations":false,
                     "credential_access":false,"filesystem_access":false},
            "cost_assumption":"provider_fees_unknown",
            "grants":["aws_billing_review"],
            "operations":[{"kind":"aws_billing_review","max_pages":3,"fee_acknowledged":true}]
        })
    }

    fn run(value: Value) -> Result<ValidationReport, PlanError> {
        validate_plan(&serde_json::to_vec(&value).expect("synthetic test fixture"))
    }

    #[test]
    fn valid_local_plan_is_only_a_declaration() {
        let result = serde_json::to_value(run(local()).expect("valid plan")).unwrap();
        assert_eq!(result["operation_count"], 4);
        assert_eq!(result["execution_status"], "not_executed");
        assert_eq!(result["authorization_verified"], false);
        assert_eq!(result["provider_requests_sent"], 0);
        assert_eq!(result["filesystem_paths_accessed"], 0);
        assert_eq!(result["credentials_accessed"], false);
        assert_eq!(result["cloud_mutations_performed"], 0);
    }

    #[test]
    fn valid_hypothetical_aws_plan_does_not_call_provider() {
        let result = serde_json::to_value(run(aws()).expect("valid hypothetical plan")).unwrap();
        assert_eq!(result["operation_count"], 1);
        assert_eq!(
            result["provider_fees_may_apply_if_separately_executed"],
            true
        );
        assert_eq!(result["provider_requests_sent"], 0);
        assert_eq!(result["authorization_verified"], false);
    }

    #[test]
    fn version_dry_run_and_explicit_scope_are_enforced() {
        let mut plan = local();
        plan["schema_version"] = json!(2);
        assert_eq!(run(plan).unwrap_err(), PlanError::UnsupportedVersion);
        let mut plan = local();
        plan["dry_run"] = json!(false);
        assert_eq!(run(plan).unwrap_err(), PlanError::DryRunRequired);
        for key in [
            "network",
            "cloud_mutations",
            "credential_access",
            "filesystem_access",
        ] {
            let mut plan = local();
            plan["scope"][key] = json!(true);
            assert_eq!(run(plan).unwrap_err(), PlanError::ForbiddenScope);
        }
        let mut plan = local();
        plan["scope"].as_object_mut().unwrap().remove("network");
        assert_eq!(run(plan).unwrap_err(), PlanError::InvalidSchema);
    }

    #[test]
    fn grant_labels_are_exact_unique_and_not_authorization() {
        for grants in [
            json!(["billing_file_mapping"]),
            json!([
                "billing_file_mapping",
                "inventory_review",
                "metrics_review",
                "local_report_export",
                "aws_billing_review"
            ]),
            json!([
                "billing_file_mapping",
                "inventory_review",
                "metrics_review",
                "local_report_export",
                "local_report_export"
            ]),
        ] {
            let mut plan = local();
            plan["grants"] = grants;
            assert_eq!(run(plan).unwrap_err(), PlanError::GrantMismatch);
        }
        let mut plan = local();
        plan["operations"] = json!([]);
        assert_eq!(run(plan).unwrap_err(), PlanError::OperationCount);
        let mut plan = local();
        let duplicate = plan["operations"][0].clone();
        plan["operations"].as_array_mut().unwrap().push(duplicate);
        assert_eq!(run(plan).unwrap_err(), PlanError::OperationCount);
    }

    #[test]
    fn aws_hypothetical_scope_is_billing_only_and_fee_ack_required() {
        let mut plan = aws();
        plan["scope"]["mode"] = json!("local_only");
        assert_eq!(run(plan).unwrap_err(), PlanError::ScopeMismatch);
        let mut plan = local();
        plan["scope"]["mode"] = json!("hypothetical_aws_billing_only");
        assert_eq!(run(plan).unwrap_err(), PlanError::ScopeMismatch);
        let mut plan = aws();
        plan["cost_assumption"] = json!("no_provider_request");
        assert_eq!(run(plan).unwrap_err(), PlanError::InvalidFeeAssumption);
        for pages in [0, 6] {
            let mut plan = aws();
            plan["operations"][0]["max_pages"] = json!(pages);
            assert_eq!(run(plan).unwrap_err(), PlanError::AwsPageLimit);
        }
        let mut plan = aws();
        plan["operations"][0]["fee_acknowledged"] = json!(false);
        assert_eq!(run(plan).unwrap_err(), PlanError::AwsFeeAcknowledgment);
    }

    #[test]
    fn unknown_fields_secrets_commands_and_cost_claims_rejected() {
        for value in [
            "write",
            "delete",
            "stop",
            "start",
            "migration",
            "shell",
            "read_file",
        ] {
            let mut plan = aws();
            plan["operations"][0]["kind"] = json!(value);
            assert_eq!(run(plan).unwrap_err(), PlanError::InvalidSchema);
        }
        for value in [
            "path",
            "command",
            "url",
            "account_id",
            "credentials",
            "token",
            "estimated_cost",
        ] {
            let mut plan = local();
            plan["operations"][0][value] = json!("private-not-reflected");
            assert_eq!(run(plan).unwrap_err(), PlanError::InvalidSchema);
        }
        let mut plan = local();
        plan["unexpected"] = json!("private-not-reflected");
        assert_eq!(run(plan).unwrap_err(), PlanError::InvalidSchema);
        let mut plan = local();
        plan["scope"]["path"] = json!("/private");
        assert_eq!(run(plan).unwrap_err(), PlanError::InvalidSchema);
        let mut plan = aws();
        plan["cost_assumption"] = json!("free");
        assert_eq!(run(plan).unwrap_err(), PlanError::InvalidSchema);
        assert!(!PlanError::InvalidSchema
            .message()
            .contains("private-not-reflected"));
    }

    #[test]
    fn input_limit_and_duplicate_or_malformed_json() {
        assert_eq!(
            validate_plan(&vec![b' '; MAX_INPUT_BYTES + 1]).unwrap_err(),
            PlanError::InputLimit
        );
        for bytes in [
            b"{}".as_slice(),
            b"{".as_slice(),
            b"[]".as_slice(),
            &[255_u8],
        ] {
            assert_eq!(validate_plan(bytes).unwrap_err(), PlanError::InvalidSchema);
        }
        let mut raw = serde_json::to_string(&local()).unwrap();
        raw.insert_str(1, "\"dry_run\":false,");
        assert_eq!(
            validate_plan(raw.as_bytes()).unwrap_err(),
            PlanError::InvalidSchema
        );
        let raw = serde_json::to_string(&aws()).unwrap().replace(
            "\"kind\":\"aws_billing_review\"",
            "\"kind\":\"aws_billing_review\",\"kind\":\"delete\"",
        );
        assert_eq!(
            validate_plan(raw.as_bytes()).unwrap_err(),
            PlanError::InvalidSchema
        );
    }
}
