"""The home page's one JSON-LD block repeats only the name the page already shows."""

from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
HEADING = "Agent Ready Canary"
# Split so this file does not store the platform name as one string.
FORBIDDEN = "Syn" + "dai"


class _Facts(HTMLParser):
    """Non-throwing lookup of the heading and application/ld+json blocks."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.h1 = ""
        self.h1_in_body = False
        self.jsonld: list[str] = []
        self._in_body = False
        self._in_h1 = False
        self._in_ld = False
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): (value or "") for key, value in attrs}
        if tag == "body":
            self._in_body = True
        if tag == "script" and attributes.get("type", "").lower() == "application/ld+json":
            self._in_ld = True
            self._buf = []
            return
        if tag == "h1":
            self._in_h1 = True
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_ld:
            self.jsonld.append("".join(self._buf).strip())
            self._in_ld = False
            self._buf = []
            return
        if tag == "h1" and self._in_h1:
            self.h1 = "".join(self._buf).strip()
            self.h1_in_body = self._in_body
            self._in_h1 = False
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_ld or self._in_h1:
            self._buf.append(data)


def _read_facts(html: str) -> _Facts:
    page = _Facts()
    page.feed(html)
    page.close()
    return page


def test_home_jsonld_matches_visible_name() -> None:
    page = _read_facts(INDEX.read_text(encoding="utf-8"))
    blocks = page.jsonld
    assert len(blocks) == 1
    data = json.loads(blocks[0])
    assert isinstance(data, dict)
    assert page.h1_in_body
    assert page.h1 == HEADING
    assert data.get("@context") == "https://schema.org"
    assert data.get("@type") == "Organization"
    assert data.get("name") == page.h1
    for key in ("telephone", "address", "openingHours", "price"):
        assert key not in data
    assert "Offer" not in blocks[0]
    assert FORBIDDEN not in blocks[0]
    assert FORBIDDEN.lower() not in blocks[0].lower()
    published = INDEX.read_text(encoding="utf-8")
    assert FORBIDDEN not in published
    assert FORBIDDEN.lower() not in published.lower()
