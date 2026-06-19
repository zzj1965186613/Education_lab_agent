import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.analysis import (  # noqa: E402
    ANALYSIS_RESULT_SCHEMA_VERSION,
    ANALYSIS_SERVICE_VERSION,
    CHART_SCHEMA_VERSION,
    EXPONENTIAL_FIT_ENGINE_VERSION,
    EXPONENTIAL_FIT_SCHEMA_VERSION,
    HISTOGRAM_SCHEMA_VERSION,
    LIFETIME_HISTOGRAM_CHART_TYPE,
    SVG_CONTENT_TYPE,
    AnalysisJobExecutionService,
    InMemoryAnalysisJobRepository,
)
from backend.app.analysis.charts import build_lifetime_histogram  # noqa: E402
from backend.app.artifacts import (  # noqa: E402
    ArtifactRegistryService,
    ArtifactStatus,
    ArtifactType,
    InMemoryArtifactRepository,
)
from backend.app.auth import AuthService, InMemoryUserRepository, UserRole  # noqa: E402
from backend.app.datasets import (  # noqa: E402
    DatasetAnalysisStatus,
    DatasetCleaningService,
    DatasetUploadService,
    InMemoryDatasetRepository,
)
from backend.app.experiments import (  # noqa: E402
    ExperimentProjectService,
    ExperimentStatus,
    InMemoryExperimentProjectRepository,
)
from backend.app.jobs import InMemoryJobRepository, JobService, JobStatus, JobType  # noqa: E402
from backend.app.storage import (  # noqa: E402
    LocalObjectStorageProvider,
    analysis_chart_key,
    analysis_diagnostics_key,
    analysis_result_key,
)


class AnalysisJobExecutionServiceTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = TemporaryDirectory()
        self.auth = AuthService(InMemoryUserRepository())
        self.owner = self.auth.create_user(
            id="usr_analysis_owner",
            email="analysis-owner@example.edu",
            name="Analysis Owner",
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
        self.project = self.experiments.create_project(
            actor=self.owner,
            id="exp_analysis_execution",
            title="Muon Analysis Execution",
            input_prompt="Analyze a cleaned muon lifetime CSV.",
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

    def upload_and_clean(
        self,
        *,
        dataset_id,
        raw_artifact_id,
        validation_job_id,
        cleaned_artifact_id,
        file_bytes=None,
    ):
        if file_bytes is None:
            file_bytes = (PROJECT_ROOT / "samples" / "valid_muon_lifetime_counts.csv").read_bytes()
        self.uploads.upload_csv_dataset(
            experiment_id=self.project.id,
            actor=self.owner,
            file_bytes=file_bytes,
            filename="analysis.csv",
            content_type="text/csv",
            metadata={"notes": "analysis execution test"},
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

    def test_successful_analysis_job_persists_result_artifact_and_lifecycle(self):
        cleaned = self.upload_and_clean(
            dataset_id="ds_analysis_success",
            raw_artifact_id="art_analysis_success_raw",
            validation_job_id="job_validate_analysis_success",
            cleaned_artifact_id="art_analysis_success_cleaned",
        )

        queued = self.analysis.queue_analysis(
            "ds_analysis_success",
            requested_by=self.owner.id,
            idempotency_key="analyze-success",
            parameters={},
            job_id="job_analyze_success",
            analysis_job_id="anjob_success",
            result_artifact_id="art_analysis_success_result",
            diagnostics_artifact_id="art_analysis_success_diagnostics",
            histogram_chart_artifact_id="art_analysis_success_histogram_svg",
        )

        self.assertEqual(JobStatus.QUEUED, queued.job.status)
        self.assertEqual(JobType.ANALYZE_DATASET, queued.job.job_type)
        self.assertEqual(JobStatus.QUEUED, queued.analysis_job.status)
        self.assertEqual(
            DatasetAnalysisStatus.ANALYSIS_QUEUED,
            self.datasets.get("ds_analysis_success").analysis_status,
        )

        executed = self.analysis.execute_next()

        self.assertIsNotNone(executed)
        self.assertEqual(JobStatus.SUCCEEDED, executed.job.status)
        self.assertEqual(1, executed.job.attempt_count)
        self.assertEqual(
            ("art_analysis_success_result", "art_analysis_success_histogram_svg"),
            executed.job.output_artifact_ids,
        )
        self.assertIsNone(executed.job.error)
        self.assertEqual(JobStatus.SUCCEEDED, executed.analysis_job.status)
        self.assertEqual("art_analysis_success_result", executed.analysis_job.results_artifact_id)
        self.assertEqual(("art_analysis_success_histogram_svg",), executed.analysis_job.chart_artifact_ids)
        self.assertIsNone(executed.analysis_job.diagnostics_artifact_id)
        self.assertEqual(
            DatasetAnalysisStatus.ANALYSIS_READY,
            self.datasets.get("ds_analysis_success").analysis_status,
        )

        artifact = executed.result_artifact
        self.assertIsNotNone(artifact)
        self.assertEqual(ArtifactType.ANALYSIS_RESULT_JSON, artifact.artifact_type)
        self.assertEqual(ArtifactStatus.AVAILABLE, artifact.status)
        self.assertEqual("job_analyze_success", artifact.job_id)
        self.assertEqual(cleaned.cleaned_artifact.id, artifact.source_artifact_ids[1])
        self.assertEqual(ANALYSIS_RESULT_SCHEMA_VERSION, artifact.schema_version)
        self.assertEqual(analysis_result_key(self.project.id, "anjob_success"), artifact.storage_uri)

        chart_artifact = executed.chart_artifacts[0]
        self.assertEqual(ArtifactType.CHART_SVG, chart_artifact.artifact_type)
        self.assertEqual(ArtifactStatus.AVAILABLE, chart_artifact.status)
        self.assertEqual("job_analyze_success", chart_artifact.job_id)
        self.assertEqual(SVG_CONTENT_TYPE, chart_artifact.content_type)
        self.assertEqual("lifetime_histogram.svg", chart_artifact.filename)
        self.assertEqual(
            analysis_chart_key(self.project.id, "anjob_success", "lifetime_histogram.svg"),
            chart_artifact.storage_uri,
        )
        self.assertEqual(cleaned.cleaned_artifact.id, chart_artifact.source_artifact_ids[1])
        self.assertEqual(CHART_SCHEMA_VERSION, chart_artifact.metadata["schema_version"])
        self.assertEqual(LIFETIME_HISTOGRAM_CHART_TYPE, chart_artifact.metadata["chart_type"])
        self.assertEqual(6022, chart_artifact.metadata["total_counts"])
        chart_svg = self.storage.get_bytes(chart_artifact.storage_uri).decode("utf-8")
        self.assertIn("<svg", chart_svg)
        self.assertIn("Muon Lifetime Histogram", chart_svg)

        payload = json.loads(self.storage.get_bytes(artifact.storage_uri).decode("utf-8"))
        self.assertEqual(ANALYSIS_RESULT_SCHEMA_VERSION, payload["schema_version"])
        self.assertEqual(ANALYSIS_SERVICE_VERSION, payload["analysis_service_version"])
        self.assertEqual("anjob_success", payload["analysis_job_id"])
        self.assertEqual("job_analyze_success", payload["job_id"])
        self.assertEqual("ds_analysis_success", payload["dataset_id"])
        self.assertEqual("art_analysis_success_cleaned", payload["cleaned_dataset_artifact_id"])
        self.assertEqual({}, payload["parameters"])
        self.assertEqual(["time_us", "count"], payload["dataset_summary"]["columns"])
        self.assertEqual(21, payload["dataset_summary"]["row_count"])
        self.assertEqual(HISTOGRAM_SCHEMA_VERSION, payload["histogram"]["schema_version"])
        self.assertEqual("counts", payload["histogram"]["source_format"])
        self.assertEqual(21, len(payload["histogram"]["counts"]))
        self.assertEqual(6022, payload["histogram"]["total_counts"])
        self.assertEqual(0.5, payload["histogram"]["bin_width_us"])
        self.assertEqual(EXPONENTIAL_FIT_SCHEMA_VERSION, payload["fit"]["schema_version"])
        self.assertEqual(EXPONENTIAL_FIT_ENGINE_VERSION, payload["fit"]["fit_engine_version"])
        self.assertEqual("exponential_decay_with_background", payload["fit"]["model"])
        self.assertEqual(["amplitude", "lifetime", "background"], payload["fit"]["parameter_order"])
        self.assertEqual(21, payload["fit"]["bin_count"])
        self.assertAlmostEqual(1200.0, payload["fit"]["amplitude"]["value"], delta=240.0)
        self.assertAlmostEqual(2.2, payload["fit"]["lifetime"]["value"], delta=0.25)
        self.assertAlmostEqual(8.0, payload["fit"]["background"]["value"], delta=15.0)
        self.assertGreater(payload["fit"]["amplitude"]["standard_error"], 0)
        self.assertGreater(payload["fit"]["lifetime"]["standard_error"], 0)
        self.assertLessEqual(payload["fit"]["lifetime"]["standard_error"], 0.35)
        self.assertLess(
            payload["fit"]["lifetime"]["confidence_interval_95"][0],
            payload["fit"]["lifetime"]["value"],
        )
        self.assertGreater(
            payload["fit"]["lifetime"]["confidence_interval_95"][1],
            payload["fit"]["lifetime"]["value"],
        )
        self.assertEqual(3, len(payload["fit"]["covariance_matrix"]))
        self.assertTrue(all(len(row) == 3 for row in payload["fit"]["covariance_matrix"]))
        self.assertEqual(18, payload["fit_quality"]["degrees_of_freedom"])
        self.assertLessEqual(payload["fit_quality"]["reduced_chi_square"], 2.5)
        self.assertEqual(["OK"], payload["fit_quality"]["diagnostic_codes"])
        self.assertEqual(["OK"], payload["diagnostic_codes"])
        self.assertEqual(21, len(payload["residuals"]))
        self.assertEqual(21, len(payload["normalized_residuals"]))
        self.assertEqual(21, len(payload["fitted_counts"]))
        self.assertEqual(["art_analysis_success_histogram_svg"], payload["chart_artifact_ids"])
        self.assertEqual("art_analysis_success_histogram_svg", payload["charts"][0]["artifact_id"])
        self.assertEqual("chart_svg", payload["charts"][0]["artifact_type"])
        self.assertEqual(LIFETIME_HISTOGRAM_CHART_TYPE, payload["charts"][0]["chart_type"])

    def test_event_histogram_binning_is_deterministic(self):
        cleaned_bytes = b"event_time_us,event_id\n0.05,1\n0.12,2\n0.51,3\n0.74,4\n1.10,5\n"

        first = build_lifetime_histogram(cleaned_bytes, source_format="events", parameters={})
        second = build_lifetime_histogram(cleaned_bytes, source_format="events", parameters={})

        self.assertEqual(first, second)
        self.assertEqual(HISTOGRAM_SCHEMA_VERSION, first["schema_version"])
        self.assertEqual("events", first["source_format"])
        self.assertEqual(0.5, first["bin_width_us"])
        self.assertEqual([2, 2, 1], first["counts"])
        self.assertEqual(5, first["total_counts"])
        self.assertEqual([0, 0.5, 1], first["bin_starts_us"])
        self.assertEqual([0.5, 1, 1.5], first["bin_ends_us"])

    def test_histogram_generation_failure_persists_diagnostics_artifact(self):
        cleaned = self.upload_and_clean(
            dataset_id="ds_analysis_bad_histogram",
            raw_artifact_id="art_analysis_bad_histogram_raw",
            validation_job_id="job_validate_analysis_bad_histogram",
            cleaned_artifact_id="art_analysis_bad_histogram_cleaned",
        )
        self.storage.put_bytes(
            cleaned.cleaned_artifact.storage_uri,
            b"time_us,count\n0,bad\n",
            "text/csv",
        )

        self.analysis.queue_analysis(
            "ds_analysis_bad_histogram",
            requested_by=self.owner.id,
            idempotency_key="analyze-bad-histogram",
            job_id="job_analyze_bad_histogram",
            analysis_job_id="anjob_bad_histogram",
            result_artifact_id="art_analysis_bad_histogram_result",
            diagnostics_artifact_id="art_analysis_bad_histogram_diagnostics",
            histogram_chart_artifact_id="art_analysis_bad_histogram_svg",
        )

        executed = self.analysis.execute_next()

        self.assertIsNotNone(executed)
        self.assertEqual(JobStatus.FAILED, executed.job.status)
        self.assertEqual("analysis_histogram", executed.job.error.error_type)
        self.assertEqual("HISTOGRAM_NUMERIC_PARSE_FAILED", executed.job.error.error_code)
        self.assertEqual(("art_analysis_bad_histogram_cleaned",), executed.job.error.source_artifact_ids)
        self.assertEqual((), executed.job.output_artifact_ids)
        self.assertEqual(JobStatus.FAILED, executed.analysis_job.status)
        self.assertIsNone(executed.analysis_job.results_artifact_id)
        self.assertEqual((), executed.analysis_job.chart_artifact_ids)
        self.assertEqual(
            "art_analysis_bad_histogram_diagnostics",
            executed.analysis_job.diagnostics_artifact_id,
        )

        diagnostics = executed.diagnostics_artifact
        self.assertIsNotNone(diagnostics)
        payload = json.loads(self.storage.get_bytes(diagnostics.storage_uri).decode("utf-8"))
        self.assertEqual("failed", payload["status"])
        self.assertEqual("analysis_histogram", payload["error"]["error_type"])
        self.assertEqual("HISTOGRAM_NUMERIC_PARSE_FAILED", payload["error"]["error_code"])
        self.assertEqual(
            "art_analysis_bad_histogram_cleaned",
            payload["error"]["metadata"]["cleaned_artifact_id"],
        )
        self.assertEqual(2, payload["error"]["metadata"]["row_number"])
        self.assertEqual("count", payload["error"]["metadata"]["column"])

    def test_fit_failure_persists_diagnostics_artifact(self):
        cleaned = self.upload_and_clean(
            dataset_id="ds_analysis_bad_fit",
            raw_artifact_id="art_analysis_bad_fit_raw",
            validation_job_id="job_validate_analysis_bad_fit",
            cleaned_artifact_id="art_analysis_bad_fit_cleaned",
            file_bytes=(PROJECT_ROOT / "samples" / "sparse_or_poor_fit.csv").read_bytes(),
        )

        self.analysis.queue_analysis(
            "ds_analysis_bad_fit",
            requested_by=self.owner.id,
            idempotency_key="analyze-bad-fit",
            job_id="job_analyze_bad_fit",
            analysis_job_id="anjob_bad_fit",
            result_artifact_id="art_analysis_bad_fit_result",
            diagnostics_artifact_id="art_analysis_bad_fit_diagnostics",
            histogram_chart_artifact_id="art_analysis_bad_fit_svg",
        )

        executed = self.analysis.execute_next()

        self.assertIsNotNone(executed)
        self.assertEqual(JobStatus.FAILED, executed.job.status)
        self.assertEqual("analysis_fit", executed.job.error.error_type)
        self.assertEqual("INSUFFICIENT_BINS", executed.job.error.error_code)
        self.assertEqual(("art_analysis_bad_fit_cleaned",), executed.job.error.source_artifact_ids)
        self.assertEqual((), executed.job.output_artifact_ids)
        self.assertEqual(JobStatus.FAILED, executed.analysis_job.status)
        self.assertIsNone(executed.analysis_job.results_artifact_id)
        self.assertEqual((), executed.analysis_job.chart_artifact_ids)
        self.assertEqual(
            "art_analysis_bad_fit_diagnostics",
            executed.analysis_job.diagnostics_artifact_id,
        )
        self.assertEqual(
            DatasetAnalysisStatus.ANALYSIS_FAILED,
            self.datasets.get("ds_analysis_bad_fit").analysis_status,
        )

        diagnostics = executed.diagnostics_artifact
        self.assertIsNotNone(diagnostics)
        payload = json.loads(self.storage.get_bytes(diagnostics.storage_uri).decode("utf-8"))
        self.assertEqual("failed", payload["status"])
        self.assertEqual("analysis_fit", payload["error"]["error_type"])
        self.assertEqual("INSUFFICIENT_BINS", payload["error"]["error_code"])
        self.assertEqual(
            "art_analysis_bad_fit_cleaned",
            payload["error"]["metadata"]["cleaned_artifact_id"],
        )
        self.assertEqual(10, payload["error"]["metadata"]["minimum_fit_bins"])
        self.assertEqual(5, payload["error"]["metadata"]["actual_bins"])

    def test_failed_analysis_job_persists_diagnostics_artifact(self):
        cleaned = self.upload_and_clean(
            dataset_id="ds_analysis_missing_input",
            raw_artifact_id="art_analysis_missing_input_raw",
            validation_job_id="job_validate_analysis_missing_input",
            cleaned_artifact_id="art_analysis_missing_input_cleaned",
        )
        self.storage.delete(cleaned.cleaned_artifact.storage_uri)

        self.analysis.queue_analysis(
            "ds_analysis_missing_input",
            requested_by=self.owner.id,
            idempotency_key="analyze-missing-input",
            job_id="job_analyze_missing_input",
            analysis_job_id="anjob_missing_input",
            result_artifact_id="art_analysis_missing_input_result",
            diagnostics_artifact_id="art_analysis_missing_input_diagnostics",
        )

        executed = self.analysis.execute_next()

        self.assertIsNotNone(executed)
        self.assertEqual(JobStatus.FAILED, executed.job.status)
        self.assertEqual(1, executed.job.attempt_count)
        self.assertEqual((), executed.job.output_artifact_ids)
        self.assertEqual("ANALYSIS_INPUT_UNAVAILABLE", executed.job.error.error_code)
        self.assertEqual(("art_analysis_missing_input_cleaned",), executed.job.error.source_artifact_ids)
        self.assertEqual(
            "art_analysis_missing_input_diagnostics",
            executed.job.error.metadata["diagnostics_artifact_id"],
        )
        self.assertEqual(JobStatus.FAILED, executed.analysis_job.status)
        self.assertIsNone(executed.analysis_job.results_artifact_id)
        self.assertEqual(
            "art_analysis_missing_input_diagnostics",
            executed.analysis_job.diagnostics_artifact_id,
        )
        self.assertEqual(
            DatasetAnalysisStatus.ANALYSIS_FAILED,
            self.datasets.get("ds_analysis_missing_input").analysis_status,
        )

        diagnostics = executed.diagnostics_artifact
        self.assertIsNotNone(diagnostics)
        self.assertEqual(ArtifactType.ANALYSIS_DIAGNOSTICS_JSON, diagnostics.artifact_type)
        self.assertEqual(ArtifactStatus.AVAILABLE, diagnostics.status)
        self.assertEqual("job_analyze_missing_input", diagnostics.job_id)
        self.assertEqual(
            analysis_diagnostics_key(self.project.id, "anjob_missing_input"),
            diagnostics.storage_uri,
        )

        payload = json.loads(self.storage.get_bytes(diagnostics.storage_uri).decode("utf-8"))
        self.assertEqual("failed", payload["status"])
        self.assertEqual("ANALYSIS_INPUT_UNAVAILABLE", payload["error"]["error_code"])
        self.assertEqual(
            ["art_analysis_missing_input_cleaned"],
            payload["error"]["source_artifact_ids"],
        )
        self.assertEqual(
            "art_analysis_missing_input_cleaned",
            payload["error"]["metadata"]["cleaned_artifact_id"],
        )


if __name__ == "__main__":
    unittest.main()
