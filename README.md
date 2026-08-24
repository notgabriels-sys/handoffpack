# Handoffpack

Handoffpack builds and verifies a new local ZIP delivery package from an
explicit TOML inventory. It is designed for music handoffs where a package may
contain masters, stems, artwork, metadata, notes, or other project files that
must be gathered carefully before a person sends them manually.

It checks exactly which source files were included, their byte counts and
SHA-256 hashes, their paths inside the ZIP, and whether the finished archive
can be reopened and read back locally. It never uploads, sends, shares,
notifies, or claims a recipient has received anything.

Every generated human-readable document begins with:

```text
PACKAGED LOCALLY - SOURCE, TRANSFER, RECEIPT, AND ACCEPTANCE STATUS UNVERIFIED
```

## What it verifies

- Every declared asset is a nonempty regular file beneath the contract’s own
  directory tree.
- Source paths are relative and contained. Traversal, absolute paths, and
  symlinks resolving outside the contract tree are rejected.
- Every destination is a portable, safe relative path inside the ZIP.
- Asset IDs, resolved source files, and archive destinations are unique.
- The ZIP’s listing is exact, CRC-tests successfully, and every archived asset
  byte/hash matches the just-measured source file.
- The output contains a report, checksums, external manifest, and the archive.

## What it does not verify

- The right project, source session, asset revision, content, audio/image QC,
  metadata, rights, client requirements, or final creative approval.
- Password/encryption, transfer, upload, recipient address, recipient receipt,
  recipient extraction, acceptance, platform processing, or public release.
- Any source fact beyond the local bytes read at build time.

An archive re-open check proves only that this locally created ZIP can be read
back and its declared contents match those local source-byte hashes at that
moment.

## Install

Requires Python 3.11 or later.

```bash
uv tool install .
```

For local development:

```bash
uv venv
uv pip install --python .venv/bin/python -e '.[dev]'
```

## Use

Start from [examples/handoff-example.toml](examples/handoff-example.toml).
The example contains fictional text files only. Replace every placeholder with
the actual, currently reviewed project inventory before building a real
package.

```bash
cp examples/handoff-example.toml my-handoff.toml
handoffpack --version
handoffpack check my-handoff.toml
handoffpack check my-handoff.toml --json
handoffpack build my-handoff.toml --output ./delivery/handoff-v1
```

`check` is read-only. `build` creates a new output directory atomically and
refuses to overwrite an existing one. It never changes, moves, renames,
deletes, or packages files in place in the source tree.

## Contract format

The contract controls only explicitly declared files relative to its own
directory:

```toml
[delivery]
title = "Project handoff v1"
requirements_basis = "Written recipient brief dated YYYY-MM-DD."

[archive]
filename = "project-handoff-v1.zip"

[[assets]]
id = "master-wav"
source = "assets/project-master.wav"
destination = "audio/project-master.wav"
description = "Stereo master for the recipient to review."
```

`source` must be a nonempty regular file inside the contract directory after
symlink resolution. `destination` is its future portable ZIP path, not a local
output path. IDs are lowercase kebab-case. There must be at least one asset.

Record recipient-specific requirements in `delivery.requirements_basis`; if a
choice is not confirmed, call it a provisional assumption instead of treating
it as approval.

## Output

```text
handoff-v1/
├── project-handoff-v1.zip
├── HANDOFFPACK_REPORT.md
├── HANDOFF_EVIDENCE.html
├── checksums.sha256
└── manifest.json
```

The ZIP contains the declared asset destinations plus:

```text
HANDOFF_NOTE.md
PACKAGE_MANIFEST.json
```

The external manifest identifies the Handoffpack tool version. The internal
package manifest contains only portable filenames, asset descriptions, archive
destinations, byte counts, and hashes. Neither manifest records host absolute
paths. The external manifest records the newly generated archive’s SHA-256 hash
and its local re-open-verification result.

`HANDOFF_EVIDENCE.html` is a self-contained, static browser brief based on the
same local measurements. It is deliberately outside the ZIP so it does not
change the package listing or archive checksum. It helps someone review what
was packaged and what was locally verified, but it does not prove a transfer,
recipient receipt, extraction, acceptance, or any platform state.

`checksums.sha256` records the archive checksum and per-asset hashes with
`archive:` prefixes for the internal destinations. Those prefixed asset entries
are package evidence, not direct `sha256sum -c` filesystem targets.

## Development

```bash
uv sync --locked --all-extras --dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv build
```

The suite uses only fictional text assets. It neither accesses nor validates
real artwork, master, stem, project, client, recipient, or release data.

## Licence

[MIT](LICENSE)

---

---

<!-- funnel-footer -->
Part of the Gabriel Tools + Code catalog — [browse all tools, products, repositories, and services](https://gabriel-tools-and-code.notgabriels960914.chatgpt.site/).

Free and open source: [theme-contrast](https://github.com/notgabriels-sys/theme-contrast) (WCAG contrast checking for colour themes) · [htmlshot](https://github.com/notgabriels-sys/htmlshot) (HTML → exact-size PNG/PDF) · [50 dark themes for Claude Code](https://github.com/notgabriels-sys/claude-code-50-dark-themes).

Hologram People soundware and Gabriel audio/product work are linked from the master catalog above.

Mixing and mastering enquiries — [public preview](https://gabriel-mixing-and-mastering-d1dmyt.v2.appdeploy.ai/).
