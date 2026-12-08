import unittest

import yaml

from scripts.catalog_yaml import safe_load


class CatalogYamlTests(unittest.TestCase):
    def test_resolves_catalog_values_like_pyyaml_safe_load(self):
        source = """
defaults: &defaults
  active: true
  threshold: 1.5
  missing: null
row:
  <<: *defaults
  label: "Glucose (µg/mL)"
"""
        self.assertEqual(safe_load(source), yaml.safe_load(source))

    def test_rejects_unknown_tags_and_invalid_syntax(self):
        for source in ("!unknown value", "records: [unclosed"):
            with self.subTest(source=source), self.assertRaises(yaml.YAMLError):
                safe_load(source)
