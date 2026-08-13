from __future__ import annotations

from pathlib import Path


VALID_CONTRACT = '''
[delivery]
title = "Fictional audio and artwork handoff"
requirements_basis = "Provisional local package plan - confirm with recipient."

[archive]
filename = "fictional-handoff-v1.zip"

[[assets]]
id = "master-file"
source = "assets/example-master.txt"
destination = "audio/example-master.txt"
description = "Fictional master placeholder for package verification."

[[assets]]
id = "artwork-file"
source = "assets/example-artwork.txt"
destination = "artwork/example-artwork.txt"
description = "Fictional artwork placeholder for package verification."
'''.lstrip()


def write_contract(root: Path, content: str = VALID_CONTRACT) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    source = root / "handoff.toml"
    source.write_text(content, encoding="utf-8")
    return source


def write_valid_assets(root: Path) -> dict[str, Path]:
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    master = assets / "example-master.txt"
    artwork = assets / "example-artwork.txt"
    master.write_text("fictional master bytes\n", encoding="utf-8")
    artwork.write_text("fictional artwork bytes\n", encoding="utf-8")
    return {"master": master, "artwork": artwork}


def write_valid_project(root: Path) -> Path:
    write_valid_assets(root)
    return write_contract(root)
