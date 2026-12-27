"""Smoke tests for the downloadable skill and the static catalogue."""

from base64 import b64encode
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit

import bioskills
from render_catalogue import DISCLAIMER


ROOT = bioskills.ROOT


class SiteFiles(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("src", "href") and value and not urlsplit(value).scheme:
                self.files.append(value)


class DistributionTests(unittest.TestCase):
    def test_public_counts_track_catalogue_changes(self):
        from package_skill import sync_counts
        data = {"entries": [{"kinds": []}, {"kinds": ["mcp-server"]}],
                "sources": {"example": {}}}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sync_counts(root, data, write=True)
            self.assertEqual(json.loads((root / "counts.json").read_text()),
                             {"skills": 1, "mcp_servers": 1, "sources": 1})
            data["entries"].append({"kinds": ["database"]})
            with self.assertRaisesRegex(ValueError, "outdated counts"):
                sync_counts(root, data)
            sync_counts(root, data, write=True)
            sync_counts(root, data)
            self.assertEqual(json.loads((root / "counts.json").read_text())["skills"], 2)

    def test_disclaimer_on_catalogue_surfaces(self):
        for phrase in ("only collects references", "not evaluated or validated",
                       "does not imply endorsement", "at your own risk"):
            self.assertIn(phrase, DISCLAIMER)
        for file in ("README.md", "SKILL.md", "index.html",
                     "docs/by-source.md", "docs/by-type.md",
                     "docs/by-source.html", "docs/by-type.html"):
            with self.subTest(file=file):
                text = " ".join((ROOT / file).read_text(encoding="utf-8").split())
                self.assertEqual(text.count(DISCLAIMER), 1)

    def test_catalogue_branding(self):
        site = (ROOT / "index.html").read_text(encoding="utf-8")
        logo = (ROOT / "assets/bioskills.svg").read_text(encoding="utf-8")
        self.assertIn('fill="#17212a"', logo)
        self.assertIn('Bio<tspan fill="#922f35">Skills</tspan>', logo)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("assets/bioskills-microscopy-banner.webp", readme.splitlines()[0])
        self.assertNotIn("assets/bioskills.svg", readme)
        for file in ("docs/by-source.md", "docs/by-type.md"):
            self.assertIn('assets/bioskills.svg"', (ROOT / file).read_text(encoding="utf-8"))
        for filename in ("bioskills.svg", "favicon.svg"):
            self.assertIn(f'"assets/{filename}"', site)
            svg = (ROOT / "assets" / filename).read_bytes()
            embedded = "data:image/svg+xml;base64," + b64encode(svg).decode("ascii")
            for view in ("by-source.html", "by-type.html"):
                self.assertIn(embedded, (ROOT / "docs" / view).read_text(encoding="utf-8"))

    def test_minimal_installation(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / "bioskills"
            folder.mkdir()
            for filename in ("SKILL.md", "bioskills.py", "catalog.json",
                             "categories.json", "search_terms.json"):
                shutil.copyfile(ROOT / filename, folder / filename)
            output = subprocess.check_output(
                [sys.executable, "-I", str(folder / "bioskills.py"),
                 "--offline", "search", "proteomics databases", "--limit", "5"],
                cwd=work, timeout=30,
            )
            self.assertIn("clawbio:pride-fetch", [row["id"] for row in json.loads(output)])

    def test_star_updates(self):
        import update_stars
        data = bioskills.load_catalog(ROOT / "catalog.json")
        self.assertEqual(set(data.stars["stars"]), set(data["sources"]))
        repos = update_stars.repositories(data["sources"])
        self.assertEqual(repos["clawbio"], "ClawBio/ClawBio")
        self.assertEqual(repos["k-dense"], "K-Dense-AI/scientific-agent-skills")
        before = data.stars["stars"]
        counts = {repo: 5 for repo in repos.values()}
        counts[repos["lisar"]] = None
        value, changed, failed = update_stars.update(data, counts.get)
        self.assertEqual(failed, ["lisar"])
        self.assertEqual(value["stars"]["lisar"], before["lisar"])
        self.assertEqual(value["stars"]["k-dense"], 5)
        self.assertNotIn("lisar", changed)
        bioskills.validate_stars(value, data["sources"])
        with self.assertRaisesRegex(ValueError, "too many"):
            update_stars.update(data, lambda repo: None)

    def test_static_site_files(self):
        page = SiteFiles()
        page.feed((ROOT / "index.html").read_text(encoding="utf-8"))
        self.assertIn("site.js", page.files)
        self.assertIn("search.js", page.files)
        for link in page.files:
            self.assertFalse(link.startswith("/"), link)
            self.assertTrue((ROOT / urlsplit(link).path).exists(), link)
        for filename in ("catalog.json", "categories.json", "search_terms.json", "stars.json"):
            self.assertTrue((ROOT / filename).is_file())

    def test_readme_search_links(self):
        data = bioskills.load_catalog(ROOT / "catalog.json")
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        links = re.findall(r"\(https://dolmeda-dbm\.github\.io/bioskills/#([^)]+)\)", text)
        self.assertTrue(links)
        for fragment in links:
            with self.subTest(fragment=fragment):
                args = parse_qs(fragment)
                hits = list(bioskills.search(data, args.get("q", [""])[0],
                                             categories=args.get("category"),
                                             source=args.get("source", [None])[0], limit=1))
                self.assertTrue(hits)
