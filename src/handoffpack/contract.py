from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import re
from typing import Any
import tomllib

from .models import ArchiveSpec, AssetDeclaration, Delivery, HandoffContract


class ContractFormatError(ValueError):
    """A TOML file cannot be structurally interpreted as a Handoffpack contract."""


@dataclass(frozen=True)
class ContractValidationReport:
    errors: tuple[str, ...] = ()

    @property
    def is_valid(self) -> bool:
        return not self.errors


_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_RESERVED_ARCHIVE_DESTINATIONS = frozenset(
    {"handoff_note.md", "package_manifest.json"}
)


def load_contract(source: str | Path) -> HandoffContract:
    """Load a local TOML contract without inspecting or changing its assets."""

    path = Path(source)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ContractFormatError(f"contract file does not exist: {path}") from error
    except UnicodeDecodeError as error:
        raise ContractFormatError(f"contract file is not UTF-8: {path}") from error
    except tomllib.TOMLDecodeError as error:
        raise ContractFormatError(f"could not parse TOML in {path}: {error}") from error

    delivery = _required_table(data, "delivery")
    archive = _required_table(data, "archive")
    assets = _array_of_tables(data.get("assets"), "assets")
    return HandoffContract(
        source=path,
        delivery=Delivery(
            title=_required_string(delivery, "title", "delivery"),
            requirements_basis=_required_string(
                delivery, "requirements_basis", "delivery"
            ),
        ),
        archive=ArchiveSpec(filename=_required_string(archive, "filename", "archive")),
        assets=tuple(
            AssetDeclaration(
                id=_required_string(item, "id", f"assets[{index}]"),
                source=_required_string(item, "source", f"assets[{index}]"),
                destination=_required_string(item, "destination", f"assets[{index}]"),
                description=_required_string(item, "description", f"assets[{index}]"),
            )
            for index, item in enumerate(assets)
        ),
    )


def validate_contract(contract: HandoffContract) -> ContractValidationReport:
    """Return all locally detectable structural safety errors."""

    errors: list[str] = []
    if not _is_nonblank_string(contract.delivery.title):
        errors.append("delivery.title must not be blank")
    if not _is_nonblank_string(contract.delivery.requirements_basis):
        errors.append("delivery.requirements_basis must not be blank")
    if not _is_safe_archive_filename(contract.archive.filename):
        errors.append("archive.filename must be a bare non-hidden .zip filename")
    if not contract.assets:
        errors.append("at least one assets entry is required")

    seen_ids: dict[str, int] = {}
    seen_destinations: dict[str, int] = {}
    for index, asset in enumerate(contract.assets):
        prefix = f"assets[{index}]"
        if not _is_nonblank_string(asset.id):
            errors.append(f"{prefix}.id must not be blank")
        elif not _ID_PATTERN.fullmatch(asset.id):
            errors.append(f"{prefix}.id must be lowercase kebab-case")
        else:
            existing_id = seen_ids.get(asset.id)
            if existing_id is not None:
                errors.append(f"{prefix}.id duplicates assets[{existing_id}]")
            else:
                seen_ids[asset.id] = index

        if not _is_safe_relative_source_path(asset.source):
            errors.append(f"{prefix}.source must be a safe relative path")
        if not _is_safe_archive_destination(asset.destination):
            errors.append(f"{prefix}.destination must be a safe relative POSIX path")
        elif isinstance(asset.destination, str):
            key = asset.destination.casefold()
            if key in _RESERVED_ARCHIVE_DESTINATIONS:
                errors.append(f"{prefix}.destination is reserved by Handoffpack")
            else:
                existing_destination = seen_destinations.get(key)
                if existing_destination is not None:
                    errors.append(
                        f"{prefix}.destination duplicates assets[{existing_destination}] "
                        "after case normalization"
                    )
                else:
                    prefix_conflict = _find_path_prefix_conflict(key, seen_destinations)
                    if prefix_conflict is not None:
                        errors.append(
                            f"{prefix}.destination conflicts with assets[{prefix_conflict}] "
                            "as an archive path prefix"
                        )
                    seen_destinations[key] = index
        if not _is_nonblank_string(asset.description):
            errors.append(f"{prefix}.description must not be blank")
    return ContractValidationReport(tuple(errors))


def _required_table(data: dict[str, Any], name: str) -> dict[str, Any]:
    value = data.get(name)
    if not isinstance(value, dict):
        raise ContractFormatError(f"contract must contain a [{name}] table")
    return value


def _array_of_tables(value: Any, field_name: str) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise ContractFormatError(f"{field_name} must be an array of TOML tables")
    tables: list[dict[str, Any]] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise ContractFormatError(f"{field_name}[{index}] must be a TOML table")
        tables.append(item)
    return tables


def _required_string(table: dict[str, Any], name: str, context: str) -> str:
    value = table.get(name)
    if not isinstance(value, str):
        raise ContractFormatError(f"{context}.{name} must be a string")
    return value


def _is_nonblank_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_safe_archive_filename(value: object) -> bool:
    if not isinstance(value, str) or not value or value.startswith("."):
        return False
    if (
        Path(value).name != value
        or "\\" in value
        or ":" in value
        or not value.casefold().endswith(".zip")
    ):
        return False
    return not _contains_control_character(value)


def _is_safe_relative_source_path(value: object) -> bool:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        return False
    if Path(value).is_absolute() or _contains_control_character(value):
        return False
    parts = value.split("/")
    return bool(parts) and all(part not in {"", ".", ".."} for part in parts)


def _is_safe_archive_destination(value: object) -> bool:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        return False
    if _contains_control_character(value) or value.startswith("/"):
        return False
    parts = value.split("/")
    if not parts or any(part in {"", ".", ".."} or part.startswith(".") for part in parts):
        return False
    return PurePosixPath(value).as_posix() == value


def _contains_control_character(value: str) -> bool:
    return any(ord(character) < 32 or ord(character) == 127 for character in value)


def _find_path_prefix_conflict(destination: str, seen_destinations: dict[str, int]) -> int | None:
    for existing, index in seen_destinations.items():
        if destination.startswith(existing + "/") or existing.startswith(destination + "/"):
            return index
    return None
