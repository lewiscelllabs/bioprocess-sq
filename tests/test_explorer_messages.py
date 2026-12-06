"""Build-time contract for the shared explorer copy."""
from pathlib import Path
import tempfile
import unittest

from test_catalog_explorer import ROOT
from explorer_messages import load_messages, validate_references
from generate_catalog_explorer import render


class ExplorerMessagesTests(unittest.TestCase):
    def load(self, source):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "messages.yaml"
            path.write_text(source, encoding="utf-8")
            return load_messages(path)

    def test_yaml_validation(self):
        for message, source in (
            ("duplicate key", "shared:\n  help: Help\n  help: Assistance\n"),
            ("duplicate key", "shared:\n  count:\n    text: '{count}'\n"
             "    parameters: {count: number, count: text}\n"),
            ("invalid parameter names or types", "shared: {count: {text: '{count}', parameters: {count: int}}}"),
            ("invalid parameter names or types", "shared: {count: {text: '{count}', parameters: {bad-name: number}}}"),
            ("placeholders must match", "shared: {count: {text: '{counts}', parameters: {count: number}}}"),
            ("placeholders must match", "shared: {count: {text: '{{count}}', parameters: {count: number}}}"),
            ("expected nonempty text", "shared: {help: '  '}"),
        ):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, message):
                self.load(source)

    def test_unknown_and_nonliteral_references(self):
        messages = self.load("shared: {help: Help}")
        for call, error in (
            ('message("shared.typo")', "missing explorer message"),
            ('formatMessage("shared.help", {})', "incorrect message lookup"),
            ('message(key)', "require literal keys"),
        ):
            with self.subTest(call=call), self.assertRaisesRegex(ValueError, error):
                validate_references(messages, "", {"explorer.js": call})

    def test_catalog_edits_render_as_text_in_both_views(self):
        messages = load_messages(ROOT / "explorer" / "messages.yaml")
        edit = '</script><img src=x onerror="unexpected()"> & @@DATA@@'
        messages["shared.help"] = edit
        rendered = render({}, messages=messages)
        self.assertEqual(rendered, render({}, messages=messages))
        self.assertEqual(rendered.count("&lt;/script&gt;&lt;img"), 3)
        self.assertIn(r'\u003c/script>\u003cimg', rendered)
        self.assertNotIn("<img src=x", rendered)
        self.assertIn("&amp; @@DATA@@", rendered)
        del messages["shared.help"]
        with self.assertRaisesRegex(ValueError, "missing explorer message 'shared.help'"):
            render({}, messages=messages)
