from __future__ import annotations

from handoffpack.check import check_handoff

from .helpers import VALID_CONTRACT, write_contract, write_valid_assets, write_valid_project


def test_check_accepts_contained_nonempty_declared_assets(tmp_path):
    contract = write_valid_project(tmp_path / "project")

    report = check_handoff(contract)

    assert report.ok
    assert report.contract is not None
    assert [item.declaration.destination for item in report.assets] == [
        "audio/example-master.txt",
        "artwork/example-artwork.txt",
    ]
    assert report.status == (
        "PACKAGED LOCALLY - SOURCE, TRANSFER, RECEIPT, AND ACCEPTANCE STATUS UNVERIFIED"
    )


def test_check_rejects_missing_empty_and_outside_sources(tmp_path):
    root = tmp_path / "project"
    write_valid_assets(root)
    (root / "assets" / "example-artwork.txt").write_bytes(b"")
    content = VALID_CONTRACT.replace("assets/example-master.txt", "assets/missing.txt")
    contract = write_contract(root, content)

    errors = "\n".join(check_handoff(contract).errors)

    assert "assets[0] (master-file).source does not exist" in errors
    assert "assets[1] (artwork-file).source is empty" in errors


def test_check_rejects_symlink_that_resolves_outside_contract_tree(tmp_path):
    root = tmp_path / "project"
    assets = write_valid_assets(root)
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    link = root / "assets" / "outside-link.txt"
    link.symlink_to(outside)
    content = VALID_CONTRACT.replace("assets/example-master.txt", "assets/outside-link.txt")
    contract = write_contract(root, content)

    errors = "\n".join(check_handoff(contract).errors)

    assert "assets[0] (master-file).source resolves outside contract directory" in errors
    assert assets["artwork"].is_file()


def test_check_rejects_duplicate_resolved_source(tmp_path):
    root = tmp_path / "project"
    write_valid_assets(root)
    content = VALID_CONTRACT.replace("assets/example-artwork.txt", "assets/example-master.txt")
    contract = write_contract(root, content)

    errors = "\n".join(check_handoff(contract).errors)

    assert "assets[1] (artwork-file).source duplicates assets[0] after resolution" in errors
