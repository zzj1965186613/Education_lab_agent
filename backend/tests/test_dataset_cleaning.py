import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.artifacts import (  # noqa: E402
    ArtifactRegistryService,
    ArtifactStatus,
    ArtifactType,
    InMemoryArtifactRepository,
)
from backend.app.auth import AuthService, InMemoryUserRepository, UserRole  # noqa: E402
from backend.app.datasets import (  # noqa: E402
    CLEANED_DATASET_SCHEMA_VERSION,
    DatasetAnalysisStatus,
    DatasetCleaningError,
    DatasetCleaningService,
    DatasetMetadata,
    DatasetUploadService,
    InMemoryDatasetRepository,
)
from backend.app.experiments import (  # noqa: E402
    ExperimentProjectService,
    ExperimentStatus,
    InMemoryExperimentProjectRepository,
)
from backend.app.jobs import InMemoryJobRepository, JobService  # noqa: E402
from backend.app.storage import LocalObjectStorageProvider, cleaned_dataset_key  # noqa: E402


class DatasetCleaningServiceTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = TemporaryDirectory()
        self.auth = AuthService(InMemoryUserRepository())
        self.owner = self.auth.create_user(
            id="usr_clean_owner",
            email="clean-owner@example.edu",
            name="Clean Owner",
            role=UserRole.INSTRUCTOR,
            password="owner-password",
        )

        self.experiments = ExperimentProjectService(InMemoryExperimentProjectRepository())
        self.datasets = InMemoryDatasetRepository()
        self.artifacts = ArtifactRegistryService(InMemoryArtifactRepository())
        self.jobs = JobService(InMemoryJobRepository())
        self.storage = LocalObjectStorageProvider(self.tempdir.name)
        self.uploads = DatasetUploadService(
            experiments=self.experiments,
            datasets=self.datasets,
            artifacts=self.artifacts,
            jobs=self.jobs,
            storage=self.storage,
            max_upload_bytes=4096,
        )
        self.cleaning = DatasetCleaningService(
            datasets=self.datasets,
            artifacts=self.artifacts,
            storage=self.storage,
        )
        self.project = self.experiments.create_project(
            actor=self.owner,
            id="exp_dataset_cleaning",
            title="Muon Dataset Cleaning",
            input_prompt="Measure muon lifetime from a cleaned CSV.",
        )
        self.experiments.update_status(
            self.project.id,
            ExperimentStatus.GENERATING_DESIGN,
            actor=self.owner,
        )
        self.experiments.update_status(
            self.project.id,
            ExperimentStatus.DESIGN_READY,
            actor=self.owner,
        )

    def tearDown(self):
        self.tempdir.cleanup()

    def upload(self, *, dataset_id, raw_artifact_id, validation_job_id, payload, filename="raw.csv"):
        return self.uploads.upload_csv_dataset(
            experiment_id=self.project.id,
            actor=self.owner,
            file_bytes=payload,
            filename=filename,
            content_type="text/csv",
            metadata={"notes": "cleaning test"},
            idempotency_key=f"upload-{dataset_id}",
            dataset_id=dataset_id,
            raw_artifact_id=raw_artifact_id,
            validation_job_id=validation_job_id,
        )

    def test_valid_counts_dataset_creates_separate_cleaned_artifact_and_links_metadata(self):
        raw_payload = b"time_us,count,notes\n0,10,first\n1.5,7,second\n"
        upload = self.upload(
            dataset_id="ds_clean_counts",
            raw_artifact_id="art_clean_counts_raw",
            validation_job_id="job_validate_clean_counts",
            payload=raw_payload,
        )

        result = self.cleaning.create_cleaned_dataset(
            "ds_clean_counts",
            cleaned_artifact_id="art_clean_counts_csv",
            created_by=self.owner.id,
        )

        expected_key = cleaned_dataset_key(self.project.id, "ds_clean_counts")
        self.assertNotEqual(upload.raw_artifact.storage_uri, expected_key)
        self.assertEqual(b"time_us,count\n0,10\n1.5,7\n", self.storage.get_bytes(expected_key))
        self.assertEqual(raw_payload, self.storage.get_bytes(upload.raw_artifact.storage_uri))

        artifact = result.cleaned_artifact
        self.assertEqual("art_clean_counts_csv", artifact.id)
        self.assertEqual(ArtifactType.CLEANED_DATASET_CSV, artifact.artifact_type)
        self.assertEqual(ArtifactStatus.AVAILABLE, artifact.status)
        self.assertEqual(expected_key, artifact.storage_uri)
        self.assertEqual("text/csv", artifact.content_type)
        self.assertEqual(("art_clean_counts_raw",), artifact.source_artifact_ids)
        self.assertEqual(CLEANED_DATASET_SCHEMA_VERSION, artifact.metadata["schema_version"])
        self.assertEqual("valid", artifact.metadata["validation_status"])
        self.assertEqual("counts", artifact.metadata["source_format"])
        self.assertEqual(2, artifact.metadata["row_count_cleaned"])
        self.assertEqual(["notes"], artifact.metadata["dropped_columns"])

        dataset = self.datasets.get("ds_clean_counts")
        self.assertEqual("art_clean_counts_csv", dataset.cleaned_artifact_id)
        self.assertEqual(2, dataset.row_count)
        self.assertEqual("art_clean_counts_csv", dataset.schema["cleaned_dataset_artifact_id"])
        self.assertEqual(2, dataset.schema["row_count_cleaned"])
        self.assertEqual("art_clean_counts_raw", dataset.schema["cleaning"]["raw_artifact_id"])

    def test_time_unit_aliases_are_normalized_in_cleaned_counts_output(self):
        self.upload(
            dataset_id="ds_clean_time_ns",
            raw_artifact_id="art_clean_time_ns_raw",
            validation_job_id="job_validate_clean_time_ns",
            payload=b"time_ns,events\n0,10\n500,7\n2500,1\n",
            filename="time_ns.csv",
        )

        result = self.cleaning.create_cleaned_dataset(
            "ds_clean_time_ns",
            cleaned_artifact_id="art_clean_time_ns_csv",
        )

        self.assertEqual(
            b"time_us,count\n0,10\n0.5,7\n2.5,1\n",
            self.storage.get_bytes(result.cleaned_artifact.storage_uri),
        )
        self.assertEqual(3, result.cleaned_artifact.metadata["row_count_cleaned"])

    def test_events_dataset_keeps_canonical_time_first_and_supported_metadata(self):
        self.upload(
            dataset_id="ds_clean_events",
            raw_artifact_id="art_clean_events_raw",
            validation_job_id="job_validate_clean_events",
            payload=b"event_id,event_time_ms,detector_id,ignored\nE1,0.001,D1,x\nE2,0.002,D2,y\n",
            filename="events.csv",
        )

        result = self.cleaning.create_cleaned_dataset(
            "ds_clean_events",
            cleaned_artifact_id="art_clean_events_csv",
        )

        self.assertEqual(
            b"event_time_us,event_id,detector_id\n1,E1,D1\n2,E2,D2\n",
            self.storage.get_bytes(result.cleaned_artifact.storage_uri),
        )
        self.assertEqual(["ignored"], result.cleaned_artifact.metadata["dropped_columns"])

    def test_invalid_validated_dataset_does_not_create_cleaned_output(self):
        self.upload(
            dataset_id="ds_clean_invalid",
            raw_artifact_id="art_clean_invalid_raw",
            validation_job_id="job_validate_clean_invalid",
            payload=b"channel,count\nA,10\n",
            filename="invalid.csv",
        )

        with self.assertRaises(DatasetCleaningError) as context:
            self.cleaning.create_cleaned_dataset(
                "ds_clean_invalid",
                cleaned_artifact_id="art_clean_invalid_csv",
            )

        self.assertEqual("CSV_VALIDATION_FAILED", context.exception.error_code)
        self.assertFalse(self.storage.exists(cleaned_dataset_key(self.project.id, "ds_clean_invalid")))
        dataset = self.datasets.get("ds_clean_invalid")
        self.assertIsNone(dataset.cleaned_artifact_id)
        self.assertEqual(["art_clean_invalid_raw"], [artifact.id for artifact in self.artifacts.list_by_experiment(self.project.id)])

    def test_dataset_without_validation_metadata_does_not_create_cleaned_output(self):
        self.datasets.add(
            DatasetMetadata(
                id="ds_clean_no_validation",
                experiment_id=self.project.id,
                uploader_id=self.owner.id,
                filename="no-validation.csv",
                raw_artifact_id="art_clean_no_validation_raw",
                analysis_status=DatasetAnalysisStatus.NOT_STARTED,
            )
        )

        with self.assertRaises(DatasetCleaningError) as context:
            self.cleaning.create_cleaned_dataset(
                "ds_clean_no_validation",
                cleaned_artifact_id="art_clean_no_validation_csv",
            )

        self.assertEqual("CSV_VALIDATION_REQUIRED", context.exception.error_code)
        self.assertFalse(self.storage.exists(cleaned_dataset_key(self.project.id, "ds_clean_no_validation")))
        self.assertIsNone(self.datasets.get("ds_clean_no_validation").cleaned_artifact_id)


if __name__ == "__main__":
    unittest.main()
