import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.analysis import (  # noqa: E402
    ANALYSIS_RESULT_REVIEW_SCHEMA_VERSION,
    AnalysisJobExecutionService,
    AnalysisResultRetrievalError,
    AnalysisResultReviewService,
    InMemoryAnalysisJobRepository,
)
from backend.app.api.v1.analysis import (  # noqa: E402
    build_analysis_result_response,
    status_for_analysis_result_error,
)
from backend.app.artifacts import ArtifactRegistryService, InMemoryArtifactRepository  # noqa: E402
from backend.app.auth import AuthService, InMemoryUserRepository, UserRole  # noqa: E402
from backend.app.datasets import (  # noqa: E402
    DatasetCleaningService,
    DatasetUploadService,
    InMemoryDatasetRepository,
)
from backend.app.experiments import (  # noqa: E402
    ExperimentProjectService,
    ExperimentStatus,
    InMemoryExperimentProjectRepository,
)
from backend.app.jobs import InMemoryJobRepository, JobService  # noqa: E402
from backend.app.storage import LocalObjectStorageProvider  # noqa: E402


class AnalysisResultApiTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = TemporaryDirectory()
        self.auth = AuthService(InMemoryUserRepository())
        self.owner = self.auth.create_user(
            id="usr_analysis_api_owner",
            email="analysis-api-owner@example.edu",
            name="Analysis API Owner",
            role=UserRole.INSTRUCTOR,
            password="owner-password",
        )

        self.experiments = ExperimentProjectService(InMemoryExperimentProjectRepository())
        self.datasets = InMemoryDatasetRepository()
        self.artifacts = ArtifactRegistryService(InMemoryArtifactRepository())
        self.jobs = JobService(InMemoryJobRepository())
        self.analysis_jobs = InMemoryAnalysisJobRepository()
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
        self.analysis = AnalysisJobExecutionService(
            datasets=self.datasets,
            artifacts=self.artifacts,
            jobs=self.jobs,
            analysis_jobs=self.analysis_jobs,
            storage=self.storage,
        )
        self.result_reader = AnalysisResultReviewService(
            analysis_jobs=self.analysis_jobs,
            jobs=self.jobs,
            artifacts=self.artifacts,
            storage=self.storage,
        )
        self.project = self.experiments.create_project(
            actor=self.owner,
            id="exp_analysis_api",
            title="Muon Analysis API",
            input_prompt="Review a persisted muon lifetime analysis result.",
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

    def upload_and_clean(self, *, dataset_id, raw_artifact_id, validation_job_id, cleaned_artifact_id):
        self.uploads.upload_csv_dataset(
            experiment_id=self.project.id,
            actor=self.owner,
            file_bytes=(PROJECT_ROOT / "samples" / "valid_muon_lifetime_counts.csv").read_bytes(),
            filename="analysis.csv",
            content_type="text/csv",
            metadata={"notes": "analysis result API test"},
            idempotency_key=f"upload-{dataset_id}",
            dataset_id=dataset_id,
            raw_artifact_id=raw_artifact_id,
            validation_job_id=validation_job_id,
        )
        return self.cleaning.create_cleaned_dataset(
            dataset_id,
            cleaned_artifact_id=cleaned_artifact_id,
            created_by=self.owner.id,
        )

    def execute_successful_analysis(self):
        self.upload_and_clean(
            dataset_id="ds_analysis_api_success",
            raw_artifact_id="art_analysis_api_success_raw",
            validation_job_id="job_validate_analysis_api_success",
            cleaned_artifact_id="art_analysis_api_success_cleaned",
        )
        self.analysis.queue_analysis(
            "ds_analysis_api_success",
            requested_by=self.owner.id,
            idempotency_key="analyze-api-success",
            parameters={},
            job_id="job_analyze_api_success",
            analysis_job_id="anjob_api_success",
            result_artifact_id="art_analysis_api_success_result",
            diagnostics_artifact_id="art_analysis_api_success_diagnostics",
            histogram_chart_artifact_id="art_analysis_api_success_histogram_svg",
        )
        executed = self.analysis.execute_next()
        self.assertIsNotNone(executed)
        return executed

    def test_result_response_returns_persisted_json_and_chart_artifact_metadata(self):
        executed = self.execute_successful_analysis()
        stored_payload = json.loads(self.storage.get_bytes(executed.result_artifact.storage_uri).decode("utf-8"))
        stored_payload["review_fixture_marker"] = "persisted-only"
        self.storage.put_bytes(
            executed.result_artifact.storage_uri,
            json.dumps(stored_payload, sort_keys=True).encode("utf-8"),
            "application/json",
        )

        response = build_analysis_result_response(self.result_reader, "anjob_api_success")

        self.assertEqual(ANALYSIS_RESULT_REVIEW_SCHEMA_VERSION, response["schema_version"])
        self.assertEqual("anjob_api_success", response["analysis_job"]["analysis_job_id"])
        self.assertEqual("job_analyze_api_success", response["job"]["job_id"])
        self.assertEqual("art_analysis_api_success_result", response["result_artifact"]["artifact_id"])
        self.assertEqual("analysis_result_json", response["result_artifact"]["artifact_type"])
        self.assertEqual("persisted-only", response["analysis_result_json"]["review_fixture_marker"])
        self.assertEqual("exponential_decay_with_background", response["analysis_result_json"]["fit"]["model"])
        self.assertIn("confidence_interval_95", response["analysis_result_json"]["fit"]["lifetime"])
        self.assertEqual(["OK"], response["analysis_result_json"]["fit_quality"]["diagnostic_codes"])
        self.assertEqual("art_analysis_api_success_histogram_svg", response["chart_artifacts"][0]["artifact_id"])
        self.assertEqual("chart_svg", response["chart_artifacts"][0]["artifact_type"])
        self.assertEqual("lifetime_histogram", response["chart_artifacts"][0]["metadata"]["chart_type"])

    def test_result_response_requires_available_result_artifact(self):
        self.upload_and_clean(
            dataset_id="ds_analysis_api_pending",
            raw_artifact_id="art_analysis_api_pending_raw",
            validation_job_id="job_validate_analysis_api_pending",
            cleaned_artifact_id="art_analysis_api_pending_cleaned",
        )
        self.analysis.queue_analysis(
            "ds_analysis_api_pending",
            requested_by=self.owner.id,
            idempotency_key="analyze-api-pending",
            job_id="job_analyze_api_pending",
            analysis_job_id="anjob_api_pending",
            result_artifact_id="art_analysis_api_pending_result",
            diagnostics_artifact_id="art_analysis_api_pending_diagnostics",
        )

        with self.assertRaises(AnalysisResultRetrievalError) as context:
            build_analysis_result_response(self.result_reader, "anjob_api_pending")

        self.assertEqual("ANALYSIS_RESULT_NOT_READY", context.exception.error_code)
        self.assertEqual("queued", context.exception.details["status"])
        self.assertEqual(409, status_for_analysis_result_error(context.exception.error_code))

    def test_result_response_validates_analysis_job_id(self):
        with self.assertRaises(AnalysisResultRetrievalError) as context:
            build_analysis_result_response(self.result_reader, "../anjob_bad")

        self.assertEqual("INVALID_ANALYSIS_JOB_ID", context.exception.error_code)
        self.assertEqual(400, status_for_analysis_result_error(context.exception.error_code))
        self.assertEqual(404, status_for_analysis_result_error("ANALYSIS_JOB_NOT_FOUND"))


if __name__ == "__main__":
    unittest.main()
