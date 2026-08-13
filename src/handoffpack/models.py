from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


PACKAGE_STATUS = "PACKAGED LOCALLY - SOURCE, TRANSFER, RECEIPT, AND ACCEPTANCE STATUS UNVERIFIED"


@dataclass(frozen=True)
class Delivery:
    title: str
    requirements_basis: str


@dataclass(frozen=True)
class ArchiveSpec:
    filename: str


@dataclass(frozen=True)
class AssetDeclaration:
    id: str
    source: str
    destination: str
    description: str


@dataclass(frozen=True)
class HandoffContract:
    source: Path
    delivery: Delivery
    archive: ArchiveSpec
    assets: tuple[AssetDeclaration, ...]


@dataclass(frozen=True)
class AssetMeasurement:
    declaration: AssetDeclaration
    source_path: Path
    byte_size: int
    sha256: str
