import copy
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest

import bioskills
from render_catalogue import render_pages


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if tag == "a":
            self.links.append(values["href"])


class CatalogueTest(unittest.TestCase):
    def setUp(self):
        self.data = bioskills.load_catalog(bioskills.ROOT / "catalog.json")

    def test_intersection(self):
        ids = {x["id"] for x in bioskills.search(self.data, area="proteomics", kind="database")}
        self.assertIn("clawbio:pride-fetch", ids)
        self.assertNotIn("clawbio:proteomics-de", ids)

    def test_category_filters_are_intersections(self):
        def ids(*categories):
            return {row['id'] for row in bioskills.search(self.data, categories=categories)}

        hits = ids('proteomics', 'databases')
        self.assertIn('clawbio:pride-fetch', hits)
        self.assertEqual(hits, ids('proteomics') & ids('databases'))
        self.assertTrue(ids('other'))
        self.assertFalse(ids('other', 'proteomics'))

    def test_spatial_transcriptomics_and_aliases(self):
        self.assertIn("clawbio:spatial-transcriptomics",
                      {x["id"] for x in bioskills.search(self.data, "spatial transcriptomics")})
        self.assertIn("openai-life-science:cellxgene-skill",
                      {x["id"] for x in bioskills.search(self.data, "scRNAseq")})

    def test_checks_readme(self):
        bioskills.sync_readme(self.data, bioskills.ROOT / "README.md")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "README.md"
            path.write_text("<!-- BEGIN CATALOGUE SIZE -->\nstale\n<!-- END CATALOGUE SIZE -->\n"
                            f"{bioskills.BEGIN}\nstale\n{bioskills.END}\n")
            with self.assertRaisesRegex(ValueError, "out of date"):
                bioskills.sync_readme(self.data, path)
            bioskills.sync_readme(self.data, path, write=True)
            bioskills.sync_readme(self.data, path)
            self.assertIn(f"{len(self.data['entries']):,} skills", path.read_text())
            stale = path.read_text().replace(" skills ·", "stale skill count")
            path.write_text(stale)
            with self.assertRaisesRegex(ValueError, "out of date"):
                bioskills.sync_readme(self.data, path)

    def test_description_is_searchable(self):
        hits = list(bioskills.search(self.data, "mass spectrometry datasets", kind="database"))
        self.assertIn("clawbio:pride-fetch", {row["id"] for row in hits})

    def test_markdown_views_cover_exact_catalogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bioskills.sync_markdown_views(self.data, root, write=True)
            bioskills.sync_markdown_views(self.data, root)
            source = (root / "docs" / "by-source.md").read_text()
            grouped = (root / "docs" / "by-type.md").read_text()
            for row in self.data["entries"]:
                for ref in row["references"]:
                    self.assertEqual(source.count(f"({ref})"), 1)
                    self.assertEqual(grouped.count(f"({ref})"), len(row["categories"]))
            (root / "docs" / "by-source.md").write_text("stale")
            with self.assertRaisesRegex(ValueError, "out of date"):
                bioskills.sync_markdown_views(self.data, root)

    def test_html_views_link_to_every_entry_and_have_valid_anchors(self):
        for path, html in render_pages(self.data).items():
            with self.subTest(path=path):
                page = PageLinks()
                page.feed(html)
                self.assertEqual(len(page.ids), len(set(page.ids)))
                self.assertLessEqual({link[1:] for link in page.links if link.startswith("#")},
                                     set(page.ids))
                for row in self.data["entries"]:
                    self.assertLessEqual(set(row["references"]), set(page.links))
                    self.assertIn(escape(row["description"]), html)

    def test_rejects_duplicate_and_unapproved_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            (path.parent / 'categories.json').write_text(json.dumps(self.data.category_labels))
            duplicate = copy.deepcopy(self.data)
            duplicate["entries"].append(duplicate["entries"][0])
            path.write_text(json.dumps(duplicate))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                bioskills.load_catalog(path)
            extra = copy.deepcopy(self.data)
            extra["entries"][0]["private_notes"] = "not for export"
            path.write_text(json.dumps(extra))
            with self.assertRaisesRegex(ValueError, "entry fields"):
                bioskills.load_catalog(path)

    def test_scientific_metadata(self):
        for row in self.data["entries"]:
            with self.subTest(id=row["id"]):
                self.assertTrue(row.get("keywords"))
                self.assertNotIn("See the original entry", row["description"])

    def test_rejects_malformed_skill_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "categories.json").write_text(json.dumps(self.data.category_labels))
            path = root / "catalog.json"
            for field, value in (("keywords", []), ("inputs", "FASTQ"),
                                 ("outputs", [""]), ("execution", [True]),
                                 ("software", ["Scanpy", "scanpy"]),
                                 ("requirements", ["API key\n"]), ("license", ["MIT"])):
                with self.subTest(field=field):
                    bad = copy.deepcopy(self.data)
                    bad["entries"][0][field] = value
                    path.write_text(json.dumps(bad))
                    with self.assertRaisesRegex(ValueError, "invalid " + field):
                        bioskills.load_catalog(path)

    def test_reference_is_bound_to_source_and_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            (path.parent / 'categories.json').write_text(json.dumps(self.data.category_labels))
            row = self.data["entries"][0]
            row["references"] = [row["references"][0].replace(row["revision"], "0" * 40)]
            path.write_text(json.dumps(self.data))
            with self.assertRaisesRegex(ValueError, "unbound"):
                bioskills.load_catalog(path)


if __name__ == "__main__":
    unittest.main()
