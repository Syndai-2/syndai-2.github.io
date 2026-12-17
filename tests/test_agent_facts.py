"""The home page's one JSON-LD object matches the facts the page already shows."""

from __future__ import annotations

import hashlib
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"

# Published copy, hashed so this file does not repeat a name the page must not gain.
TITLE_SHA256 = "2237e7a66df7cd75cb2930329833e0eec24f0f6c26d5dcc3264ceee60e27e72b"
DESCRIPTION_SHA256 = "fa23948b82402114fe106bc512415e8731e6938900b022148eda1520ffcdf0f6"
PARAGRAPH_SHA256 = "6ad4f62bff6177ab1d76a916bf60468add697512edde44fe32eacae13956acc1"
HEADING = "Agent Ready Canary"
# Split so this source does not contain the forbidden name.
FORBIDDEN = "Syn" + "dai"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class _Page(HTMLParser):
    """Visible facts and JSON-LD blocks from the static home page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.description = ""
        self.h1 = ""
        self.paragraph = ""
        self.jsonld: list[str] = []
        self._tag = ""
        self._buf: list[str] = []
        self._in_ld = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): (value or "") for key, value in attrs}
        if tag == "script" and attributes.get("type", "").lower() == "application/ld+json":
            self._in_ld = True
            self._buf = []
            return
        if tag == "meta" and attributes.get("name", "").lower() == "description":
            self.description = attributes.get("content", "")
            return
        if tag in {"title", "h1", "p"}:
            self._tag = tag
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_ld:
            self.jsonld.append("".join(self._buf).strip())
            self._in_ld = False
            self._buf = []
            return
        if tag == self._tag and tag in {"title", "h1", "p"}:
            text = "".join(self._buf).strip()
            if tag == "title":
                self.title = text
            elif tag == "h1":
                self.h1 = text
            else:
                self.paragraph = text
            self._tag = ""
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_ld or self._tag:
            self._buf.append(data)


def load_page() -> _Page:
    page = _Page()
    page.feed(INDEX.read_text(encoding="utf-8"))
    page.close()
    return page


class AgentFactsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.page = load_page()
        self.assertEqual(len(self.page.jsonld), 1, "expected one JSON-LD script")
        self.data = json.loads(self.page.jsonld[0])

    def test_jsonld_name_matches_heading(self) -> None:
        self.assertIsInstance(self.data, dict)
        self.assertEqual(self.data.get("@context"), "https://schema.org")
        # The page calls itself a test site and names no organization.
        self.assertEqual(self.data.get("@type"), "WebSite")
        self.assertIn("test site", self.page.paragraph)
        self.assertEqual(self.data.get("name"), self.page.h1)
        self.assertEqual(self.page.h1, HEADING)

    def test_only_stated_facts(self) -> None:
        self.assertEqual(set(self.data), {"@context", "@type", "name"})
        self.assertEqual(_sha(self.page.title), TITLE_SHA256)
        self.assertEqual(_sha(self.page.description), DESCRIPTION_SHA256)
        self.assertEqual(_sha(self.page.paragraph), PARAGRAPH_SHA256)
        self.assertEqual(self.page.title, HEADING)
        self.assertIn("sells nothing", self.page.paragraph)
        self.assertFalse((ROOT / "llms.txt").exists())
        for key in ("telephone", "address", "openingHours", "price", "offers"):
            self.assertNotIn(key, self.data)

    def test_new_structured_data_omits_platform_name(self) -> None:
        self.assertNotIn(FORBIDDEN, self.page.jsonld[0])
        self.assertNotIn(FORBIDDEN.lower(), self.page.jsonld[0].lower())


if __name__ == "__main__":
    unittest.main()
