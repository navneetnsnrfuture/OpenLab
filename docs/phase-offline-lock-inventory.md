# Offline public registry lock inventory

The optional Python 3.11+ CLI parses a trusted, explicit local TOML lockfile, without installing packages or accessing the Internet. It is **not an installed software SBOM**, security scan, license audit, dependency resolution, artifact verification or signature check.

```sh
python tools/lock_inventory.py --file local-agent/Cargo.lock --format cargo-v4
python tools/lock_inventory.py --file /your/local/uv.lock --format uv-v1-r3
```

Only Cargo schema version 4 with exact default crates.io registry source and valid checksum declaration, or uv schema version 1 revision 3 with exact canonical PyPI registry source object. These formats are tool-specific, not stable exchange schemas. Rust versions must have a supported exact SemVer-like shape; Python versions must be normalized public versions from a conservative supported PEP 440 subset (local suffixes not supported). Names must match bounded registry-like forms. Unsupported source records are omitted entirely except aggregate count, including local/workspace, Git, alternate/private registries, mirrors and URL packages. No resolver configuration, checksums, raw URLs, paths, markers, dependency declarations, wheel filenames, source artifacts or private package identities exported. The parser does not consult registries to establish whether a claimed public name/version exists or whether registry replacement occurred. Even purported public names can be sensitive if the input is falsified; review before sharing.

Output: original file SHA256, source format, total package entries, sorted public name/version/ecosystem components, count of omitted source entries. Duplicate public identities rejected rather than silently deduplicated; multiple distinct versions preserved. Direct/transitive/platform/feature selection not inferred. uv locks can include packages for mutually exclusive platform/marker variants, and Cargo locks can include dependencies not used by a particular build. No installed or complete dependency claim, no advisory matching, no CycloneDX claim. No credentials or network.

POSIX file guard: explicit owned regular file, no group/world write, no parent traversal, symlinked components, hardlinks, special files, 1 MiB input/output and 2,000 package entries. File identity checked around bounded reads. This is not a hostile-file sandbox or protection against privileged/same-user interference; use only a trusted local copy. Invalid input error is fixed and does not echo original path or data. No file writes; redirect stdout only to a location you choose.

CI tests the actual checked-in Rust local-agent Cargo.lock and synthetic uv v1 revision 3 format fixtures, source filtering, malformed/duplicate/unsupported schemas, bounds, path/link guards and redaction. The uv format fixture is not a claim of running uv or testing every uv release.

References: [Cargo lockfile workflow](https://doc.rust-lang.org/cargo/guide/dependencies.html), [Cargo source replacement](https://doc.rust-lang.org/cargo/reference/source-replacement.html), [uv lockfile layout](https://docs.astral.sh/uv/concepts/projects/layout/).
