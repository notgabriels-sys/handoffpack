from __future__ import annotations

import json

import pytest

from handoffpack.cli import main

from .helpers import VALID_CONTRACT, write_contract, write_valid_assets, write_valid_project


def test_check_command_prints_human_and_json_reports(tmp_path, capsys):
    contract = write_valid_project(tmp_path / "project")

    assert main(["check", str(contract)]) == 0
    human = capsys.readouterr().out
    assert "OK: declared local handoff" in human
    assert "STATUS UNVERIFIED" in human

    assert main(["check", str(contract), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["ok"] is True
    assert report["assets"][0]["destination"] == "audio/example-master.txt"


def test_check_command_returns_nonzero_for_invalid_source(tmp_path, capsys):
    root = tmp_path / "project"
    write_valid_assets(root)
    contract = write_contract(
        root, VALID_CONTRACT.replace("assets/example-master.txt", "assets/missing.txt")
    )

    assert main(["check", str(contract)]) == 1
    output = capsys.readouterr().out
    assert "ERROR:" in output
    assert "source does not exist" in output


def test_build_command_creates_local_package(tmp_path, capsys):
    contract = write_valid_project(tmp_path / "project")
    output = tmp_path / "handoff-output"

    assert main(["build", str(contract), "--output", str(output)]) == 0
    message = capsys.readouterr().out
    assert "Built Handoffpack archive" in message
    assert (output / "HANDOFF_EVIDENCE.html").is_file()
    assert (output / "manifest.json").is_file()


def test_cli_reports_the_installed_tool_version(capsys):
    """An orchestrator must be able to reject an unsupported Handoffpack executable."""
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])

    captured = capsys.readouterr()
    assert exit_info.value.code == 0
    assert captured.out == "handoffpack 0.1.0\n"
