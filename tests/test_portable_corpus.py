import contextlib
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import verify_portable_corpus as portable


class PortableCorpusTests(unittest.TestCase):
    def setUp(self):
        self.receipt = json.loads(portable.RECEIPT.read_bytes())
        self.manifest = json.loads(portable.MANIFEST.read_bytes())

    def test_published_inventory_has_only_distributable_payloads(self):
        entries = portable.check_manifest(self.manifest, self.receipt)
        self.assertEqual(len(entries), 25)
        self.assertEqual(sum(item["role"] == "analyst" for item in entries.values()), 24)
        aggregate = entries[portable.AGGREGATE]
        path = portable.ASSEMBLY.parents[2] / portable.AGGREGATE
        self.assertEqual(portable.content_identity(path, portable.AGGREGATE, aggregate["inflated_bytes"]),
                         (aggregate["content_sha256"], aggregate["inflated_bytes"], aggregate["rows"]))
        for relative in ("oracle/truth.json", "runner/tasks.json", "analyst/tables/../part-00000.jsonl.gz"):
            with self.subTest(relative=relative), self.assertRaisesRegex(ValueError, "outside"):
                portable.payload_role(relative)

    def test_reencoding_byte_changes_and_unexpected_files(self):
        name = "analyst/tables/runs/part-00000.jsonl.gz"
        content = b'{"id":"A"}\n{"id":"B"}\n'
        entries = {name: {"content_sha256": sha256(content).hexdigest(),
                          "inflated_bytes": len(content), "rows": 2}}
        with TemporaryDirectory() as directory:
            root = Path(directory)
            shard = root / name
            shard.parent.mkdir(parents=True)
            encoding_a = gzip.compress(content, compresslevel=9, mtime=0)
            encoding_b = gzip.compress(content, compresslevel=1, mtime=50)
            self.assertNotEqual(encoding_a, encoding_b)
            for encoding in (encoding_a, encoding_b):
                shard.write_bytes(encoding)
                self.assertEqual(list(portable.verify(root, entries)), [(name, None)])
            shard.write_bytes(gzip.compress(content.replace(b'"A"', b'"Z"')))
            self.assertIn("differs", dict(portable.verify(root, entries))[name])
            shard.rename(shard.with_name("unexpected.gz"))
            self.assertEqual(dict(portable.verify(root, entries))[name], "missing regular file")
            self.assertIn("unexpected analyst payload", dict(portable.verify(root, entries)).values())

    def test_verifier_reports_failures_without_private_manifest(self):
        with TemporaryDirectory() as directory, patch("sys.argv", ["verify", directory]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(portable.main(), 1)
            self.assertIn("0/25 portable payload checks passed", out.getvalue())
            self.assertNotIn("freeze-manifest.json", out.getvalue())


if __name__ == "__main__":
    unittest.main()
