"""Text and JSON renderers for Handoffpack evidence."""

from __future__ import annotations

import html
import json

from ._version import __version__
from .check import HandoffCheck, asset_to_dict
from .models import PACKAGE_STATUS, AssetMeasurement, HandoffContract


def render_handoff_note(contract: HandoffContract, assets: tuple[AssetMeasurement, ...]) -> str:
    lines = [
        f"# Local handoff package: {_markdown_text(contract.delivery.title)}",
        "",
        f"**{PACKAGE_STATUS}**",
        "",
        "This archive was built from explicitly declared local source files and verified "
        "by reopening the just-created ZIP. It does not prove source/session correctness, "
        "content approval, transfer, "
        "recipient receipt, or acceptance.",
        "",
        "## Declared delivery basis",
        "",
        f"- {_markdown_text(contract.delivery.requirements_basis)}",
        "",
        "## Included files",
        "",
        "| ID | Archive destination | Source filename | Bytes | SHA-256 | Description |",
        "| --- | --- | --- | ---: | --- | --- |",
    ]
    for asset in assets:
        lines.append(
            "| "
            f"{_markdown_cell(asset.declaration.id)} | "
            f"{_markdown_cell(asset.declaration.destination)} | "
            f"{_markdown_cell(asset.source_path.name)} | {asset.byte_size} | "
            f"`{asset.sha256}` | {_markdown_cell(asset.declaration.description)} |"
        )
    lines.extend(
        [
            "",
            "## Before any manual transfer",
            "",
            "- Recheck every source file against the current project and recipient brief.",
            "- Confirm the intended recipient, contact permissions, transfer method, "
            "and any encryption requirement.",
            "- Verify any recipient-specific technical, naming, metadata, legal, "
            "or rights requirements separately.",
            "- Record actual transfer, receipt, and acceptance outside this local "
            "package evidence.",
            "",
        ]
    )
    return "\n".join(lines)


