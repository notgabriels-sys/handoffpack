# Handoffpack HTML Evidence Brief Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a self-contained `HANDOFF_EVIDENCE.html` output that makes Handoffpack's measured local archive evidence readable in a browser without claiming a transfer or recipient outcome.

**Architecture:** The renderer receives the checked contract/asset measurements plus the post-verification archive hash and size. `build_package` writes the HTML only into its existing temporary sibling directory after ZIP readback succeeds, then atomically publishes it with the established output files. The file is not inserted into the ZIP, so package listing and checksum semantics stay unchanged.

**Tech Stack:** Python 3.11+, standard-library `html`, existing dataclasses, pytest, Ruff, Hatchling/uv.

## Global Constraints

- No runtime dependencies beyond Python's standard library.
- The HTML must be fully static: no scripts, external assets, forms, links, images, network, analytics, storage, or browser APIs.
- Escape every dynamic value with `html.escape(str(value), quote=True)`.
- Never serialize absolute source/output paths; only the already portable source basename and archive destination may be shown.
- Preserve Handoffpack's existing status and state boundary exactly: local packaging/readback does not prove transfer, receipt, or acceptance.
- Preserve ZIP contents, ZIP listing order, local CRC/readback behavior, existing-output refusal, temporary cleanup, and final atomic output replacement.
- Use fictional test data only.

---

### Task 1: Specify static browser evidence rendering

**Files:**
- Create: `tests/test_render.py`
- Modify: `tests/test_build.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Consumes: `HandoffCheck`, `AssetMeasurement`, `PACKAGE_STATUS`, and the existing test project helpers.
- Produces: regression expectations for `render_handoff_evidence_html(check, archive_sha256, archive_size)` and the new build artifact.

- [ ] **Step 1: Write the failing direct renderer tests**

```python
def test_render_handoff_evidence_html_shows_measured_local_archive_facts() -> None:
    evidence = render_handoff_evidence_html(check, "a" * 64, 1234)

    assert evidence.startswith("<!doctype html>")
    assert PACKAGE_STATUS in evidence
    assert "Archive reopened and verified locally" in evidence
    assert "audio/example-master.txt" in evidence
    assert evidence.count("a" * 64) >= 2
    assert "does not prove transfer, recipient receipt, or acceptance" in evidence


def test_render_handoff_evidence_html_escapes_all_dynamic_contract_and_asset_values() -> None:
    evidence = render_handoff_evidence_html(hostile_check, "b" * 64, 5)
    parser = _HTMLAudit()
    parser.feed(evidence)

    assert "&lt;script&gt;" in evidence
    assert not {
        "script",
        "img",
        "iframe",
        "object",
        "embed",
        "link",
        "base",
        "form",
        "a",
    }.intersection(parser.tags)
    assert not {"src", "href", "onerror", "onclick"}.intersection(
        name for name, _ in parser.attributes
    )
```

- [ ] **Step 2: Update build/CLI output expectations before implementation**

```python
assert (output / "HANDOFF_EVIDENCE.html").is_file()
assert [path.name for path in result.files] == [
    "fictional-handoff-v1.zip",
    "HANDOFFPACK_REPORT.md",
    "HANDOFF_EVIDENCE.html",
    "checksums.sha256",
    "manifest.json",
]
assert (output / "HANDOFF_EVIDENCE.html").read_text(encoding="utf-8").count("UNVERIFIED") >= 1
```

- [ ] **Step 3: Run the new focused tests and verify the expected red failure**

Run: `uv run pytest tests/test_render.py tests/test_build.py tests/test_cli.py`

Expected: FAIL during test collection because `render_handoff_evidence_html` is not yet importable, while the existing tests remain otherwise healthy.

- [ ] **Step 4: Commit the regression specification**

```bash
git add tests/test_render.py tests/test_build.py tests/test_cli.py
git commit -m "test: specify Handoffpack HTML evidence brief"
```

### Task 2: Render a safe, self-contained Handoffpack evidence brief

**Files:**
- Modify: `src/handoffpack/render.py`
- Test: `tests/test_render.py`

**Interfaces:**
- Consumes: `render_handoff_evidence_html(check: HandoffCheck, archive_sha256: str, archive_size: int) -> str`.
- Produces: a complete UTF-8 HTML document using only portable values from the supplied check and archive measurement.

- [ ] **Step 1: Add the renderer and minimal private helpers**

```python
def render_handoff_evidence_html(
    check: HandoffCheck, archive_sha256: str, archive_size: int
) -> str:
    contract = check.contract
    assert contract is not None
    asset_rows = "\n".join(_html_asset_row(asset) for asset in check.assets)
    return "\n".join(
        (
            "<!doctype html>",
            '<html lang="en"><head><meta charset="utf-8">',
            "<style>body{font-family:system-ui,sans-serif}</style></head><body>",
            f'<p class="status">{_html(check.status)}</p>',
            f"<h1>{_html(contract.delivery.title)}</h1>",
            f"<p>{_html(contract.archive.filename)} · {_html(archive_size)} bytes</p>",
            f'<p class="mono">{_html(archive_sha256)}</p>',
            "<table><tbody>",
            asset_rows,
            "</tbody></table>",
            "<footer>This local archive check does not prove transfer, recipient receipt, or acceptance.</footer>",
            "</body></html>",
        )
    )


