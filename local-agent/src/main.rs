#![forbid(unsafe_code)]
use openlab_local_agent::{status, validate_plan, MAX_INPUT_BYTES};
use serde::Serialize;
use std::ffi::OsStr;
use std::io::{self, Read, Write};
use std::process::ExitCode;

#[derive(Serialize)]
struct ErrorReply {
    kind: &'static str,
    valid: bool,
    code: &'static str,
    message: &'static str,
}

fn error(code: &'static str, message: &'static str, exit: u8) -> ExitCode {
    let mut stream = io::stderr().lock();
    let reply = ErrorReply {
        kind: "openlab_local_agent_error",
        valid: false,
        code,
        message,
    };
    let _ = serde_json::to_writer(&mut stream, &reply);
    let _ = stream.write_all(b"\n");
    ExitCode::from(exit)
}

fn emit_json(value: &impl Serialize) -> ExitCode {
    let mut out = io::stdout().lock();
    if serde_json::to_writer(&mut out, value).is_err() || out.write_all(b"\n").is_err() {
        return error("output_failed", "Unable to write local result.", 1);
    }
    ExitCode::SUCCESS
}

fn emit_text(value: &str) -> ExitCode {
    let mut out = io::stdout().lock();
    if writeln!(out, "{value}").is_err() {
        return error("output_failed", "Unable to write local result.", 1);
    }
    ExitCode::SUCCESS
}

fn run() -> ExitCode {
    // args_os handles non-Unicode OS arguments without printing them.
    let mut args = std::env::args_os().skip(1);
    let Some(command) = args.next() else {
        return error(
            "usage",
            "Use status, validate-plan, --version or --help.",
            2,
        );
    };
    if args.next().is_some() {
        return error(
            "usage",
            "Extra arguments are unsupported. Plans are read from stdin only.",
            2,
        );
    }
    if command == OsStr::new("status") {
        return emit_json(&status());
    }
    if command == OsStr::new("--version") {
        return emit_text(concat!("openlab-local-agent ", env!("CARGO_PKG_VERSION")));
    }
    if command == OsStr::new("--help") {
        return emit_text("OpenLab local prototype\nUsage: openlab-local-agent status | validate-plan | --version | --help\nvalidate-plan accepts ≤64 KiB JSON from stdin only; it never executes operations.");
    }
    if command != OsStr::new("validate-plan") {
        return error(
            "usage",
            "Unsupported command. This prototype validates dry-run plans only.",
            2,
        );
    }
    let mut input = Vec::new();
    // Bound before parsing. No filenames, environment credentials, cloud APIs
    // or provider configuration are read.
    let mut reader = io::stdin().lock().take((MAX_INPUT_BYTES + 1) as u64);
    if reader.read_to_end(&mut input).is_err() {
        return error("input_failed", "Unable to read bounded standard input.", 1);
    }
    match validate_plan(&input) {
        Ok(report) => emit_json(&report),
        Err(failure) => error(failure.code(), failure.message(), 2),
    }
}

fn main() -> ExitCode {
    run()
}
