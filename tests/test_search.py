"""Retrieval regressions against the published catalogue, not scientific validation."""

import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import bioskills


CASES = json.loads(Path(__file__).with_name("search_cases.json").read_text(encoding="utf-8"))


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = bioskills.load_catalog(bioskills.ROOT / "catalog.json")
        cls.queries = [case["query"] for case in CASES] + [
            "", "  ", "GO", "R", "nf-core", "nfcore", "scRNAseq", "scRNA-seq",
            "cellxgene", "clawbio:geo-fetch", "Fiji/ImageJ", "image segmentation",
            "differential expression", "?", "not-a-real-assay-9037",
        ]
        # Relevance is tested on its own; stars only reorder the same matches.
        cls.results, cls.by_stars = ({
            query: [x["id"] for x in bioskills.search(cls.data, query, sort=order)]
            for query in cls.queries
        } for order in ("relevance", "stars"))

    def test_scientific_questions(self):
        self.assertGreaterEqual(len({case["query"] for case in CASES}), 50)
        for case in CASES:
            with self.subTest(query=case["query"]):
                hits = self.results[case["query"]]
                self.assertTrue(case["expect"])
                self.assertLessEqual(set(case["expect"]), set(hits[:case.get("top", 3)]))
                self.assertFalse(set(case.get("exclude", [])) & set(hits))

    def test_stars_come_first_and_relevance_breaks_ties(self):
        source = {row["id"]: row["source"] for row in self.data["entries"]}
        stars = self.data.stars["stars"]
        for query in self.queries:
            with self.subTest(query=query):
                relevant, hits = self.results[query], self.by_stars[query]
                self.assertEqual(set(hits), set(relevant))
                self.assertEqual(hits, sorted(relevant, key=lambda x: -stars.get(source[x], -1)))

    def test_unknown_stars_come_last(self):
        known = {"checked_at": None, "stars": {"lisar": 0}}
        with patch.object(self.data, "stars", known):
            hits = [x for x in bioskills.search(self.data, "gene set enrichment")]
        self.assertEqual(hits[0]["source"], "lisar")
        self.assertEqual(hits[0]["repository_stars"], 0)
        self.assertIsNone(hits[1]["repository_stars"])

    def test_sort_command_line(self):
        for extra, expected in (([], self.by_stars), (["--sort", "relevance"], self.results)):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(bioskills.main(["--offline", "search", "nf-core", *extra]), 0)
            self.assertEqual([x["id"] for x in json.loads(out.getvalue())], expected["nf-core"])

    def test_term_boundaries_and_empty_queries(self):
        self.assertEqual(self.results[" " * 2], sorted(x["id"] for x in self.data["entries"]))
        self.assertEqual(self.results["?"], [])
        self.assertEqual(self.results["not-a-real-assay-9037"], [])
        self.assertNotIn("labclaw:egohos-segmentation", self.results["GO"])
        self.assertNotIn("fiji-skill:fiji-skill", self.results["R"])
        self.assertEqual(self.results["nfcore"], self.results["nf-core"])
        self.assertEqual(self.results["scRNAseq"], self.results["scRNA-seq"])

    def test_identifiers_and_filters(self):
        self.assertEqual(self.results["clawbio:geo-fetch"][0], "clawbio:geo-fetch")
        self.assertIn("fiji-skill:fiji-skill", self.results["image segmentation"][:3])
        self.assertIn("clawbio:rnaseq-de", self.results["differential expression"][:3])
        hits = list(bioskills.search(self.data, "PRIDE", source="clawbio",
                                    categories=["proteomics", "databases"], limit=1))
        self.assertEqual([x["id"] for x in hits], ["clawbio:pride-fetch"])
        self.assertEqual(list(bioskills.search(self.data, "PRIDE",
                                              categories=["proteomics", "other"])), [])

    def test_full_results_by_default(self):
        for name in ("README.md", "SKILL.md"):
            text = (bioskills.ROOT / name).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"(?m)^python3 bioskills\.py .*search .*--limit\b")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(bioskills.main(["--offline", "search", "nf-core"]), 0)
        ids = [row["id"] for row in json.loads(out.getvalue())]
        self.assertGreater(len(ids), 5)
        self.assertEqual(ids, self.by_stars["nf-core"])

    def test_limit_command_line(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(bioskills.main(["--offline", "search", "nf-core", "--limit", "2"]), 0)
        self.assertEqual([x["id"] for x in json.loads(out.getvalue())], self.by_stars["nf-core"][:2])
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(bioskills.main(["--offline", "search", "--limit", "0"]), 1)
        self.assertIn("limit", err.getvalue())

    def test_check_rejects_ambiguous_vocabulary(self):
        for aliases in ({"one": ["RNA-seq"], "two": ["rna seq"]},
                        {"one": ["---"]}, {"one": "alias"}, {"": ["word"]}):
            terms = {"ignore": [], "optional": [], "aliases": aliases}
            with self.subTest(aliases=aliases), patch.object(bioskills, "_search_terms", return_value=terms):
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(bioskills.main(["check"]), 1)
                self.assertIn("alias", err.getvalue())

    @unittest.skipUnless(shutil.which("node"), "Node.js is needed only for browser search parity")
    def test_browser_and_command_line_agree(self):
        # Use the same files as the website, with no network or third-party modules.
        script = """
        require('./search.js');
        const {entries, sources} = require('./catalog.json');
        const categories = require('./categories.json');
        const terms = require('./search_terms.json');
        const queries = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
        const {stars} = require('./stars.json');
        const results = queries.map(q => {
            const rows = BioSkillsSearch.rank(entries, q, categories, sources, terms);
            return [rows, BioSkillsSearch.byStars(rows, stars)].map(x => x.map(row => row.id));
        });
        process.stdout.write(JSON.stringify(results));
        """
        run = subprocess.run(["node", "-e", script], cwd=bioskills.ROOT,
                             input=json.dumps(self.queries), text=True, capture_output=True,
                             timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        browser = json.loads(run.stdout)
        self.assertEqual(len(browser), len(self.queries))
        for query, (relevant, starred) in zip(self.queries, browser):
            with self.subTest(query=query):
                self.assertEqual(relevant, self.results[query])
                self.assertEqual(starred, self.by_stars[query])


if __name__ == "__main__":
    unittest.main()