def _html(value: object) -> str:
    return html.escape(str(value), quote=True)
```

The document must include its status, archive measurement, exact local
readback statement, delivery values, portable asset table, and still-unverified
boundary. Use only semantic structural elements and table headers; do not add
any external or active element.

- [ ] **Step 2: Run the direct renderer tests and verify green**

Run: `uv run pytest tests/test_render.py`

Expected: PASS. The hostile metadata remains visible only as escaped text and
the parser sees no active tags or resource/event attributes.

- [ ] **Step 3: Run Ruff on the renderer**

Run: `uv run ruff check src/handoffpack/render.py && uv run ruff format --check src/handoffpack/render.py`

Expected: PASS with no formatting changes required.

- [ ] **Step 4: Commit the renderer**

```bash
git add src/handoffpack/render.py
git commit -m "feat: render Handoffpack HTML evidence"
```

### Task 3: Publish the brief atomically and document it

**Files:**
- Modify: `src/handoffpack/build.py`
- Modify: `README.md`
- Test: `tests/test_build.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `render_handoff_evidence_html(check, archive_sha256, archive_size)` from `render.py`.
- Produces: a new `HANDOFF_EVIDENCE.html` in `BuildResult.files` after local archive verification.

- [ ] **Step 1: Import and write the HTML only after archive readback succeeds**

```python
_verify_archive(archive_path, check.contract, check.assets)
archive_sha256 = _sha256(archive_path)
archive_size = archive_path.stat().st_size
_write_text(
    temporary / "HANDOFF_EVIDENCE.html",
    render_handoff_evidence_html(check, archive_sha256, archive_size),
)
```

Keep this operation inside the existing `try` block and temporary directory.
Add the same filename to the `files` tuple after the archive and report.

- [ ] **Step 2: Describe the output in README**

Add `HANDOFF_EVIDENCE.html` to the output tree and explain that it is a static
review aid based on local archive evidence only, not proof of transfer,
recipient receipt, or acceptance.

- [ ] **Step 3: Run focused build and CLI tests**

Run: `uv run pytest tests/test_build.py tests/test_cli.py`

Expected: PASS. Existing ZIP members stay exactly
`HANDOFF_NOTE.md`, `PACKAGE_MANIFEST.json`, and the declared asset
destinations; the new HTML is external to the ZIP.

- [ ] **Step 4: Commit build and documentation wiring**

```bash
git add src/handoffpack/build.py README.md tests/test_build.py tests/test_cli.py
git commit -m "feat: publish Handoffpack HTML evidence"
```

### Task 4: Verify packaged behavior and publish a draft PR

**Files:**
- Verify: `src/handoffpack/build.py`, `src/handoffpack/render.py`, tests, README, built wheel.

**Interfaces:**
- Consumes: committed branch diff from `main`.
- Produces: an installed-wheel smoke result, a completed security diff review, and a draft GitHub PR.

- [ ] **Step 1: Run full local verification**

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv build
git diff --check main..HEAD
```

Expected: all commands pass.

- [ ] **Step 2: Smoke-test the built wheel in a fresh virtual environment**

Create a temporary fictional project containing two text assets and a contract;
install the newly built wheel into a fresh venv; run `handoffpack build`; assert
the output has exactly the archive, report, HTML brief, checksums, and manifest;
assert the ZIP does not contain the HTML brief; parse the HTML and reject
active/resource elements and host paths.

- [ ] **Step 3: Perform a security diff scan**

Review every changed runtime source file plus direct build/render helpers. Focus
on hostile metadata HTML injection, accidental external behavior, host-path
leakage, false delivery claims, and atomic output regressions. Record complete
coverage before finalizing the sealed report.

- [ ] **Step 4: Push and create a draft PR**

```bash
git push -u origin codex/handoffpack-html-brief
```

Open a draft PR from `codex/handoffpack-html-brief` to `main`. Its description
must state the new offline review artifact, the strict evidence boundary, test
results, security review result, and that no transfer or recipient action was
performed.
