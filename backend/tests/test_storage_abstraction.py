import sys
from pathlib import Path
import tempfile
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.storage import (  # noqa: E402
    LocalObjectStorageProvider,
    ObjectKeyValidationError,
    ObjectMetadata,
    ObjectNotFoundError,
    analysis_chart_key,
    cleaned_dataset_key,
    ppt_key,
    raw_dataset_key,
    report_key,
    sha256_bytes,
    validate_object_key,
)


class ObjectKeyValidationTests(unittest.TestCase):
    def test_valid_documented_object_keys_are_accepted(self):
        valid_keys = [
            raw_dataset_key("exp_muon_001", "ds_raw_001", "raw.csv"),
            cleaned_dataset_key("exp_muon_001", "ds_raw_001"),
            analysis_chart_key("exp_muon_001", "anjob_fit_001", "lifetime_histogram.png"),
            report_key("exp_muon_001", "rpt_lab_001", "pdf", "muon_lifetime.pdf"),
            ppt_key("exp_muon_001", "rpt_courseware_001", "muon_lifetime.pptx"),
            "experiments/exp_muon_001/analysis/job_fit_001/analysis_result.json",
        ]

        for object_key in valid_keys:
            with self.subTest(object_key=object_key):
                self.assertEqual(object_key, validate_object_key(object_key))

    def test_reject_empty_key(self):
        with self.assertRaises(ObjectKeyValidationError):
            validate_object_key("")

    def test_reject_windows_drive_absolute_paths(self):
        invalid_keys = [
            r"C:\data\raw.csv",
            "E:/data/raw.csv",
            "E:",
        ]

        for object_key in invalid_keys:
            with self.subTest(object_key=object_key):
                with self.assertRaises(ObjectKeyValidationError):
                    validate_object_key(object_key)

    def test_reject_unc_paths(self):
        invalid_keys = [
            r"\\server\share\raw.csv",
            "//server/share/raw.csv",
        ]

        for object_key in invalid_keys:
            with self.subTest(object_key=object_key):
                with self.assertRaises(ObjectKeyValidationError):
                    validate_object_key(object_key)

    def test_reject_parent_traversal(self):
        invalid_keys = [
            "../raw.csv",
            "experiments/../raw.csv",
            "experiments/exp_muon_001/raw..csv",
        ]

        for object_key in invalid_keys:
            with self.subTest(object_key=object_key):
                with self.assertRaises(ObjectKeyValidationError):
                    validate_object_key(object_key)

    def test_reject_leading_slash(self):
        with self.assertRaises(ObjectKeyValidationError):
            validate_object_key("/experiments/exp_muon_001/raw.csv")

    def test_reject_backslash_usage(self):
        with self.assertRaises(ObjectKeyValidationError):
            validate_object_key(r"experiments\exp_muon_001\raw.csv")

    def test_key_builders_reject_part_separators(self):
        with self.assertRaises(ObjectKeyValidationError):
            raw_dataset_key("exp_muon_001", "ds_raw_001", "../raw.csv")


class ChecksumTests(unittest.TestCase):
    def test_sha256_bytes(self):
        self.assertEqual(
            "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824",
            sha256_bytes(b"hello"),
        )


class LocalObjectStorageProviderTests(unittest.TestCase):
    def test_put_get_stat_exists_delete_workflow(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            provider = LocalObjectStorageProvider(Path(temp_dir) / "objects")
            key = raw_dataset_key("exp_muon_001", "ds_raw_001", "raw.csv")
            payload = b"time_us,count\n0.5,101\n"

            metadata = provider.put_bytes(key, payload, "text/csv")

            self.assertIsInstance(metadata, ObjectMetadata)
            self.assertEqual(key, metadata.object_key)
            self.assertEqual("text/csv", metadata.content_type)
            self.assertEqual(len(payload), metadata.byte_size)
            self.assertEqual(sha256_bytes(payload), metadata.checksum_sha256)
            self.assertTrue(provider.exists(key))
            self.assertEqual(payload, provider.get_bytes(key))

            stat = provider.stat(key)
            self.assertEqual(metadata.object_key, stat.object_key)
            self.assertEqual(metadata.content_type, stat.content_type)
            self.assertEqual(metadata.byte_size, stat.byte_size)
            self.assertEqual(metadata.checksum_sha256, stat.checksum_sha256)

            self.assertTrue(provider.delete(key))
            self.assertFalse(provider.exists(key))
            with self.assertRaises(ObjectNotFoundError):
                provider.get_bytes(key)
            self.assertFalse(provider.delete(key))

    def test_auto_creates_parent_directories(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            provider = LocalObjectStorageProvider(Path(temp_dir) / "objects")
            key = report_key("exp_muon_001", "rpt_lab_001", "docx", "report.docx")

            provider.put_bytes(
                key,
                b"docx-bytes",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )

            self.assertTrue((Path(temp_dir) / "objects" / "experiments").exists())
            self.assertTrue(provider.exists(key))

    def test_stat_defaults_content_type_when_sidecar_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            provider = LocalObjectStorageProvider(Path(temp_dir) / "objects")
            key = "experiments/exp_muon_001/logs/job_log.json"
            provider.put_bytes(key, b"{}", "application/json")

            object_path = provider.root / "experiments" / "exp_muon_001" / "logs" / "job_log.json"
            object_path.with_name("job_log.json.metadata.json").unlink()

            metadata = provider.stat(key)

            self.assertEqual("application/octet-stream", metadata.content_type)
            self.assertEqual(2, metadata.byte_size)

    def test_invalid_keys_are_rejected_before_io(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            provider = LocalObjectStorageProvider(temp_dir)

            with self.assertRaises(ObjectKeyValidationError):
                provider.put_bytes("../escape.csv", b"bad", "text/csv")

            self.assertFalse((Path(temp_dir).parent / "escape.csv").exists())

    def test_symlink_escape_is_rejected_when_supported(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "objects"
            outside = Path(temp_dir) / "outside"
            root.mkdir()
            outside.mkdir()
            link = root / "link"

            try:
                link.symlink_to(outside, target_is_directory=True)
            except OSError as exc:
                self.skipTest(f"Directory symlinks are unavailable in this environment: {exc}")

            provider = LocalObjectStorageProvider(root)

            with self.assertRaises(ObjectKeyValidationError):
                provider.put_bytes("link/escape.csv", b"bad", "text/csv")

            self.assertFalse((outside / "escape.csv").exists())


if __name__ == "__main__":
    unittest.main()
