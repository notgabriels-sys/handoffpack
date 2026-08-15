from __future__ import annotations

import hashlib
import json
import zipfile

import pytest

from handoffpack import __version__
from handoffpack.build import BuildError, build_package

from .helpers import VALID_CONTRACT, write_contract, write_valid_assets, write_valid_project


def test_build_creates_reopened_verified_archive_without_mutating_sources(tmp_path):
    root = tmp_path / "project"
    contract = write_valid_project(root)
    assets = write_valid_assets(root)
    before = {key: path.read_bytes() for key, path in assets.items()}
    output = tmp_path / "handoff-output"

    result = build_package(contract, output)

    assert result.output_dir == output
    assert [path.name for path in result.files] == [
        "fictional-handoff-v1.zip",
        "HANDOFFPACK_REPORT.md",
        "HANDOFF_EVIDENCE.html",
        "checksums.sha256",
        "manifest.json",
    ]
    archive = output / "fictional-handoff-v1.zip"
    assert archive.is_file()
    assert (output / "HANDOFFPACK_REPORT.md").is_file()
    assert (output / "HANDOFF_EVIDENCE.html").is_file()
    assert (output / "checksums.sha256").is_file()
    assert (output / "manifest.json").is_file()
    assert {key: path.read_bytes() for key, path in assets.items()} == before

    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        assert bundle.namelist() == [
            "HANDOFF_NOTE.md",
            "PACKAGE_MANIFEST.json",
            "audio/example-master.txt",
            "artwork/example-artwork.txt",
        ]
        assert "HANDOFF_EVIDENCE.html" not in bundle.namelist()
        internal = json.loads(bundle.read("PACKAGE_MANIFEST.json"))
        assert internal["format"] == "handoffpack-package-manifest/v1"
        assert "/" not in internal["assets"][0]["source_filename"]
        assert "source_path" not in internal["assets"][0]

    report = (output / "HANDOFFPACK_REPORT.md").read_text(encoding="utf-8")
    assert "PACKAGED LOCALLY" in report
    assert "Archive reopened and verified locally: yes" in report
    assert "does not prove transfer, recipient receipt, or acceptance" in report

    evidence = (output / "HANDOFF_EVIDENCE.html").read_text(encoding="utf-8")
    assert "PACKAGED LOCALLY" in evidence
    assert "Archive reopened and verified locally: yes" in evidence
    assert str(root) not in evidence

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["format"] == "handoffpack-manifest/v1"
    assert manifest["tool"] == "handoffpack"
    assert manifest["tool_version"] == __version__
    assert manifest["archive"]["reopened_and_verified"] is True
    assert manifest["archive"]["sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
    assert all("/private/" not in json.dumps(entry) for entry in manifest["assets"])


def test_build_does_not_write_when_checks_fail(tmp_path):
    root = tmp_path / "project"
    write_valid_assets(root)
    contract = write_contract(
        root, VALID_CONTRACT.replace("assets/example-master.txt", "assets/missing.txt")
    )
    output = tmp_path / "handoff-output"

    with pytest.raises(BuildError, match="source does not exist"):
        build_package(contract, output)

    assert not output.exists()


def test_build_refuses_to_overwrite_existing_output(tmp_path):
    contract = write_valid_project(tmp_path / "project")
    output = tmp_path / "handoff-output"
    output.mkdir()
    (output / "keep.txt").write_text("keep", encoding="utf-8")

    with pytest.raises(BuildError, match="already exists"):
        build_package(contract, output)

    assert (output / "keep.txt").read_text(encoding="utf-8") == "keep"