def render_package_manifest(contract: HandoffContract, assets: tuple[AssetMeasurement, ...]) -> str:
    manifest = {
        "format": "handoffpack-package-manifest/v1",
        "status": PACKAGE_STATUS,
        "delivery": {
            "title": contract.delivery.title,
            "requirements_basis": contract.delivery.requirements_basis,
        },
        "assets": [asset_to_dict(asset) for asset in assets],
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def render_report(check: HandoffCheck, archive_sha256: str, archive_size: int) -> str:
    contract = check.contract
    assert contract is not None
    lines = [
        f"# Handoffpack report: {_markdown_text(contract.delivery.title)}",
        "",
        f"**{PACKAGE_STATUS}**",
        "",
        "## Local archive verification",
        "",
        f"- **Archive:** `{_markdown_text(contract.archive.filename)}`",
        f"- **Archive size:** {archive_size} bytes",
        f"- **Archive SHA-256:** `{archive_sha256}`",
        "- **Archive reopened and verified locally: yes**",
        "",
        "The ZIP listing was checked exactly, CRC-tested, and each archived declared "
        "asset was read "
        "and compared with its just-measured local source hash and byte count.",
        "",
        "## Declared sources included",
        "",
        "| ID | Archive destination | Source filename | Bytes | SHA-256 |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for asset in check.assets:
        lines.append(
            "| "
            f"{_markdown_cell(asset.declaration.id)} | "
            f"{_markdown_cell(asset.declaration.destination)} | "
            f"{_markdown_cell(asset.source_path.name)} | {asset.byte_size} | `{asset.sha256}` |"
        )
    lines.extend(
        [
            "",
            "## Still unverified",
            "",
            "- Correct source/session, revision, content, technical QC, metadata, rights, "
            "and recipient requirements.",
            "- Password/encryption, transfer, recipient receipt, extraction, acceptance, "
            "platform processing, publication, or public access.",
            "- This local archive check does not prove transfer, recipient receipt, or acceptance.",
            "",
        ]
    )
    return "\n".join(lines)


def render_handoff_evidence_html(
    check: HandoffCheck, archive_sha256: str, archive_size: int
) -> str:
    """Render a static browser brief from locally measured package evidence."""

    contract = check.contract
    assert contract is not None
    asset_rows = "\n".join(_html_asset_row(asset) for asset in check.assets)

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Handoffpack evidence — {_html(contract.delivery.title)}</title>
  <style>
    :root {{
      color: #171715;
      background: #ece9e1;
      font-family: ui-sans-serif, system-ui, -apple-system,
        BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: #ece9e1; }}
    main {{ max-width: 76rem; margin: 0 auto; padding: 2rem 1rem 3rem; }}
    article {{
      background: #fffefa;
      border: 1px solid #d4d0c5;
      box-shadow: 0 1rem 3rem rgba(23, 23, 21, 0.08);
    }}
    header, section, footer {{ padding: 1.5rem; }}
    header {{ background: #171715; color: #fffefa; }}
    h1, h2, p {{ margin-top: 0; }}
    h1 {{
      margin-bottom: 0.45rem;
      font-size: clamp(1.8rem, 5vw, 3rem);
      letter-spacing: -0.04em;
    }}
    h2 {{ font-size: 1rem; letter-spacing: 0.08em; text-transform: uppercase; }}
    .eyebrow {{
      color: #c7aa76;
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-transform: uppercase;
    }}
    .lede {{ max-width: 58rem; line-height: 1.55; }}
    .status {{
      display: inline-block;
      margin-bottom: 0.7rem;
      padding: 0.45rem 0.65rem;
      background: #f6dfd8;
      color: #6b1717;
      font-size: 0.76rem;
      font-weight: 800;
      letter-spacing: 0.06em;
    }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    th, td {{
      padding: 0.7rem;
      border-bottom: 1px solid #dcd8ce;
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: #f3f0e9;
      font-size: 0.75rem;
      letter-spacing: 0.07em;
      text-transform: uppercase;
    }}
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      overflow-wrap: anywhere;
    }}
    footer {{
      border-top: 1px solid #dcd8ce;
      color: #56534d;
      font-size: 0.85rem;
      line-height: 1.5;
    }}
    @media print {{
      :root, body {{ background: #ffffff; }}
      main {{ max-width: none; padding: 0; }}
      article {{ border: 0; box-shadow: none; }}
      header, section, footer {{ padding: 1rem 0; }}
    }}
  </style>
</head>
<body>
  <main>
    <article>
      <header>
        <p class="eyebrow">Offline package evidence</p>
        <h1>{_html(contract.delivery.title)}</h1>
        <p class="lede">
          Static local review brief for one newly created and read-back ZIP package.
        </p>
      </header>
      <section>
        <p class="status">{_html(check.status)}</p>
        <p class="lede">
          The ZIP listing was checked exactly, CRC-tested, and each declared archive
          member was compared with its just-measured local source byte count and
          SHA-256 hash.
        </p>
        <p class="lede">Archive reopened and verified locally: yes.</p>
      </section>
      <section>
        <h2>Declared delivery basis</h2>
        <div class="table-wrap">
          <table>
            <tbody>
              <tr>
                <th scope="row">Delivery title</th>
                <td>{_html(contract.delivery.title)}</td>
              </tr>
              <tr>
                <th scope="row">Requirements basis</th>
                <td>{_html(contract.delivery.requirements_basis)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section>
        <h2>Local archive verification</h2>
        <div class="table-wrap">
          <table>
            <tbody>
              <tr>
                <th scope="row">Archive</th>
                <td class="mono">{_html(contract.archive.filename)}</td>
              </tr>
              <tr>
                <th scope="row">Archive size</th>
                <td>{_html(_format_byte_count(archive_size))}</td>
              </tr>
              <tr>
                <th scope="row">Archive SHA-256</th>
                <td class="mono">{_html(archive_sha256)}</td>
              </tr>
              <tr>
                <th scope="row">Archive reopened and verified locally</th>
                <td>yes</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section>
        <h2>Declared files inside the package</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Archive destination</th>
                <th>Source filename</th>
                <th>Bytes</th>
                <th>SHA-256</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
{asset_rows}
            </tbody>
          </table>
        </div>
      </section>
      <footer>
        <strong>Still unverified:</strong> correct source/session, revision, content,
        technical QC, metadata, rights, recipient requirements, password or encryption,
        transfer, recipient receipt, extraction, acceptance, platform processing,
        publication, and public access.
        This local archive check does not prove transfer, recipient receipt, or acceptance.
      </footer>
    </article>
  </main>
</body>
</html>
"""


def render_external_manifest(
    check: HandoffCheck, archive_sha256: str, archive_size: int, contract_sha256: str
) -> str:
    contract = check.contract
    assert contract is not None
    manifest = {
        "format": "handoffpack-manifest/v1",
        "tool": "handoffpack",
        "tool_version": __version__,
        "status": PACKAGE_STATUS,
        "contract_source": {"filename": contract.source.name, "sha256": contract_sha256},
        "delivery": {
            "title": contract.delivery.title,
            "requirements_basis": contract.delivery.requirements_basis,
        },
        "archive": {
            "filename": contract.archive.filename,
            "byte_size": archive_size,
            "sha256": archive_sha256,
            "reopened_and_verified": True,
        },
        "assets": [asset_to_dict(asset) for asset in check.assets],
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def render_checksums(
    contract: HandoffContract, assets: tuple[AssetMeasurement, ...], archive_sha256: str
) -> str:
    lines = [
        "# Archive SHA-256, then source-byte hashes keyed to their destinations "
        "inside the archive.",
        f"{archive_sha256}  {contract.archive.filename}",
    ]
    lines.extend(f"{asset.sha256}  archive:{asset.declaration.destination}" for asset in assets)
    return "\n".join(lines) + "\n"


def _html_asset_row(asset: AssetMeasurement) -> str:
    return "\n".join(
        (
            "              <tr>",
            f"                <td>{_html(asset.declaration.id)}</td>",
            f'                <td class="mono">{_html(asset.declaration.destination)}</td>',
            f"                <td>{_html(asset.source_path.name)}</td>",
            f"                <td>{_html(_format_byte_count(asset.byte_size))}</td>",
            f'                <td class="mono">{_html(asset.sha256)}</td>',
            f"                <td>{_html(asset.declaration.description)}</td>",
            "              </tr>",
        )
    )


def _format_byte_count(value: int) -> str:
    return f"{value:,} bytes"


def _html(value: object) -> str:
    return html.escape(str(value), quote=True)


def _markdown_text(value: object) -> str:
    return str(value).replace("\r\n", " ").replace("\n", " ").replace("\r", " ")


def _markdown_cell(value: object) -> str:
    return _markdown_text(value).replace("|", "\\|")
