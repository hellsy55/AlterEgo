"""Offline fixtures for shipped manifests and ZIP deletion reconstruction."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from distribution_integrity import (ADDON, REPOSITORY, deletion_report, digest,
                                    validate_distribution, verify_zip)


class DistributionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.manifest = self.root / f"{ADDON}.toc"
        self.manifest.write_text(
            "## Interface: 120107\n#@debug@\nDebug/Gone.lua\n#@end-debug@\nLoader.xml\n"
        )
        for name in ("Libs", "Data", "Modules", "Media"):
            (self.root / name).mkdir()
            (self.root / name / "fixture.txt").touch()
        (self.root / "Bindings.xml").write_text("<Bindings/>")
        (self.root / "Loader.xml").write_text('<Ui><Include file="Sub/First.xml"/></Ui>')
        (self.root / "Sub").mkdir()
        (self.root / "Sub/First.xml").write_text('<Ui><Script file="..\\Old.lua"/></Ui>')
        (self.root / "Old.lua").touch()

    def test_active_xml_chain_and_renamed_target(self):
        self.assertEqual(validate_distribution(self.root, ["Old.lua"]), [("Sub/First.xml", "Old.lua")])
        (self.root / "Old.lua").rename(self.root / "New.lua")
        with self.assertRaisesRegex(ValueError, "Old.lua"):
            validate_distribution(self.root)
        (self.root / "Sub/First.xml").write_text('<Ui><Script file="../New.lua"/></Ui>')
        self.assertEqual(validate_distribution(self.root), [])

    def test_case_mismatch_and_valid_removal(self):
        (self.root / "Sub/First.xml").write_text('<Ui><Script file="../old.lua"/></Ui>')
        with self.assertRaisesRegex(ValueError, "old.lua"):
            validate_distribution(self.root)
        (self.root / "Sub/First.xml").write_text('<Ui><Frame virtual="true" inherits="VirtualTemplate"/></Ui>')
        (self.root / "Old.lua").unlink()
        self.assertEqual(validate_distribution(self.root), [])

    def test_file_present_in_source_but_omitted_from_distribution(self):
        self.assertTrue((self.root / "Old.lua").is_file())
        blob = io.BytesIO()
        with zipfile.ZipFile(blob, "w") as archive:
            for path in self.root.rglob("*"):
                if path.name != "Old.lua":
                    archive.write(path, path.relative_to(self.root).as_posix())
        with self.assertRaisesRegex(ValueError, "Old.lua"):
            validate_distribution(self.root, archive=blob.getvalue())


class AuditAndZipTests(unittest.TestCase):
    def test_upstream_rename_and_fork_deletion(self):
        result = deletion_report(
            {"Old.lua": "original", "Shared.lua": "shared"},
            {"Old.lua": "fork", "Shared.lua": "shared", "Consumer.lua": "fork-only"},
            {"New.lua": "original", "Shared.lua": "shared"},
            {"Old.lua": "fork", "New.lua": "original"},
        )
        self.assertEqual(result["source_removals"], [
            {"path": "Old.lua", "identical_new_paths": ["New.lua"], "fork_changed": True},
        ])
        self.assertEqual(result["retained_source_removals"], ["Old.lua"])
        self.assertEqual(result["candidate_only_removals"], ["Shared.lua"])
        self.assertEqual(result["removed_fork_only_paths"], ["Consumer.lua"])

    def test_commit_zip_exact_deletion_and_rename(self):
        before = {"Old.lua": digest(b"lua")}
        after = {"New.lua": digest(b"lua")}
        base = "a" * 40
        metadata = {
            "repository": REPOSITORY, "schema_version": 2, "deleted_files": ["Old.lua"],
            "file_protection": {
                "target_branch": "new-features", "base_commit": base, "version": 1,
                "hash_mode": "sha256-raw-v1", "files": [
                    {"path": "Old.lua", "operation": "delete", "base_sha256": before["Old.lua"],
                     "final_sha256": None},
                    {"path": "New.lua", "operation": "add", "base_sha256": None,
                     "final_sha256": after["New.lua"]},
                ],
            },
        }
        blob = io.BytesIO()
        with zipfile.ZipFile(blob, "w") as archive:
            archive.writestr("New.lua", b"lua")
            archive.comment = json.dumps(metadata).encode("utf-8")
        verify_zip(blob, before, after, "commit", base)
        with zipfile.ZipFile(blob, "a") as archive:
            metadata["deleted_files"] = []
            archive.comment = json.dumps(metadata).encode("utf-8")
        with self.assertRaisesRegex(ValueError, "deleted_files"):
            verify_zip(blob, before, after, "commit", base)

    def test_installer_overlay_requires_exact_removals(self):
        before = {"Old.lua": digest(b"old"), "Shared.lua": digest(b"shared")}
        after = {"New.lua": digest(b"new"), "Shared.lua": before["Shared.lua"]}
        blob = io.BytesIO()
        with zipfile.ZipFile(blob, "w") as archive:
            archive.writestr(f"{ADDON}/New.lua", b"new")
        verify_zip(blob, before, after, "installer", manual=["Old.lua"])
        with self.assertRaisesRegex(ValueError, "Manual removal"):
            verify_zip(blob, before, after, "installer")
        with zipfile.ZipFile(blob, "a") as archive:
            archive.comment = json.dumps({
                "repository": REPOSITORY, "schema_version": 1, "deleted_files": [],
                "installer_deleted_files": [f"{ADDON}/Old.lua"],
            }).encode("utf-8")
        verify_zip(blob, before, after, "installer")


if __name__ == "__main__":
    unittest.main()
