from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from ._version import __version__
from .build import BuildError, build_package
from .check import check_handoff
from .models import PACKAGE_STATUS


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    arguments = parser.parse_args(argv)

    if arguments.command == "check":
        report = check_handoff(arguments.contract)
        if arguments.json:
            print(json.dumps(report.as_dict(), ensure_ascii=False, sort_keys=True))
        elif report.ok:
            contract = report.contract
            assert contract is not None
            print(
                f"OK: declared local handoff contains {len(report.assets)} checked asset(s) "
                f"for {contract.delivery.title!s}."
            )
            print(f"Status: {report.status}.")
        else:
            for error in report.errors:
                print(f"ERROR: {error}")
        return 0 if report.ok else 1

    if arguments.command == "build":
        try:
            result = build_package(arguments.contract, arguments.output)
        except BuildError as error:
            print(f"ERROR: {error}")
            return 1
        print(f"Built Handoffpack archive: {result.archive_path}")
        print(f"Status: {PACKAGE_STATUS}.")
        return 0

    parser.error(f"unsupported command: {arguments.command}")
    return 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="handoffpack",
        description="Build a locally verified ZIP from a declared contained-file inventory.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser(
        "check", help="validate a local handoff contract and sources"
    )
    check_parser.add_argument("contract", type=Path, help="path to a Handoffpack TOML file")
    check_parser.add_argument("--json", action="store_true", help="print a machine-readable report")

    build_parser = subparsers.add_parser("build", help="create a new locally verified ZIP handoff")
    build_parser.add_argument("contract", type=Path, help="path to a Handoffpack TOML file")
    build_parser.add_argument("--output", required=True, type=Path, help="new output directory")
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
