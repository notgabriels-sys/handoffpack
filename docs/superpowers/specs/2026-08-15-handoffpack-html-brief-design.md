# Handoffpack HTML Evidence Brief design

**Date:** 2026-08-15  
**Status:** Approved for autonomous implementation

## Decision

Add exactly one new file, `HANDOFF_EVIDENCE.html`, to every successful
Handoffpack build. It is a self-contained, browser-readable rendering of the
same local measurements already used to construct and re-open verify the ZIP.

The brief is deliberately an external output artifact, not an additional ZIP
member. Keeping it outside the archive preserves the existing exact archive
listing, CRC/readback checks, and archive checksum meaning.

## Why this is the next useful surface

Handoffpack already creates the strongest local proof in the release-tool
chain: an explicit inventory, source-byte hashes, exact ZIP content, and a
readback check. Markdown and JSON are useful for records, but a collaborator
or client needs a one-page, readable view before any manual transfer. The HTML
brief makes that evidence legible without creating an account, dashboard,
network service, or recipient-status fiction.

## Content

The HTML file will display only portable, locally measured facts:

- the existing `PACKAGED LOCALLY` status;
- delivery title and declared requirements basis;
- archive filename, byte size, SHA-256, and a narrow statement that the
  just-created ZIP was reopened and verified locally;
- each asset ID, archive destination, source basename, byte size, SHA-256, and
  declared description;
- an explicit still-unverified boundary covering source/session correctness,
  content and technical QC, rights, transfer, recipient receipt, acceptance,
  platform processing, publication, and public access.

It will not show an absolute source path, an output path, transfer recipient,
or claim that a file was sent, received, or accepted.

## Safety and portability rules

- Escape every dynamic string with `html.escape(value, quote=True)`, including
  document-title content and all table cells.
- Use only inline CSS and system fonts. The document contains no JavaScript,
  form, external link, image, iframe, object, embed, URL, analytics, storage,
  browser API, or network behavior.
- Render from `HandoffCheck`, `archive_sha256`, and `archive_size` only after
  the existing `_verify_archive` call succeeds.
- Preserve validation-first construction, existing-output refusal, sibling
  temporary-directory cleanup, and the final atomic directory replacement.
- Add no runtime dependencies and no cross-repository import.

## Implementation shape

`render.py` gains `render_handoff_evidence_html(check, archive_sha256,
archive_size) -> str` and private HTML row/escape helpers. `build.py` writes
the resulting file into the temporary output directory, then includes it in
the returned `BuildResult.files` tuple. The external archive manifest format
and ZIP contents remain unchanged because the brief is an output-side review
artifact, not a package member.

`tests/test_render.py` will cover normal measured evidence plus strings that
look like active markup. Existing build and CLI tests will assert the output
file exists and does not affect archive contents. The README will list the new
artifact and its strict evidence boundary.

