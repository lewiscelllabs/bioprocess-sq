from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_catalog_release import check_release_identity, update_metadata
from generate_catalog_summary import COLLECTIONS, load_catalog


class ReleasePreparationTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        self.git("init", "--quiet")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        catalog = self.repo / "catalog"
        catalog.mkdir()
        for name in COLLECTIONS:
            (catalog / f"{name}.yaml").write_text(
                f"schema_version: 0.4.0\ncatalog_version: 0.4.0-review\nstatus: human-review-pending\n{name}: []\n"
            )
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "Catalog fixture")
        self.sha = self.git("rev-parse", "HEAD")
        self.catalog = catalog

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def test_metadata_only_changes_and_repeatability(self):
        original_rows, original_metadata = load_catalog(self.catalog)
        update_metadata(self.catalog, "0.4.0", "approved-subset")
        rows, metadata = load_catalog(self.catalog)
        self.assertEqual(rows, original_rows)
        self.assertEqual(metadata, {**original_metadata, "catalog_version": "0.4.0", "status": "approved-subset"})
        diff = self.git("diff")
        update_metadata(self.catalog, "0.4.0", "approved-subset")
        self.assertEqual(diff, self.git("diff"))
        self.assertEqual(len(self.git("diff", "--name-only").splitlines()), 7)

    def test_mismatched_or_unannotated_tag(self):
        version = "0.4.0-review"
        tag = "v" + version
        with self.assertRaisesRegex(ValueError, "expected SHA"):
            check_release_identity(self.repo, "f" * 40, version, tag)
        with self.assertRaisesRegex(ValueError, "Declared catalog version"):
            check_release_identity(self.repo, self.sha, "0.4.0", "v0.4.0")
        with self.assertRaisesRegex(ValueError, "v prefix"):
            check_release_identity(self.repo, self.sha, version, "v0.4.0")
        with self.assertRaisesRegex(ValueError, "missing"):
            check_release_identity(self.repo, self.sha, version, tag)
        check_release_identity(self.repo, self.sha, version, tag, before_tag=True)
        self.git("tag", tag)
        with self.assertRaisesRegex(ValueError, "annotated"):
            check_release_identity(self.repo, self.sha, version, tag)
        self.git("tag", "-f", "-a", tag, "-m", "Test tag")
        check_release_identity(self.repo, self.sha, version, tag)
        self.git("commit", "--allow-empty", "-m", "Different commit")
        with self.assertRaisesRegex(ValueError, "expected commit"):
            check_release_identity(self.repo, self.git("rev-parse", "HEAD"), version, tag)


if __name__ == "__main__":
    unittest.main()
