# Handoffpack design

**Date:** 2026-08-13
**Status:** Approved implementation plan

## Purpose

Handoffpack creates a reproducible local ZIP delivery package from a declared
set of explicitly named source files. It makes the packager’s evidence clear:
which source files were included, their checksums and byte counts, where they
land inside the archive, and whether the newly written archive was reopened and
verified locally.

It is useful for a music handoff that may include mastered audio, stems,
artwork, metadata, notes, and source-adjacent documentation. It is generic by
design and does not parse or approve the contents of those files.

## Explicit boundaries

- No upload, email, cloud drive, browser, publishing, recipient lookup,
  transfer, notification, or confirmation workflow.
- No source file is changed, moved, deleted, renamed, or compressed in place.
- It does not prove source/session correctness, audio QC, image QC, metadata
  correctness, rights, legal clearance, transfer completion, recipient receipt,
  archive password policy, or acceptance.
- Archive re-open validation proves only that the just-created local ZIP can be
  read and that its declared contents match local source-byte checksums at that
  point in time.
- Examples use text assets with fictional data only. No user artwork, master,
  stems, client files, or release claims are embedded in the project.

## CLI

```text
handoffpack check HANDOFF_TOML [--json]
handoffpack build HANDOFF_TOML --output OUTPUT_DIR
```

`check` validates the contract and source file inventory read-only. `build`
creates a new output directory atomically and refuses to overwrite an existing
one.

## Contract model

```toml
[delivery]
title = "..."
requirements_basis = "Written recipient brief, or an explicit provisional assumption."

[archive]
filename = "project-delivery-v1.zip"

[[assets]]
id = "master-wav"
source = "assets/project-master.wav"
destination = "audio/project-master.wav"
description = "Stereo master for review"
```

`source` is relative to the contract’s directory and must resolve to a
nonempty regular file still contained beneath that directory. This rejects
absolute paths, path traversal, and symlinks that point outside the contract
tree. `destination` is a portable relative POSIX path inside the ZIP. IDs are
unique lowercase kebab-case; destinations and resolved source files may occur
only once.

## Validation rules

- Delivery title and requirement basis must be nonempty strings.
- Archive filename must be a bare non-hidden `.zip` filename.
- There must be at least one asset.
- Asset ID, source, destination, and description are required.
- IDs are unique lowercase kebab-case.
- Sources are relative, contained, regular, and nonzero; no source may appear
  twice after resolution.
- Destinations are relative POSIX paths without empty, `.`, or `..` segments,
  backslashes, control characters, or Windows-reserved separators. They are
  unique after case normalisation.

## Output

```text
OUTPUT_DIR/
├── project-delivery-v1.zip
├── HANDOFFPACK_REPORT.md
├── checksums.sha256
└── manifest.json
```

The ZIP contains declared assets plus:

```text
HANDOFF_NOTE.md
PACKAGE_MANIFEST.json
```

All human-readable outputs begin with:

```text
PACKAGED LOCALLY - SOURCE, TRANSFER, RECEIPT, AND ACCEPTANCE STATUS UNVERIFIED
```

The external manifest records the generated archive hash and whether its
contents were reopened and verified. The internal package manifest records only
portable source filenames, descriptions, destination paths, sizes, and hashes;
it never contains host absolute paths.

## Build/verification sequence

1. Validate the contract and read/checksum every declared asset.
2. Write an internal package manifest and handoff note into a temporary ZIP
   along with the declared files.
3. Reopen the ZIP, CRC-test it, require an exact file listing, and compare each
   archived asset byte/hash against its just-measured source entry.
4. Write a report, checksum list, and external manifest with the ZIP hash.
5. Atomically publish the temporary output directory only after all checks pass.

## Test plan

- TOML parse and contract validation;
- missing/empty/outside/symlink source rejection;
- unsafe and duplicate ZIP destination rejection;
- deterministic archive listing, internal/external manifests, hashes, and ZIP
  reopening verification;
- source-byte immutability after package build;
- no output on failed checks and no overwrite of existing output;
- human/JSON CLI behavior and source/wheel package smoke checks.
