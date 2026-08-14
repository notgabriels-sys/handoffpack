"""Text and JSON renderers for Handoffpack evidence."""

from __future__ import annotations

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


def _markdown_text(value: object) -> str:
    return str(value).replace("\r\n", " ").replace("\n", " ").replace("\r", " ")


def _markdown_cell(value: object) -> str:
    return _markdown_text(value).replace("|", "\\|")
