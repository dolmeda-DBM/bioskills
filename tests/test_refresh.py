"""Simulate updates in isolated caches without using the network."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bioskills as bs


class RefreshTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        env = patch.dict(os.environ, XDG_CACHE_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.files = {name: (bs.ROOT / name).read_text() for name in bs.FILES}
        self.cache = bs.cache_path(self.files)
        catalog = json.loads(self.files["catalog.json"])
        catalog["entries"][0]["description"] = "Example updated description."
        self.files["catalog.json"] = json.dumps(catalog)
        self.files["categories.json"] += "\n"
        terms = json.loads(self.files["search_terms.json"])
        terms["aliases"]["pride"] = ["testalias"]
        self.files["search_terms.json"] = json.dumps(terms)
        stars = json.loads(self.files["stars.json"])
        stars["stars"]["lisar"] = 987654
        self.files["stars.json"] = json.dumps(stars)
        self.requests = []

        def fake(name):
            self.requests.append(name)
            if name == "manifest.json":
                return bs.manifest_text(self.files)
            return self.files[name]

        get = patch.object(bs, "fetch", side_effect=fake)
        self.fetch = get.start()
        self.addCleanup(get.stop)

    def test_new_data_and_vocabulary_then_cache(self):
        data, state = bs.current_catalog()
        self.assertEqual(state["origin"], "download")
        self.assertEqual(state["status"], "verified")
        self.assertEqual(self.requests, ["manifest.json", *bs.FILES])
        self.requests.clear()
        data, state = bs.current_catalog()
        self.assertEqual(state["origin"], "cache")
        self.assertIn("clawbio:pride-fetch", [r["id"] for r in bs.search(data, "testalias")])
        self.assertEqual(next(bs.search(data))["source"], "lisar")
        self.assertFalse(self.requests)
        with patch.object(bs.time, "time", return_value=bs.time.time() + bs.INTERVAL):
            bs.current_catalog()
        self.assertEqual(self.requests, ["manifest.json"])

    def test_offline_never_connects(self):
        _, status = bs.current_catalog(offline=True)
        self.assertEqual(status["status"], "offline")
        self.assertFalse(self.requests)
        self.assertFalse(self.cache.exists())

    def test_unreachable_and_recovery(self):
        original = self.fetch.side_effect
        self.fetch.side_effect = TimeoutError()
        _, status = bs.current_catalog()
        self.assertEqual(status["status"], "unverified")
        self.assertIsNone(status["checked_at"])
        self.fetch.side_effect = original
        self.assertEqual(bs.current_catalog()[1]["status"], "unverified")
        self.assertFalse(self.requests)
        self.assertEqual(bs.current_catalog(refresh=True)[1]["status"], "verified")

    def test_incomplete_update_retains_previous_data(self):
        bs.current_catalog()
        previous = json.loads(self.cache.read_text())
        manifest = json.loads(bs.manifest_text(self.files))
        manifest["sha256"]["catalog.json"] = "0" * 64
        self.fetch.side_effect = [json.dumps(manifest), "{}"]
        _, state = bs.current_catalog(refresh=True)
        self.assertEqual(state["status"], "unverified")
        self.assertEqual(json.loads(self.cache.read_text())["files"], previous["files"])

    def test_malformed_data_never_replaces_cache(self):
        bs.current_catalog()
        self.files["categories.json"] = "{}"
        _, state = bs.current_catalog(refresh=True)
        self.assertEqual(state["status"], "unverified")
        self.assertNotEqual(json.loads(self.cache.read_text())["files"], self.files)

    def test_weekly_star_update_downloads_only_stars(self):
        bs.current_catalog()
        self.requests.clear()
        stars = json.loads(self.files["stars.json"])
        stars["stars"]["k-dense"] = 1
        self.files["stars.json"] = json.dumps(stars)
        data, state = bs.current_catalog(refresh=True)
        self.assertEqual(state["status"], "verified")
        self.assertEqual(self.requests, ["manifest.json", "stars.json"])
        self.assertEqual(bs.repository_stars(data, "k-dense"), 1)

    def test_manifest_accepted_by_earlier_versions(self):
        # They require exactly these three names under "sha256".
        manifest = json.loads(bs.manifest_text(self.files))
        self.assertEqual(manifest["version"], 1)
        self.assertEqual(set(manifest["sha256"]),
                         {"catalog.json", "categories.json", "search_terms.json"})
        self.assertEqual(bs.read_manifest(json.dumps(manifest)), bs.hashes(self.files))

    def test_read_only_cache_still_uses_new_data(self):
        with patch.object(bs, "save_cache", side_effect=PermissionError()):
            data, state = bs.current_catalog()
        self.assertIs(state["cache_written"], False)
        self.assertEqual(state["origin"], "download")
        self.assertTrue(list(bs.search(data, "testalias")))

    def test_invalid_cache_falls_back_to_bundle(self):
        self.cache.parent.mkdir()
        self.cache.write_text("{")
        self.assertEqual(bs.current_catalog(offline=True)[1]["origin"], "bundled")
