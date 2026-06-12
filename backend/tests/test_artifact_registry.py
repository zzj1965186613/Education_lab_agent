import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.artifacts import (  # noqa: E402
    ArtifactRegistryService,
    ArtifactStateTransitionError,
    ArtifactStatus,
    ArtifactType,
    ArtifactValidationError,
    InMemoryArtifactRepository,
)


VALID_CHECKSUM = "a" * 64


def artifact_fields(**overrides):
    fields = {
        "id": "art_valid_dataset",
        "artifact_type": ArtifactType.RAW_DATASET_CSV,
        "status": ArtifactStatus.AVAILABLE,
        "experiment_id": "exp_muon_001",
        "dataset_id": "ds_muon_001",
        "job_id": "job_upload_001",
        "created_by": "user_instructor_001",
        "storage_uri": "experiments/exp_muon_001/datasets/raw.csv",
        "content_type": "text/csv",
        "filename": "raw.csv",
        "byte_size": 128,
        "checksum_sha256": VALID_CHECKSUM,
        "schema_version": None,
        "template_version": None,
        "source_artifact_ids": (),
        "metadata": {},
    }
    fields.update(overrides)
    return fields


class ArtifactRegistryTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryArtifactRepository()
        self.service = ArtifactRegistryService(self.repository)

    def test_create_valid_artifact(self):
        artifact = self.service.create_artifact(**artifact_fields())

        self.assertEqual(artifact.id, "art_valid_dataset")
        self.assertEqual(artifact.artifact_type, ArtifactType.RAW_DATASET_CSV)
        self.assertEqual(artifact.status, ArtifactStatus.AVAILABLE)
        self.assertEqual(self.service.get_artifact("art_valid_dataset"), artifact)

    def test_reject_absolute_storage_uri(self):
        invalid_uris = [
            r"C:\data\raw.csv",
            "E:/data/raw.csv",
            r"\\server\share\raw.csv",
            "/var/data/raw.csv",
            "experiments/../raw.csv",
        ]

        for index, storage_uri in enumerate(invalid_uris):
            with self.subTest(storage_uri=storage_uri):
                with self.assertRaises(ArtifactValidationError):
                    self.service.create_artifact(
                        **artifact_fields(
                            id=f"art_invalid_storage_{index}",
                            storage_uri=storage_uri,
                        )
                    )

    def test_reject_invalid_checksum(self):
        with self.assertRaises(ArtifactValidationError):
            self.service.create_artifact(
                **artifact_fields(
                    id="art_bad_checksum",
                    checksum_sha256="not-a-sha256",
                )
            )

    def test_reject_invalid_transition(self):
        artifact = self.service.create_artifact(
            **artifact_fields(
                id="art_pending_then_failed",
                status=ArtifactStatus.PENDING,
                storage_uri=None,
            )
        )
        self.assertEqual(artifact.status, ArtifactStatus.PENDING)

        failed = self.service.mark_failed("art_pending_then_failed")
        self.assertEqual(failed.status, ArtifactStatus.FAILED)

        with self.assertRaises(ArtifactStateTransitionError):
            self.service.mark_available("art_pending_then_failed")

    def test_list_by_experiment(self):
        self.service.create_artifact(**artifact_fields(id="art_exp_one_a", experiment_id="exp_one"))
        self.service.create_artifact(**artifact_fields(id="art_exp_one_b", experiment_id="exp_one"))
        self.service.create_artifact(**artifact_fields(id="art_exp_two", experiment_id="exp_two"))

        artifacts = self.service.list_by_experiment("exp_one")

        self.assertEqual(["art_exp_one_a", "art_exp_one_b"], [artifact.id for artifact in artifacts])

    def test_json_artifact_requires_schema_version(self):
        with self.assertRaises(ArtifactValidationError):
            self.service.create_artifact(
                **artifact_fields(
                    id="art_analysis_json",
                    artifact_type=ArtifactType.ANALYSIS_RESULT_JSON,
                    status=ArtifactStatus.PENDING,
                    storage_uri=None,
                    content_type="application/json",
                    filename="analysis_result.json",
                    byte_size=None,
                    checksum_sha256=None,
                    schema_version=None,
                )
            )

    def test_pending_json_artifact_allows_missing_checksum(self):
        artifact = self.service.create_artifact(
            **artifact_fields(
                id="art_pending_design_json",
                artifact_type=ArtifactType.EXPERIMENT_DESIGN_JSON,
                status=ArtifactStatus.PENDING,
                storage_uri=None,
                content_type="application/json",
                filename="experiment_design.json",
                byte_size=None,
                checksum_sha256=None,
                schema_version="1.0",
            )
        )

        self.assertIsNone(artifact.checksum_sha256)
        self.assertEqual(artifact.status, ArtifactStatus.PENDING)

    def test_self_reference_rejected(self):
        with self.assertRaises(ArtifactValidationError):
            self.service.create_artifact(
                **artifact_fields(
                    id="art_self_reference",
                    source_artifact_ids=("art_self_reference",),
                )
            )


if __name__ == "__main__":
    unittest.main()

