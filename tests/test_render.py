from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

from handoffpack.check import HandoffCheck, check_handoff
from handoffpack.models import (
    ArchiveSpec,
    AssetDeclaration,
    AssetMeasurement,
    Delivery,
    HandoffContract,
    PACKAGE_STATUS,
)
from handoffpack.render import render_handoff_evidence_html

from .helpers import write_valid_project


class _HTMLAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.attributes: list[tuple[str, str | None]] = []
        self.tags: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append(tag)
        self.attributes.extend(attrs)


def test_render_handoff_evidence_html_shows_measured_local_archive_facts(tmp_path) -> None:
    root = tmp_path / "project"
    check = check_handoff(write_valid_project(root))
    archive_sha256 = "a" * 64

    evidence = render_handoff_evidence_html(check, archive_sha256, 1234)

    assert check.ok
    assert evidence.startswith("<!doctype html>")
    assert PACKAGE_STATUS in evidence
    assert "Fictional audio and artwork handoff" in evidence
    assert "fictional-handoff-v1.zip" in evidence
    assert "1,234 bytes" in evidence
    assert archive_sha256 in evidence
    assert "Archive reopened and verified locally: yes" in evidence
    assert "audio/example-master.txt" in evidence
    assert "artwork/example-artwork.txt" in evidence
    assert "does not prove transfer, recipient receipt, or acceptance" in evidence
    assert str(root) not in evidence
    assert "http://" not in evidence
    assert "https://" not in evidence
    assert "<script" not in evidence


def test_render_handoff_evidence_html_escapes_dynamic_contract_and_asset_values() -> None:
    check = _hostile_check()
    parser = _HTMLAudit()

    evidence = render_handoff_evidence_html(check, "b" * 64, 5)
    parser.feed(evidence)

    assert "Title &lt;script&gt;alert(1)&lt;/script&gt;" in evidence
    assert "&lt;img src=x onerror=alert(1)&gt;" in evidence
    assert "&lt;a href=&quot;https://example.invalid&quot;&gt;unsafe&lt;/a&gt;" in evidence
    assert "<script>alert(1)</script>" not in evidence
    assert "<img src=x onerror=alert(1)>" not in evidence
    assert '<a href="https://example.invalid">unsafe</a>' not in evidence
    assert not {
        "script",
        "img",
        "iframe",
        "object",
        "embed",
        "link",
        "base",
        "form",
        "a",
    }.intersection(parser.tags)
    assert not {"src", "href", "onerror", "onclick"}.intersection(
        name for name, _ in parser.attributes
    )


def _hostile_check() -> HandoffCheck:
    asset = AssetMeasurement(
        declaration=AssetDeclaration(
            id='master-<img src=x onerror=alert(1)>',
            source="ignored-source",
            destination="audio/<iframe src=https://example.invalid></iframe>.wav",
            description='Description <a href="https://example.invalid">unsafe</a>',
        ),
        source_path=Path('/private/hostile-<img src=x onerror=alert(1)>.wav'),
        byte_size=5,
        sha256="c" * 64,
    )
    contract = HandoffContract(
        source=Path("/private/hostile-handoff.toml"),
        delivery=Delivery(
            title="Title <script>alert(1)</script>",
            requirements_basis='Basis <a href="https://example.invalid">unsafe</a>',
        ),
        archive=ArchiveSpec(filename="archive-<img src=x onerror=alert(1)>.zip"),
        assets=(asset.declaration,),
    )
    return HandoffCheck(ok=True, errors=(), contract=contract, assets=(asset,))
