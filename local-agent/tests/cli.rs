use serde_json::{json, Value};
use std::io::Write;
use std::process::{Command, Output, Stdio};

const BINARY: &str = env!("CARGO_BIN_EXE_openlab-local-agent");

fn execute(args: &[&str], input: &[u8]) -> Output {
    // Test launches only the freshly built local-agent binary; user input
    // is provided as stdin data, never as an executable command.
    let mut child = Command::new(BINARY)
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("start local binary");
    let mut stdin = child.stdin.take().unwrap();
    // Small synthetic input. A closed stdin on error is a valid rejection.
    let _ = stdin.write_all(input);
    drop(stdin);
    child.wait_with_output().expect("wait for local binary")
}

fn plan() -> Value {
    json!({
        "schema_version":1,"dry_run":true,
        "scope":{"mode":"local_only","network":false,"cloud_mutations":false,
                 "credential_access":false,"filesystem_access":false},
        "cost_assumption":"no_provider_request",
        "grants":["billing_file_mapping","local_report_export"],
        "operations":[
            {"kind":"billing_file_mapping","provider":"manual","layout":"normalized"},
            {"kind":"local_report_export","format":"csv","destination":"stdout_only"}
        ]
    })
}

#[test]
fn status_version_and_help_are_offline() {
    let result = execute(&["status"], b"");
    assert!(result.status.success());
    let report: Value = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(report["mode"], "offline_declarative_plan_validator");
    assert_eq!(report["provider_execution_supported"], false);
    assert_eq!(report["credential_vault_supported"], false);
    assert_eq!(report["signed_updates_supported"], false);
    assert_eq!(report["authorization_verified"], false);
    let version = execute(&["--version"], b"");
    assert!(version.status.success());
    assert_eq!(
        String::from_utf8_lossy(&version.stdout).trim(),
        "openlab-local-agent 0.1.0"
    );
    let help = execute(&["--help"], b"");
    assert!(help.status.success());
    assert!(String::from_utf8_lossy(&help.stdout).contains("stdin only"));
}

#[test]
fn valid_plan_stdin_never_executes_or_exports_data() {
    let input = serde_json::to_vec(&plan()).unwrap();
    let result = execute(&["validate-plan"], &input);
    assert!(result.status.success());
    assert!(result.stderr.is_empty());
    let report: Value = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(report["valid"], true);
    assert_eq!(report["execution_status"], "not_executed");
    assert_eq!(report["provider_requests_sent"], 0);
    assert_eq!(report["cloud_mutations_performed"], 0);
    assert_eq!(report["credentials_accessed"], false);
    assert_eq!(report["filesystem_paths_accessed"], 0);
    assert_eq!(report["authorization_verified"], false);
}

#[test]
fn rejects_untrusted_fields_and_never_echoes_input_or_arguments() {
    let mut bad = plan();
    bad["operations"][0]["token"] = json!("PRIVATE_SYNTHETIC_VALUE_NO_ECHO");
    let invalid = execute(&["validate-plan"], &serde_json::to_vec(&bad).unwrap());
    assert_eq!(invalid.status.code(), Some(2));
    assert!(invalid.stdout.is_empty());
    let error: Value = serde_json::from_slice(&invalid.stderr).unwrap();
    assert_eq!(error["code"], "invalid_schema");
    assert!(!String::from_utf8_lossy(&invalid.stderr).contains("PRIVATE_SYNTHETIC_VALUE_NO_ECHO"));
    for args in [
        vec!["--execute", "PRIVATE_SYNTHETIC_VALUE_NO_ECHO"],
        vec!["validate-plan", "/PRIVATE_SYNTHETIC_VALUE_NO_ECHO"],
        vec!["PRIVATE_SYNTHETIC_VALUE_NO_ECHO"],
        vec![],
    ] {
        let result = execute(&args, b"");
        assert_eq!(result.status.code(), Some(2));
        assert!(result.stdout.is_empty());
        assert!(
            !String::from_utf8_lossy(&result.stderr).contains("PRIVATE_SYNTHETIC_VALUE_NO_ECHO")
        );
    }
}

#[test]
fn exact_stdin_bound_and_malformed_json() {
    let oversized = execute(&["validate-plan"], &vec![b' '; 64 * 1024 + 1]);
    assert_eq!(oversized.status.code(), Some(2));
    let error: Value = serde_json::from_slice(&oversized.stderr).unwrap();
    assert_eq!(error["code"], "input_limit");
    let mut exact = serde_json::to_vec(&plan()).unwrap();
    exact.resize(64 * 1024, b' ');
    let accepted = execute(&["validate-plan"], &exact);
    assert!(accepted.status.success());
    let malformed = execute(&["validate-plan"], b"{\"private\":\"synthetic");
    assert_eq!(malformed.status.code(), Some(2));
    assert!(malformed.stdout.is_empty());
    assert!(!String::from_utf8_lossy(&malformed.stderr).contains("synthetic"));
}

#[test]
fn hypothetical_aws_plan_only_reports_uncertain_fee_if_separately_executed() {
    let plan = json!({
        "schema_version":1,"dry_run":true,
        "scope":{"mode":"hypothetical_aws_billing_only","network":false,"cloud_mutations":false,
                 "credential_access":false,"filesystem_access":false},
        "cost_assumption":"provider_fees_unknown","grants":["aws_billing_review"],
        "operations":[{"kind":"aws_billing_review","max_pages":1,"fee_acknowledged":true}]
    });
    let result = execute(&["validate-plan"], &serde_json::to_vec(&plan).unwrap());
    assert!(result.status.success());
    let report: Value = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(
        report["provider_fees_may_apply_if_separately_executed"],
        true
    );
    assert_eq!(report["provider_requests_sent"], 0);
    assert_eq!(report["execution_status"], "not_executed");
}
