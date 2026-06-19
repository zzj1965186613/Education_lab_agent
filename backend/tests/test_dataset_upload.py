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
from backend.app.auth import (  # noqa: E402
    AuthService,
    InMemoryUserRepository,
    PermissionDeniedError,
    UserRole,
)
from backend.app.core.config import AppConfig  # noqa: E402
from backend.app.datasets import (  # noqa: E402
    DatasetAnalysisStatus,
    DatasetUploadError,
    DatasetUploadService,
    InMemoryDatasetRepository,
)
from backend.app.experiments import (  # noqa: E402
    ExperimentProjectService,
    ExperimentStatus,
    InMemoryExperimentProjectRepository,
)
from backend.app.jobs import InMemoryJobRepository, JobService, JobStatus, JobType  # noqa: E402
from backend.app.main import FASTAPI_AVAILABLE, create_app  # noqa: E402
from backend.app.storage import LocalObjectStorageProvider, raw_dataset_key  # noqa: E402


class DatasetUploadServiceTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = TemporaryDirectory()
        self.auth = AuthService(InMemoryUserRepository())
        self.owner = self.auth.create_user(
            id="usr_dataset_owner",
            email="dataset-owner@example.edu",
            name="Dataset Owner",
            role=UserRole.INSTRUCTOR,
            password="owner-password",
        )
        self.ta = self.auth.create_user(
            id="usr_dataset_ta",
            email="dataset-ta@example.edu",
            name="Dataset TA",
            role=UserRole.TEACHING_ASSISTANT,
            password="ta-password",
        )
        self.outsider = self.auth.create_user(
            id="usr_dataset_outsider",
            email="dataset-outsider@example.edu",
            name="Dataset Outsider",
            role=UserRole.INSTRUCTOR,
            password="outsider-password",
        )

        self.experiment_repository = InMemoryExperimentProjectRepository()
        self.experiments = ExperimentProjectService(self.experiment_repository)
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
            max_upload_bytes=64,
        )
        self.project = self.experiments.create_project(
            actor=self.owner,
            id="exp_dataset_upload",
            title="Muon Dataset Upload",
            input_prompt="Measure muon lifetime from an uploaded CSV.",
            participant_ids=frozenset({self.ta.id}),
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

    def upload(self, **overrides):
        fields = {
            "experiment_id": self.project.id,
            "actor": self.owner,
            "file_bytes": b"time_us,count\n0,10\n1,7\n",
            "filename": "raw.csv",
            "content_type": "text/csv",
            "metadata": {"notes": "first upload"},
            "idempotency_key": "upload-dataset-001",
            "dataset_id": "ds_upload_001",
            "raw_artifact_id": "art_upload_raw_001",
            "validation_job_id": "job_validate_upload_001",
        }
        fields.update(overrides)
        return self.uploads.upload_csv_dataset(**fields)

    def test_csv_upload_stores_raw_bytes_artifact_dataset_and_validation_job(self):
        result = self.upload()

        expected_key = raw_dataset_key(self.project.id, "ds_upload_001", "raw.csv")
        self.assertEqual(expected_key, result.raw_artifact.storage_uri)
        self.assertEqual(b"time_us,count\n0,10\n1,7\n", self.storage.get_bytes(expected_key))

        dataset = self.datasets.get("ds_upload_001")
        self.assertEqual("ds_upload_001", dataset.id)
        self.assertEqual(self.owner.id, dataset.uploader_id)
        self.assertEqual("raw.csv", dataset.filename)
        self.assertEqual("art_upload_raw_001", dataset.raw_artifact_id)
        self.assertIsNone(dataset.cleaned_artifact_id)
        self.assertIsNone(dataset.validation_result_artifact_id)
        self.assertEqual("valid", dataset.schema["status"])
        self.assertEqual("counts", dataset.schema["source_format"])
        self.assertEqual("time", dataset.schema["columns"][0]["mapped_role"])
        self.assertEqual("count", dataset.schema["columns"][1]["mapped_role"])
        self.assertEqual(2, dataset.row_count)
        self.assertEqual(DatasetAnalysisStatus.VALIDATED, dataset.analysis_status)

        artifact = self.artifacts.get_artifact("art_upload_raw_001")
        self.assertEqual(ArtifactType.RAW_DATASET_CSV, artifact.artifact_type)
        self.assertEqual(ArtifactStatus.AVAILABLE, artifact.status)
        self.assertEqual(dataset.id, artifact.dataset_id)
        self.assertEqual("text/csv", artifact.content_type)
        self.assertEqual(len(b"time_us,count\n0,10\n1,7\n"), artifact.byte_size)
        self.assertEqual(64, len(artifact.checksum_sha256))

        job = self.jobs.get_job("job_validate_upload_001")
        self.assertEqual(JobType.VALIDATE_DATASET, job.job_type)
        self.assertEqual(JobStatus.QUEUED, job.status)
        self.assertEqual(dataset.id, job.dataset_id)
        self.assertEqual("art_upload_raw_001", job.input_json["raw_artifact_id"])
        self.assertEqual("valid", job.input_json["validation_status"])
        self.assertEqual("upload-dataset-001", job.idempotency_key)

        project = self.experiments.get_project(self.project.id, actor=self.owner)
        self.assertEqual(ExperimentStatus.DATASET_UPLOADED, project.status)

    def test_participant_can_upload_dataset(self):
        result = self.upload(
            actor=self.ta,
            dataset_id="ds_upload_ta",
            raw_artifact_id="art_upload_ta_raw",
            validation_job_id="job_validate_ta_upload",
            idempotency_key="upload-dataset-ta",
        )

        self.assertEqual(self.ta.id, result.dataset.uploader_id)
        self.assertTrue(self.storage.exists(result.raw_artifact.storage_uri))

    def test_invalid_csv_upload_persists_validation_errors_and_raw_bytes(self):
        result = self.upload(
            file_bytes=b"channel,count\nA,10\n",
            filename="invalid.csv",
            dataset_id="ds_upload_invalid",
            raw_artifact_id="art_upload_invalid_raw",
            validation_job_id="job_validate_upload_invalid",
            idempotency_key="upload-dataset-invalid",
        )

        dataset = self.datasets.get("ds_upload_invalid")
        self.assertEqual(DatasetAnalysisStatus.VALIDATION_FAILED, dataset.analysis_status)
        self.assertEqual(1, dataset.row_count)
        self.assertEqual("invalid", dataset.schema["status"])
        self.assertEqual("unknown", dataset.schema["source_format"])
        self.assertIn(
            "MISSING_REQUIRED_COLUMN",
            {issue["code"] for issue in dataset.schema["issues"]},
        )
        self.assertIsNone(dataset.cleaned_artifact_id)
        self.assertIsNone(dataset.validation_result_artifact_id)
        self.assertEqual(
            b"channel,count\nA,10\n",
            self.storage.get_bytes(result.raw_artifact.storage_uri),
        )

        job = self.jobs.get_job("job_validate_upload_invalid")
        self.assertEqual(JobStatus.QUEUED, job.status)
        self.assertEqual("invalid", job.input_json["validation_status"])

    def test_non_participant_cannot_upload_dataset(self):
        with self.assertRaises(PermissionDeniedError):
            self.upload(
                actor=self.outsider,
                dataset_id="ds_upload_outsider",
                raw_artifact_id="art_upload_outsider_raw",
                validation_job_id="job_validate_outsider_upload",
                idempotency_key="upload-dataset-outsider",
            )

    def test_rejects_non_csv_extension_without_writing_bytes(self):
        with self.assertRaises(DatasetUploadError) as context:
            self.upload(filename="raw.txt")

        self.assertEqual("INVALID_FILE_TYPE", context.exception.error_code)
        self.assertEqual([], list(Path(self.tempdir.name).rglob("*")))

    def test_rejects_unsupported_media_type(self):
        with self.assertRaises(DatasetUploadError) as context:
            self.upload(content_type="application/json")

        self.assertEqual("UNSUPPORTED_MEDIA_TYPE", context.exception.error_code)

    def test_rejects_file_over_configured_size_limit(self):
        with self.assertRaises(DatasetUploadError) as context:
            self.upload(file_bytes=b"x" * 65)

        self.assertEqual("FILE_TOO_LARGE", context.exception.error_code)

    def test_raw_upload_does_not_overwrite_existing_object(self):
        first = self.upload()
        original_key = first.raw_artifact.storage_uri

        with self.assertRaises(DatasetUploadError) as context:
            self.upload(
                file_bytes=b"time_us,count\n0,999\n",
                raw_artifact_id="art_upload_raw_retry",
                validation_job_id="job_validate_upload_retry",
                idempotency_key="upload-dataset-retry",
            )

        self.assertEqual("RAW_DATASET_ALREADY_EXISTS", context.exception.error_code)
        self.assertEqual(b"time_us,count\n0,10\n1,7\n", self.storage.get_bytes(original_key))

    def test_idempotent_replay_returns_existing_upload_result(self):
        first = self.uploads.upload_csv_dataset(
            experiment_id=self.project.id,
            actor=self.owner,
            file_bytes=b"time_us,count\n0,8\n",
            filename="idempotent.csv",
            content_type="text/csv",
            metadata={"notes": "idempotent upload"},
            idempotency_key="upload-idempotent-replay",
        )
        second = self.uploads.upload_csv_dataset(
            experiment_id=self.project.id,
            actor=self.owner,
            file_bytes=b"time_us,count\n0,8\n",
            filename="idempotent.csv",
            content_type="text/csv",
            metadata={"notes": "idempotent upload"},
            idempotency_key="upload-idempotent-replay",
        )

        self.assertEqual(first, second)
        self.assertEqual([first.dataset.id], [dataset.id for dataset in self.datasets.list_by_experiment(self.project.id)])
        self.assertEqual(first.raw_artifact.id, second.raw_artifact.id)
        self.assertEqual(first.validation_job.id, second.validation_job.id)

    def test_idempotency_key_replay_with_different_payload_is_rejected(self):
        self.uploads.upload_csv_dataset(
            experiment_id=self.project.id,
            actor=self.owner,
            file_bytes=b"time_us,count\n0,8\n",
            filename="idempotent.csv",
            content_type="text/csv",
            metadata={"notes": "idempotent upload"},
            idempotency_key="upload-idempotent-conflict",
        )

        with self.assertRaises(DatasetUploadError) as context:
            self.uploads.upload_csv_dataset(
                experiment_id=self.project.id,
                actor=self.owner,
                file_bytes=b"time_us,count\n0,9\n",
                filename="idempotent.csv",
                content_type="text/csv",
                metadata={"notes": "idempotent upload"},
                idempotency_key="upload-idempotent-conflict",
            )

        self.assertEqual("IDEMPOTENCY_KEY_REPLAY_CONFLICT", context.exception.error_code)
        self.assertEqual(1, len(self.datasets.list_by_experiment(self.project.id)))

    def test_invalid_metadata_json_is_rejected_before_storage(self):
        with self.assertRaises(DatasetUploadError) as context:
            self.upload(metadata="{not-json")

        self.assertEqual("METADATA_PARSE_ERROR", context.exception.error_code)
        self.assertEqual([], list(Path(self.tempdir.name).rglob("*")))

    def test_fastapi_upload_route_returns_dataset_metadata_when_available(self):
        if not FASTAPI_AVAILABLE:
            self.skipTest("FastAPI is not installed in this environment.")

        try:
            from fastapi.testclient import TestClient
        except Exception as exc:  # pragma: no cover - depends on optional deps.
            self.skipTest(f"FastAPI TestClient is unavailable: {exc}")

        app = create_app(
            AppConfig(environment="test"),
            dataset_upload_service=self.uploads,
            dataset_actor_resolver=lambda request: self.owner,
        )
        client = TestClient(app)
        response = client.post(
            f"/api/v1/experiments/{self.project.id}/datasets",
            files={"file": ("api_raw.csv", b"time_us,count\n0,4\n", "text/csv")},
            data={"metadata": '{"notes":"api upload"}'},
            headers={"Idempotency-Key": "upload-api-001"},
        )

        self.assertEqual(201, response.status_code)
        payload = response.json()
        self.assertEqual(self.project.id, payload["experiment_id"])
        self.assertEqual(self.owner.id, payload["uploader_id"])
        self.assertEqual("api_raw.csv", payload["filename"])
        self.assertEqual("validated", payload["analysis_status"])
        self.assertEqual("valid", payload["schema"]["status"])
        self.assertEqual("validate_dataset", payload["validation_job"]["job_type"])
        self.assertEqual("queued", payload["validation_job"]["status"])


if __name__ == "__main__":
    unittest.main()
