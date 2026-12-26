import json
import unittest
from html.parser import HTMLParser
from pathlib import Path


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = ""
        self.blocks = []
        self.tag = None

    def handle_starttag(self, tag, attrs):
        self.tag = tag
        if tag == "script" and dict(attrs).get("type") == "application/ld+json":
            self.blocks.append("")
            self.tag = "jsonld"

    def handle_endtag(self, tag):
        self.tag = None

    def handle_data(self, data):
        if self.tag == "h1":
            self.heading += data
        elif self.tag == "jsonld":
            self.blocks[-1] += data


class IndexTest(unittest.TestCase):
    def test_structured_site_name_matches_heading(self):
        page = Page()
        page.feed(Path(__file__).with_name("index.html").read_text(encoding="utf-8"))
        page.close()
        self.assertEqual(len(page.blocks), 1)
        self.assertTrue(page.heading.strip())
        self.assertEqual(json.loads(page.blocks[0]), {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": page.heading.strip(),
        })
