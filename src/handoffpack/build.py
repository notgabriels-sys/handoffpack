"""Atomic creation and local re-open verification of Handoffpack ZIP files."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

from .check import check_handoff
from .models import AssetMeasurement, HandoffContract
from .render import (
    render_checksums,
    render_external_manifest,
    render_handoff_evidence_html,
    render_handoff_note,
    render_package_manifest,
    render_report,
)


class BuildError(ValueError):
    """A local handoff archive cannot be safely built or verified."""


@dataclass(frozen=True)
class BuildResult:
    output_dir: Path
    archive_path: Path
    files: tuple[Path, ...]


def build_package(contract_source: str | Path, output_dir: str | Path) -> BuildResult:
    """Create a new, locally verified ZIP without changing declared sources."""

    check = check_handoff(contract_source)
    if not check.ok or check.contract is None:
        raise BuildError("cannot build invalid handoff:\n" + "\n".join(check.errors))

    output = Path(output_dir)
    if output.exists() or output.is_symlink():
        raise BuildError(f"output path already exists: {output}")

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=output.parent))
    try:
        archive_path = temporary / check.contract.archive.filename
        _write_archive(archive_path, check.contract, check.assets)
        _verify_archive(archive_path, check.contract, check.assets)
        archive_sha256 = _sha256(archive_path)
        archive_size = archive_path.stat().st_size
        contract_sha256 = _sha256(check.contract.source)
        _write_text(
            temporary / "HANDOFFPACK_REPORT.md",
            render_report(check, archive_sha256, archive_size),
        )
        _write_text(
            temporary / "HANDOFF_EVIDENCE.html",
            render_handoff_evidence_html(check, archive_sha256, archive_size),
        )
        _write_text(
            temporary / "checksums.sha256",
            render_checksums(check.contract, check.assets, archive_sha256),
        )
        _write_text(
            temporary / "manifest.json",
            render_external_manifest(check, archive_sha256, archive_size, contract_sha256),
        )
        os.replace(temporary, output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise

    files = (
        output / check.contract.archive.filename,
        output / "HANDOFFPACK_REPORT.md",
        output / "HANDOFF_EVIDENCE.html",
        output / "checksums.sha256",
        output / "manifest.json",
    )
    return BuildResult(output_dir=output, archive_path=files[0], files=files)


def _write_archive(
    archive_path: Path, contract: HandoffContract, assets: tuple[AssetMeasurement, ...]
) -> None:
    with zipfile.ZipFile(
        archive_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        _write_bytes(
            archive, "HANDOFF_NOTE.md", render_handoff_note(contract, assets).encode("utf-8")
        )
        _write_bytes(
            archive,
            "PACKAGE_MANIFEST.json",
            render_package_manifest(contract, assets).encode("utf-8"),
        )
        for asset in assets:
            _write_source(archive, asset.declaration.destination, asset.source_path)


def _verify_archive(
    archive_path: Path, contract: HandoffContract, assets: tuple[AssetMeasurement, ...]
) -> None:
    expected_names = ["HANDOFF_NOTE.md", "PACKAGE_MANIFEST.json"] + [
        asset.declaration.destination for asset in assets
    ]
    try:
        with zipfile.ZipFile(archive_path, mode="r") as archive:
            names = archive.namelist()
            if names != expected_names or len(names) != len(set(names)):
                raise BuildError(
                    "generated ZIP listing did not match the declared package inventory"
                )
            bad_member = archive.testzip()
            if bad_member is not None:
                raise BuildError(f"generated ZIP failed CRC verification at: {bad_member}")
            _verify_internal_manifest(archive, contract, assets)
            note = archive.read("HANDOFF_NOTE.md").decode("utf-8")
            if "PACKAGED LOCALLY" not in note:
                raise BuildError("generated ZIP handoff note did not contain the required status")
            for asset in assets:
                size, digest = _zip_member_measurement(archive, asset.declaration.destination)
                if size != asset.byte_size or digest != asset.sha256:
                    raise BuildError(
                        f"generated ZIP asset did not match source measurement: "
                        f"{asset.declaration.destination}"
                    )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, zipfile.BadZipFile) as error:
        raise BuildError(f"generated ZIP could not be reopened and verified: {error}") from error


def _verify_internal_manifest(
    archive: zipfile.ZipFile, contract: HandoffContract, assets: tuple[AssetMeasurement, ...]
) -> None:
    manifest = json.loads(archive.read("PACKAGE_MANIFEST.json"))
    expected_assets = [
        {
            "id": asset.declaration.id,
            "source_filename": asset.source_path.name,
            "destination": asset.declaration.destination,
            "description": asset.declaration.description,
            "byte_size": asset.byte_size,
            "sha256": asset.sha256,
        }
        for asset in assets
    ]
    if manifest != {
        "format": "handoffpack-package-manifest/v1",
        "status": "PACKAGED LOCALLY - SOURCE, TRANSFER, RECEIPT, AND ACCEPTANCE STATUS UNVERIFIED",
        "delivery": {
            "title": contract.delivery.title,
            "requirements_basis": contract.delivery.requirements_basis,
        },
        "assets": expected_assets,
    }:
        raise BuildError("generated ZIP package manifest did not match the declared inventory")


def _write_bytes(archive: zipfile.ZipFile, name: str, payload: bytes) -> None:
    info = _zip_info(name)
    archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def _write_source(archive: zipfile.ZipFile, name: str, source: Path) -> None:
    info = _zip_info(name)
    with (
        source.open("rb") as input_handle,
        archive.open(info, mode="w", force_zip64=True) as output_handle,
    ):
        shutil.copyfileobj(input_handle, output_handle, length=1024 * 1024)


def _zip_info(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(filename=name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    return info


def _zip_member_measurement(archive: zipfile.ZipFile, name: str) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with archive.open(name, mode="r") as handle:
        while chunk := handle.read(1024 * 1024):
            size += len(chunk)
            digest.update(chunk)
    return size, digest.hexdigest()


def _write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8", newline="\n")


def _sha256(source: Path) -> str:
    digest = hashlib.sha256()
    with source.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()
