# Offline signed recipe manifest v1

An opt-in local verifier checks the signature on a closed, declarative planning manifest. It is distinct from the browser Recipe Desk (which permits free-text learning steps). It does not execute those steps, verify a separate recipe file or bundle, publish a marketplace, claim authorship, validate declared license ownership, or audit software/publishers. No code, URLs, command strings, parameters, shell, private-key loading, signing, network, installation, automatic trust discovery or execution is part of this tool.

## Trust setup and invocation

Use POSIX with Python 3.11+ and the optional pinned cryptography dependency in a dedicated virtual environment:

```sh
python -m venv .venv-recipes
. .venv-recipes/bin/activate
python -m pip install --only-binary=:all: -r tools/recipe-verification-requirements.txt
python tools/recipe_signature_verify.py --manifest manifest.json --signature signature.bin --public-key publisher-public.pem --trusted-key-sha256 "$TRUSTED_PUBLIC_KEY_SHA256"
```

An external trusted publisher must supply a detached **raw 64-byte Ed25519** signature of the exact manifest bytes. Independently confirm the publisher's Ed25519 SubjectPublicKeyInfo DER SHA256 fingerprint over an authenticated separate channel. Do not trust a key or fingerprint simply because it accompanies a downloaded manifest. The verifier accepts only the canonical Ed25519 public-key SPKI PEM, not private keys or a certificate. Set TRUSTED_PUBLIC_KEY_SHA256 only to the independently verified public fingerprint (not to a supplied private credential). The expected fingerprint is exactly 64 lowercase hex characters. Public keys do not establish the publisher's identity by themselves. Key revocation, expiry, key rotation, publisher review and signed update distribution are not implemented; operators must verify their current trust policy independently.

Copy the three files into an owner-controlled local directory. No symlinks (including ancestors), hardlinks, devices, FIFOs, parent traversal, other-user-owned or group/world-writable files. Manifest up to 16 KiB, signature exactly 64 bytes, PEM bounded to 256 bytes. File sizes and identities checked before/after bounded reads. This is not a filesystem isolation boundary against privileged/same-user interference; run under an isolated trusted operator account.

## Closed schema

Manifest bytes are canonical ASCII JSON with lexically sorted property names, compact separators, and no trailing newline. This restricted profile is not a general-purpose JSON canonicalization standard. Duplicate keys and noncanonical encodings are rejected, and verification is over the original byte sequence, not a reserialized input. Example exact bytes (illustration only, unsigned):

```json
{"license":"Apache-2.0","operations":["cost-estimate"],"recipe_id":"monthly-cost","recipe_version":"1.0.0","schema_version":1}
```

Only five exact top-level fields. Schema version integer 1 (not bool). ID lowercase letters/digits/hyphens starting with a letter, at most 63 characters; recipe version three decimal components, no leading zeros, max 6 digits each. Declared license one of Apache-2.0, MIT, CC0-1.0, CC-BY-4.0. Operations list 1–12 distinct fixed planning identifiers: billing-import-review, billing-intelligence-review, cost-estimate, rate-comparison, architecture-review, resource-usage-review, schema-metadata-review, migration-readiness-review, sql-static-review, dependency-inventory-review, report-export-plan, budget-review. These are labels only, not execution instructions.

Valid output reports SHA256 of original manifest and public SPKI, schema/profile status, signature status valid for operator-selected public key, publisher security not verified, execution not performed. Invalid inputs return exit 2, sanitized error, no manifest/key/signature echo. CLI does not write files.

Official reference: [cryptography Ed25519](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/) and [RFC 8032](https://www.rfc-editor.org/rfc/rfc8032). CI generates disposable synthetic keys/signatures only to test successful verification and tamper, wrong key/fingerprint, validly signed invalid schema, duplicate/noncanonical JSON, malformed/bounded files, link/permission guards and CLI redaction. No user keys, cloud or network in verifier runtime.

## Browser-local verification

In the private workspace choose Signed manifest verification. Supply the exact public canonical JSON manifest, detached raw 64-byte signature and canonical Ed25519 SPKI PEM **public** key, plus independently confirmed expected SHA256 DER fingerprint. Secure-context WebCrypto Ed25519 required; no fallback to unverified success, use CLI if unsupported. File controls reset on submit. Exact closed schema/canonical bytes, actual cryptographic verification and sanitized verification hashes only. No private keys/signing/execution/identity/publisher/revocation/trust/security or marketplace approval. Synthetic browser/Node tests and actual Python CLI fixture parity.
