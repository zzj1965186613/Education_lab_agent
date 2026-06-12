import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.jobs import (  # noqa: E402
    InMemoryJobRepository,
    JobService,
    JobStateTransitionError,
    JobStatus,
    JobType,
    JobValidationError,
)


def job_fields(**overrides):
    fields = {
        "id": "job_valid_analysis",
        "job_type": JobType.ANALYZE_DATASET,
        "status": JobStatus.QUEUED,
        "experiment_id": "exp_muon_001",
        "dataset_id": "ds_muon_001",
        "requested_by": "user_instructor_001",
        "input_json": {"dataset_id": "ds_muon_001"},
        "output_artifact_ids": (),
        "error": None,
        "idempotency_key": "idem-analysis-001",
        "attempt_count": 0,
        "max_attempts": 2,
    }
    fields.update(overrides)
    return fields


def error_payload(**overrides):
    error = {
        "error_type": "validation",
        "error_code": "CSV_VALIDATION_FAILED",
        "user_message": "The uploaded CSV could not be validated.",
        "developer_message": "Missing required column: time_us.",
        "source_artifact_ids": ("art_raw_dataset",),
        "metadata": {"column": "time_us"},
    }
    error.update(overrides)
    return error


class JobSystemTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryJobRepository()
        self.service = JobService(self.repository)

    def test_create_valid_job(self):
        job = self.service.create_job(**job_fields())

        self.assertEqual(job.id, "job_valid_analysis")
        self.assertEqual(job.job_type, JobType.ANALYZE_DATASET)
        self.assertEqual(job.status, JobStatus.QUEUED)
        self.assertEqual(self.service.get_job("job_valid_analysis"), job)

    def test_idempotent_create_returns_existing_job(self):
        first = self.service.create_job(**job_fields())
        second = self.service.create_job(**job_fields(id="job_duplicate_attempt"))

        self.assertEqual(first, second)
        self.assertEqual("job_valid_analysis", second.id)
        self.assertEqual(1, len(self.repository.list_all()))

    def test_claim_next_queued_transitions_to_running(self):
        self.service.create_job(**job_fields())

        claimed = self.service.claim_next_queued()

        self.assertIsNotNone(claimed)
        self.assertEqual(JobStatus.RUNNING, claimed.status)
        self.assertEqual(1, claimed.attempt_count)
        self.assertIsNotNone(claimed.started_at)

    def test_terminal_states_are_immutable(self):
        self.service.create_job(**job_fields(id="job_success_terminal", idempotency_key="success-terminal"))
        succeeded_claim = self.service.claim_next_queued()
        succeeded = self.service.mark_succeeded(succeeded_claim.id, ["art_analysis_result"])

        self.service.create_job(**job_fields(id="job_failed_terminal", idempotency_key="failed-terminal"))
        failed_claim = self.service.claim_next_queued()
        failed = self.service.mark_failed(failed_claim.id, error_payload())

        self.service.create_job(**job_fields(id="job_canceled_terminal", idempotency_key="canceled-terminal"))
        canceled = self.service.cancel_job("job_canceled_terminal")

        for terminal_job in (succeeded, failed, canceled):
            with self.subTest(job_id=terminal_job.id, status=terminal_job.status):
                with self.assertRaises(JobStateTransitionError):
                    self.service.cancel_job(terminal_job.id)

    def test_mark_succeeded_stores_output_artifact_ids(self):
        self.service.create_job(**job_fields())
        claimed = self.service.claim_next_queued()

        succeeded = self.service.mark_succeeded(
            claimed.id,
            ["art_analysis_result", "art_chart_png"],
        )

        self.assertEqual(JobStatus.SUCCEEDED, succeeded.status)
        self.assertEqual(("art_analysis_result", "art_chart_png"), succeeded.output_artifact_ids)
        self.assertIsNotNone(succeeded.completed_at)

    def test_mark_succeeded_requires_list_of_strings(self):
        self.service.create_job(**job_fields())
        claimed = self.service.claim_next_queued()

        with self.assertRaises(JobValidationError):
            self.service.mark_succeeded(claimed.id, ("art_analysis_result",))

    def test_mark_failed_stores_structured_error(self):
        self.service.create_job(**job_fields())
        claimed = self.service.claim_next_queued()

        failed = self.service.mark_failed(claimed.id, error_payload())

        self.assertEqual(JobStatus.FAILED, failed.status)
        self.assertEqual("CSV_VALIDATION_FAILED", failed.error.error_code)
        self.assertEqual(("art_raw_dataset",), failed.error.source_artifact_ids)
        self.assertIsNotNone(failed.completed_at)

    def test_mark_failed_requires_error_code_and_user_message(self):
        self.service.create_job(**job_fields())
        claimed = self.service.claim_next_queued()

        with self.assertRaises(JobValidationError):
            self.service.mark_failed(
                claimed.id,
                error_payload(error_code=""),
            )

    def test_cancel_queued_job(self):
        self.service.create_job(**job_fields())

        canceled = self.service.cancel_job("job_valid_analysis")

        self.assertEqual(JobStatus.CANCELED, canceled.status)
        self.assertIsNotNone(canceled.canceled_at)

    def test_list_by_experiment_filters_correctly(self):
        self.service.create_job(**job_fields(id="job_exp_one_a", experiment_id="exp_one", idempotency_key="one-a"))
        self.service.create_job(**job_fields(id="job_exp_one_b", experiment_id="exp_one", idempotency_key="one-b"))
        self.service.create_job(**job_fields(id="job_exp_two", experiment_id="exp_two", idempotency_key="two"))

        jobs = self.service.list_by_experiment("exp_one")

        self.assertEqual(["job_exp_one_a", "job_exp_one_b"], [job.id for job in jobs])

    def test_max_attempts_prevents_repeated_claims(self):
        self.service.create_job(
            **job_fields(
                id="job_exhausted",
                attempt_count=1,
                max_attempts=1,
            )
        )

        claimed = self.service.claim_next_queued()

        self.assertIsNone(claimed)
        self.assertEqual(JobStatus.QUEUED, self.service.get_job("job_exhausted").status)


if __name__ == "__main__":
    unittest.main()
