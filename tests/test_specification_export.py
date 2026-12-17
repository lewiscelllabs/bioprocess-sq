"""Regression checks for #298; the temporary tags are never pushed."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from export_specs import build, git, identity, payloads, source, verify


class SpecificationExportTest(unittest.TestCase):
    def test_exact_tag_and_clean_preview(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp)
            git(repo, "init", "-q")
            git(repo, "config", "user.name", "Test")
            git(repo, "config", "user.email", "test@example.invalid")
            (repo / "record").write_text("one")
            git(repo, "add", "record")
            git(repo, "commit", "-qm", "first")
            head = git(repo, "rev-parse", "HEAD").decode().strip()
            git(repo, "tag", "v1")
            git(repo, "tag", "-a", "v1-annotated", "-m", "temporary test")
            self.assertEqual(identity(repo, "")["namespace"], "dev-" + head)
            self.assertIsNone(identity(repo, "")["release_tag"])
            for tag in ("v1", "v1-annotated"):
                self.assertEqual(identity(repo, tag)["source_sha"], head)
                self.assertEqual(identity(repo, tag)["release_tag"], tag)
            git(repo, "branch", "branch-only")
            for tag in ("branch-only", head, "missing", "../v1", "dev-test"):
                with self.assertRaises(ValueError):
                    identity(repo, tag)
            (repo / "record").write_text("two")
            with self.assertRaisesRegex(ValueError, "clean"):
                identity(repo, "v1")
            with self.assertRaisesRegex(ValueError, "drift"):
                source(repo, "record", accepted=False)
            (repo / "record").write_text("one")
            (repo / "untracked").write_text("secret")
            with self.assertRaisesRegex(ValueError, "clean"):
                identity(repo, "")
            (repo / "untracked").unlink()
            git(repo, "commit", "--allow-empty", "-qm", "second")
            with self.assertRaisesRegex(ValueError, "not checkout HEAD"):
                identity(repo, "v1")

    def test_deterministic_allowlisted_inventory_and_verification(self):
        # The source review pin fixes the accepted scientific bytes. In CI this
        # test runs in the checked-out PR commit; no tag creation in that repo.
        head = git(ROOT, "rev-parse", "HEAD").decode().strip()
        revision = {"kind": "development-preview", "release_tag": None,
                    "source_sha": head, "namespace": f"dev-{head}"}
        files = payloads(ROOT, revision)
        self.assertEqual(files, payloads(ROOT, revision))
        manifest = json.loads(files["manifest.json"])
        self.assertEqual(manifest["source_sha"], head)
        self.assertEqual(manifest["distribution_status"], "local-pre-clearance")
        self.assertEqual(manifest["contracts"]["miaybe_provisional"], "1.0.0-provisional")
        self.assertEqual(manifest["contracts"]["terroir_core"], "0.1.0-pilot")
        self.assertEqual({r["path"] for r in manifest["files"]}, set(files) - {
            "manifest.json", "SHA256SUMS"})
        for entry in manifest["files"]:
            self.assertEqual(sha256(files[entry["path"]]).hexdigest(), entry["sha256"])
        evals = json.loads(files["catalog/evaluations.public.json"])["evaluations"]
        self.assertEqual(len(evals), 286)
        for row in evals:
            self.assertFalse(set(row) & {"oracle", "oracle_status", "tolerance", "dataset_ref"})
            if row["execution_status"] != "planned":
                self.assertNotIn("acceptance_criterion", row)
        for name in ("evaluation", "execution"):
            doc = json.loads(files[f"benchmarks/{name}/interface.public.json"])
            self.assertNotIn("references", doc)
            self.assertTrue(doc["templates"])
            for template in doc["templates"]:
                self.assertEqual(sorted(t["name"] for t in template["analyst_input_specs"]),
                                 template["analyst_inputs"])
        self.assertEqual({p for p in files if p.startswith("synthetic/")}, {
            "synthetic/miaybe-demo/long.json", "synthetic/miaybe-demo/wide.json",
            "synthetic/miaybe-demo/source-mappings.json"})
        for p in files:
            self.assertNotRegex(p, r"(^|/)(oracle|reference[s]?|private|analyst|scripts|generated)(/|\.)")
        with TemporaryDirectory() as temp:
            tmp = Path(temp)
            first, second = tmp / "one", tmp / "two"
            build(first, files)
            build(second, files)
            verify(first, files)
            verify(second, files)
            build(first, files)  # identical rerun is a no-op
            extra = first / "unapproved.txt"
            extra.write_text("SECRET")
            with self.assertRaisesRegex(ValueError, "unexpected"):
                verify(first, files)
            extra.unlink()
            empty = first / "unapproved-directory"
            empty.mkdir()
            with self.assertRaisesRegex(ValueError, "directory inventory"):
                verify(first, files)
            empty.rmdir()
            path = first / "manifest.json"
            path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "checksum"):
                build(first, files)
            path.unlink()
            with self.assertRaisesRegex(ValueError, "missing"):
                verify(first, files)

    def test_committed_exclusion_and_distribution_drift(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            git(ROOT, "clone", "-q", "--no-hardlinks", str(ROOT), str(repo))
            git(repo, "config", "user.name", "Test")
            git(repo, "config", "user.email", "test@example.invalid")
            (repo / "review" / "not-for-distribution.json").write_text('{"oracle":"SECRET_SENTINEL"}')
            git(repo, "add", "review/not-for-distribution.json")
            git(repo, "commit", "-qm", "Unallowlisted fixture")
            git(repo, "tag", "v1-local-test")
            files = payloads(repo, identity(repo, "v1-local-test"))
            self.assertFalse(any(b"SECRET_SENTINEL" in value for value in files.values()))
            # Re-tagging changed scientific files does not confer distribution clearance.
            path = repo / "synthetic/miaybe-demo/long.json"
            path.write_text(path.read_text() + "\n")
            git(repo, "add", str(path))
            git(repo, "commit", "-qm", "Unreviewed fixture revision")
            git(repo, "tag", "v2-local-test")
            with self.assertRaisesRegex(ValueError, "Unreviewed distribution input revision"):
                payloads(repo, identity(repo, "v2-local-test"))


if __name__ == "__main__":
    unittest.main()
