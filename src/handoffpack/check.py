"""Read-only contract and source-inventory checks for local handoff packages."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Any

from .contract import ContractFormatError, load_contract, validate_contract
from .models import AssetMeasurement, HandoffContract, PACKAGE_STATUS


@dataclass(frozen=True)
class HandoffCheck:
    ok: bool
    errors: tuple[str, ...]
    contract: HandoffContract | None
    assets: tuple[AssetMeasurement, ...]
    status: str = PACKAGE_STATUS

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "errors": list(self.errors),
            "status": self.status,
            "delivery": None
            if self.contract is None
            else {
                "title": self.contract.delivery.title,
                "requirements_basis": self.contract.delivery.requirements_basis,
            },
            "archive": None
            if self.contract is None
            else {"filename": self.contract.archive.filename},
            "assets": [asset_to_dict(item) for item in self.assets],
        }


def check_handoff(contract_source: str | Path) -> HandoffCheck:
    """Read and checksum declared local source files without changing them."""

    try:
        contract = load_contract(contract_source)
    except ContractFormatError as error:
        return HandoffCheck(ok=False, errors=(str(error),), contract=None, assets=())

    validation = validate_contract(contract)
    if not validation.is_valid:
        return HandoffCheck(ok=False, errors=validation.errors, contract=contract, assets=())

    root = contract.source.resolve().parent
    errors: list[str] = []
    measurements: list[AssetMeasurement] = []
    seen_sources: dict[Path, int] = {}
    for index, declaration in enumerate(contract.assets):
        prefix = f"assets[{index}] ({declaration.id})"
        candidate = root / declaration.source
        try:
            resolved = candidate.resolve(strict=True)
        except FileNotFoundError:
            errors.append(f"{prefix}.source does not exist")
            continue
        except OSError as error:
            errors.append(f"{prefix}.source could not be resolved: {error}")
            continue

        if not _is_contained(resolved, root):
            errors.append(f"{prefix}.source resolves outside contract directory")
            continue
        if not resolved.is_file():
            errors.append(f"{prefix}.source is not a regular file")
            continue
        try:
            byte_size = resolved.stat().st_size
        except OSError as error:
            errors.append(f"{prefix}.source could not be read: {error}")
            continue
        if byte_size == 0:
            errors.append(f"{prefix}.source is empty")
            continue

        existing_source = seen_sources.get(resolved)
        if existing_source is not None:
            errors.append(
                f"{prefix}.source duplicates assets[{existing_source}] after resolution"
            )
            continue
        seen_sources[resolved] = index

        try:
            digest = _sha256(resolved)
        except OSError as error:
            errors.append(f"{prefix}.source could not be checksummed: {error}")
            continue
        measurements.append(
            AssetMeasurement(
                declaration=declaration,
                source_path=resolved,
                byte_size=byte_size,
                sha256=digest,
            )
        )
    return HandoffCheck(
        ok=not errors,
        errors=tuple(errors),
        contract=contract,
        assets=tuple(measurements),
    )


def asset_to_dict(asset: AssetMeasurement) -> dict[str, object]:
    """Return portable facts without serializing a host source path."""

    return {
        "id": asset.declaration.id,
        "source_filename": asset.source_path.name,
        "destination": asset.declaration.destination,
        "description": asset.declaration.description,
        "byte_size": asset.byte_size,
        "sha256": asset.sha256,
    }


def _is_contained(candidate: Path, root: Path) -> bool:
    try:
        candidate.relative_to(root)
    except ValueError:
        return False
    return True


def _sha256(source: Path) -> str:
    digest = hashlib.sha256()
    with source.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()
