"""Offline capture is an allowlisted UI projection and candidate draft, not execution."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from explorer_miaybe import build_capture
from generate_catalog_explorer import render
from check_reporting_specification import load_provisional
from check_miaybe_interface import assess_claim


class MiaybeCaptureTests(unittest.TestCase):
    def test_projection_and_offline_only(self):
        data = build_capture(ROOT)
        spec, _, _, _ = load_provisional()
        self.assertEqual([x["id"] for x in data["elements"]], [x["id"] for x in spec["elements"]])
        for projected, original in zip(data["elements"], spec["elements"]):
            for key in ("entity", "required_when", "value_schema", "acceptance_checks"):
                self.assertEqual(projected[key], original[key])
        for path, digest in data["pins"].items():
            self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), digest)
        self.assertNotIn("examples", data)
        self.assertNotIn("evidence", data)
        self.assertNotIn("id=\"miaybe-tab\"", render({}))
        self.assertIn("id=\"miaybe-tab\"", render({"miaybe_capture": data}))
        for settings in ({"hosted_review": True},):
            with self.assertRaisesRegex(ValueError, "offline build"):
                render({"miaybe_capture": data, **settings})
        with self.assertRaisesRegex(ValueError, "offline build"):
            render({"miaybe_capture": data}, source_base="https://example.org/")

    @unittest.skipUnless(shutil.which("node"), "Node is required for browser-model parity")
    def test_auto_claims_are_valid_claim_shapes_not_execution(self):
        data = build_capture(ROOT)
        _, contract, definitions, _ = load_provisional()
        script = """
const C = require('./explorer/miaybe.js');
const data = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const table = C.parseCSV('o,v,s,a,t,y\\nobs1,unit1,s1,a1,0,1\\nobs2,unit1,s2,a2,24,');
const mapping = Object.fromEntries(C.columns.map((k,i)=>[k,table.headers[i]]));
const context = {study:'demo',artifact:'synthetic.csv',revision:'1',quantity:'core-vcd',
    basis:'documented basis',unit:'unknown-local',clock:'c1',scope:'experimental-unit',origin:'actual inoculation',timeUnit:'h'};
console.log(JSON.stringify(C.autoClaims(data,C.preview(table,mapping).records, context, 'pending','retrospective')));
"""
        output = subprocess.run(["node", "-e", script], cwd=ROOT, input=json.dumps(data),
                                check=True, text=True, capture_output=True)
        claims = json.loads(output.stdout)
        self.assertGreater(len(claims), 0)
        for claim in claims:
            Draft202012Validator(data["claim_schema"]).validate(claim)
            self.assertEqual(assess_claim(claim, contract, definitions), claim["expected"])
            self.assertNotEqual(claim["expected"], "candidate-satisfied")
        self.assertEqual(sum(c["proposal_id"] == "MIAYBE-P001" for c in claims), 1)
