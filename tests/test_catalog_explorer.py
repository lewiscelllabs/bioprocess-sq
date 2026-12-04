import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from catalog_semantic_index import build_semantic_index
from generate_catalog_explorer import build_index, render


class CatalogExplorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = build_index()

    def test_complete_index(self):
        def source(name):
            return yaml.safe_load((ROOT / "catalog" / f"{name}.yaml").read_text())[name]

        questions = self.index["questions"]
        self.assertEqual([sq["id"] for sq in questions], [sq["id"] for sq in source("questions")])
        children = [sqi for sq in questions for sqi in sq["instances"]]
        self.assertCountEqual([sqi["id"] for sqi in children], [sqi["id"] for sqi in source("instances")])
        self.assertCountEqual([sqi["evaluation"]["id"] for sqi in children if sqi["evaluation"]],
                              [plan["id"] for plan in source("evaluations")])
        self.assertEqual(self.index["supporting"], source("supporting"))
        self.assertEqual(self.index["covered"], sum(bool(sq["instances"]) for sq in questions))
        self.assertTrue(any(len(sq["instances"]) > 1 for sq in questions))
        for objective, domains in self.index["coverage"].items():
            for domain, count in domains.items():
                expected = {sq["id"] for sq in questions
                            if objective == sq["objective_id"] and domain in sq["domain_ids"]}
                self.assertEqual(count, len(expected))

    def test_regeneration_and_escaping(self):
        index = copy.deepcopy(self.index)
        hostile = '</script><img src=x onerror=alert(1)> @@STYLE@@'
        index["questions"][0]["question"] = hostile
        first = render(index)
        self.assertEqual(first, render(index))
        self.assertNotIn(hostile, first)
        payload = first.split('type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(payload)["questions"][0]["question"], hostile)

    def test_approved_rights_notice_is_rendered_as_text(self):
        notice = "Copyright © Example <example@example.org>"
        result = render(self.index, rights_notice=notice)
        self.assertIn("<footer><p>Copyright © Example &lt;example@example.org&gt;</p></footer>", result)
        self.assertNotIn("<footer>", render(self.index))

    def test_broken_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog = Path(temp) / "catalog"
            shutil.copytree(ROOT / "catalog", catalog)
            path = catalog / "instances.yaml"
            path.write_text(path.read_text().replace("evaluation_id: EVAL-0001",
                                                    "evaluation_id: EVAL-9999", 1))
            with self.assertRaisesRegex(ValueError, "SQI-0001:.*EVAL-9999"):
                build_index(catalog)

    def test_stale_index_falls_back_to_lexical_html(self):
        semantic = build_semantic_index(self.index["questions"])
        self.assertEqual(semantic, build_semantic_index(self.index["questions"], semantic))
        modified = copy.deepcopy(self.index["questions"])
        modified[0]["instances"][0]["question"] += " revised"
        with self.assertRaisesRegex(ValueError, "stale semantic index"):
            build_semantic_index(modified, semantic)

        with tempfile.TemporaryDirectory() as temp:
            cache = Path(temp) / "semantic.json"
            html = Path(temp) / "index.html"
            cache.write_text(json.dumps({**semantic, "model_revision": "old"}))
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/generate_catalog_explorer.py"),
                 "--semantic-index", str(cache), "--output", str(html)],
                check=True, capture_output=True, text=True,
            )
            self.assertIn("stale semantic index", result.stderr)
            payload = html.read_text().split('type="application/json">', 1)[1].split("</script>", 1)[0]
            self.assertNotIn("semantic", json.loads(payload))

    def test_corrupted_index_vectors_are_rejected(self):
        semantic = build_semantic_index(self.index["questions"])
        vector = next(iter(semantic["rows"].values()))[0]
        vector[0] = 1 - vector[0]
        with self.assertRaisesRegex(ValueError, "integrity check"):
            build_semantic_index(self.index["questions"], semantic)
