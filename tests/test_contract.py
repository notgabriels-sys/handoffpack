from __future__ import annotations

from handoffpack.contract import load_contract, validate_contract
from handoffpack.models import ArchiveSpec, AssetDeclaration, Delivery, HandoffContract

from .helpers import write_contract


def test_load_contract_parses_declared_contained_assets(tmp_path):
    contract = load_contract(write_contract(tmp_path / "project"))

    assert contract.delivery.title == "Fictional audio and artwork handoff"
    assert contract.archive.filename == "fictional-handoff-v1.zip"
    assert [asset.destination for asset in contract.assets] == [
        "audio/example-master.txt",
        "artwork/example-artwork.txt",
    ]


def test_validate_contract_rejects_unsafe_names_and_duplicate_destinations(tmp_path):
    contract = HandoffContract(
        source=tmp_path / "handoff.toml",
        delivery=Delivery(title="", requirements_basis=""),
        archive=ArchiveSpec(filename="../unsafe.zip"),
        assets=(
            AssetDeclaration(
                id="Bad ID",
                source="../outside.txt",
                destination="../master.txt",
                description="",
            ),
            AssetDeclaration(
                id="second-file",
                source="assets/second.txt",
                destination="Audio/master.txt",
                description="second asset",
            ),
            AssetDeclaration(
                id="third-file",
                source="assets/third.txt",
                destination="audio/master.txt",
                description="third asset",
            ),
            AssetDeclaration(
                id="internal-file",
                source="assets/internal.txt",
                destination="HANDOFF_NOTE.md",
                description="reserved-name check",
            ),
        ),
    )

    errors = validate_contract(contract).errors

    assert "delivery.title must not be blank" in errors
    assert "delivery.requirements_basis must not be blank" in errors
    assert "archive.filename must be a bare non-hidden .zip filename" in errors
    assert "assets[0].id must be lowercase kebab-case" in errors
    assert "assets[0].source must be a safe relative path" in errors
    assert "assets[0].destination must be a safe relative POSIX path" in errors
    assert "assets[0].description must not be blank" in errors
    assert "assets[2].destination duplicates assets[1] after case normalization" in errors
    assert "assets[3].destination is reserved by Handoffpack" in errors


def test_load_contract_explains_malformed_toml(tmp_path):
    source = write_contract(tmp_path / "project", "[delivery\ntitle = \"Broken\"\n")

    try:
        load_contract(source)
    except ValueError as error:
        assert "could not parse TOML" in str(error)
    else:
        raise AssertionError("malformed TOML should fail")
