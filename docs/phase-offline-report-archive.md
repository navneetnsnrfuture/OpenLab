# Offline encrypted sanitized report archive v1

Optional local report privacy tool, **not a credentials vault**, hosted service, secure sharing channel, backup system, key management system, or audited security product. Only explicitly operator-reviewed sanitized JSON object reports up to 1 MiB. Do not use for cloud credentials, API keys, passwords, private keys, identity/medical/payment records, or unreviewed exports. It does not detect all sensitive values.

Install optional pinned dependency in a dedicated Python 3.11+ POSIX local venv with `python -m pip install --only-binary=:all: -r tools/report-archive-requirements.txt`. Prepare a separate private directory (0700) and owner-only (0600) reviewed report. Enter a strong independently generated unique archive passphrase in a real trusted interactive terminal, at least 16 and no more than 256 characters (maximum 1024 UTF8 bytes); never provide a cloud/system account password. No input through environment, CLI arguments or pipe; encrypt prompts twice.

```sh
mkdir -m 700 private-reports
chmod 600 private-reports/report.json
python tools/report_archive.py encrypt --input private-reports/report.json --output private-reports/report.ola --confirm-sanitized-report-only
python tools/report_archive.py decrypt --input private-reports/report.ola --output private-reports/recovered.json --confirm-sanitized-report-only
```

Prepare/copy the sanitized JSON report into that directory manually first. No input file removed or modified by tool. Output destination must not exist, even if it's a symlink. Decryption publishes the **original exact JSON bytes** as a new plaintext owner-only file; keep it private. Output directory must be operator-owned and owner-only, files must be operator-owned regular nonlinked owner-only. Symlink ancestors, hardlinks, devices, traversal, and malformed input refused. Temporary same-directory owner-only file is fully written/fsynced before no-replace atomic link publication; temporary link removed and directory fsynced. A process crash or filesystem fault may leave a protected temporary file (possibly plaintext on decryption) or a completed output despite error. Operator must check private directory after interruption. No secure erase, swap/core-dump protection, filesystem encryption, or secure-memory guarantee; Python cannot guarantee memory zeroing. Not a sandbox against same-user/privileged attacks; only trusted local files and trusted machine.

## Format

Fixed binary header `>8s7BI16s12s`: 8-byte magic OPLBRPT!, version 1, KDF ID 1, AES mode ID 1, reserved byte 0, Scrypt log2N 17, r 8, p 1, big-endian plaintext length, 16-byte fresh random salt, 12-byte fresh random nonce. Derived key 32 bytes using Scrypt N=2^17,r=8,p=1; approximately 128 MiB managed working memory plus overhead; AES-256-GCM authenticates exact header as associated data and encrypts original bytes with full 16-byte tag. Each archive uses fresh cryptographic random salt and nonce. Header parameters fixed; malformed/version/size/length/unsupported parameters rejected before KDF; untrusted input cannot select CPU/memory. No compression. Wrong passphrase or changed ciphertext/header fails authentication and produces no output. Format is OpenLab-specific, not a standard container. File length remains visible. Offline guessing is possible with weak passphrases; lost passphrase is unrecoverable via this tool. No identity/signature claims.

References: [cryptography authenticated encryption](https://cryptography.io/en/latest/hazmat/primitives/aead/), [Scrypt KDF](https://cryptography.io/en/latest/hazmat/primitives/key-derivation-functions/), [RFC 7914](https://www.rfc-editor.org/rfc/rfc7914). CI uses disposable synthetic reports/passphrases only.
