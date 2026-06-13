import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.audit import (  # noqa: E402
    AuditAction,
    AuditEvent,
    AuditEventConflictError,
    AuditEventValidationError,
    AuditLogService,
    AuditTargetType,
    InMemoryAuditLogRepository,
)


REQUIRED_ACTIONS = {
    "auth.login_succeeded",
    "auth.login_failed",
    "experiment.created",
    "experiment.updated",
    "dataset.uploaded",
    "dataset.validation_failed",
    "job.created",
    "job.canceled",
    "job.succeeded",
    "job.failed",
    "artifact.created",
    "artifact.downloaded",
    "permission.denied",
    "report.generated",
    "ppt.generated",
}

REQUIRED_TARGET_TYPES = {
    "user",
    "experiment",
    "dataset",
    "job",
    "analysis_job",
    "generated_artifact",
    "report",
    "knowledge_document",
    "system",
}


def event_fields(**overrides):
    fields = {
        "id": "aud_event_001",
        "actor_id": "usr_instructor_001",
        "action": AuditAction.DATASET_UPLOADED,
        "target_type": AuditTargetType.DATASET,
        "target_id": "ds_muon_001",
        "experiment_id": "exp_muon_001",
        "dataset_id": "ds_muon_001",
        "job_id": None,
        "artifact_id": None,
        "request_id": "req_001",
        "metadata": {"filename": "raw.csv"},
    }
    fields.update(overrides)
    return fields


class AuditEventModelTests(unittest.TestCase):
    def test_required_enum_values_exist(self):
        self.assertEqual(REQUIRED_ACTIONS, {action.value for action in AuditAction})
        self.assertEqual(REQUIRED_TARGET_TYPES, {target_type.value for target_type in AuditTargetType})

    def test_create_valid_event(self):
        event = AuditEvent(**event_fields())

        self.assertEqual("aud_event_001", event.id)
        self.assertEqual(AuditAction.DATASET_UPLOADED, event.action)
        self.assertEqual(AuditTargetType.DATASET, event.target_type)
        self.assertEqual({"filename": "raw.csv"}, event.metadata)

    def test_reject_unknown_action(self):
        with self.assertRaises(AuditEventValidationError) as caught:
            AuditEvent(**event_fields(action="unknown.action"))

        self.assertIn("unknown.action", str(caught.exception))

    def test_reject_unknown_target_type(self):
        with self.assertRaises(AuditEventValidationError) as caught:
            AuditEvent(**event_fields(target_type="unknown_target"))

        self.assertIn("unknown_target", str(caught.exception))

    def test_reject_missing_target_id_for_non_system_target(self):
        with self.assertRaises(AuditEventValidationError):
            AuditEvent(**event_fields(target_id=None))

    def test_allow_system_level_event_without_target_id(self):
        event = AuditEvent(
            **event_fields(
                id="aud_system_001",
                action=AuditAction.AUTH_LOGIN_FAILED,
                target_type=AuditTargetType.SYSTEM,
                target_id=None,
                actor_id=None,
                metadata={"email": "unknown@example.edu"},
            )
        )

        self.assertIsNone(event.target_id)
        self.assertEqual(AuditTargetType.SYSTEM, event.target_type)

    def test_reject_secret_metadata_keys(self):
        secret_metadata_cases = [
            {"password": "plain"},
            {"password_hash": "hash"},
            {"token": "token"},
            {"access_token": "token"},
            {"refresh_token": "token"},
            {"secret": "secret"},
            {"api_key": "key"},
            {"nested": {"private_key": "key"}},
            {"items": [{"session-token": "token"}]},
        ]

        for index, metadata in enumerate(secret_metadata_cases):
            with self.subTest(metadata=metadata):
                with self.assertRaises(AuditEventValidationError):
                    AuditEvent(**event_fields(id=f"aud_secret_{index}", metadata=metadata))

    def test_metadata_must_be_dict(self):
        with self.assertRaises(AuditEventValidationError):
            AuditEvent(**event_fields(metadata=[("filename", "raw.csv")]))

    def test_to_dict_round_trip(self):
        event = AuditEvent(**event_fields(metadata={"nested": {"value": 1}}))
        payload = event.to_dict()

        recreated = AuditEvent(**payload)

        self.assertEqual(event, recreated)


class AuditLogRepositoryAndServiceTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryAuditLogRepository()
        self.service = AuditLogService(self.repository)

    def test_repository_rejects_duplicate_event_id(self):
        event = AuditEvent(**event_fields())
        self.repository.add(event)

        with self.assertRaises(AuditEventConflictError):
            self.repository.add(event)

    def test_list_by_actor_works_in_insertion_order(self):
        self.service.record_event(**event_fields(id="aud_actor_001", actor_id="usr_a"))
        self.service.record_event(**event_fields(id="aud_actor_002", actor_id="usr_b"))
        self.service.record_event(**event_fields(id="aud_actor_003", actor_id="usr_a"))

        events = self.service.list_by_actor("usr_a")

        self.assertEqual(["aud_actor_001", "aud_actor_003"], [event.id for event in events])

    def test_list_by_target_works(self):
        self.service.record_event(**event_fields(id="aud_target_001", target_id="ds_one"))
        self.service.record_event(**event_fields(id="aud_target_002", target_id="ds_two"))
        self.service.record_event(**event_fields(id="aud_target_003", target_id="ds_one"))

        events = self.service.list_by_target(AuditTargetType.DATASET, "ds_one")

        self.assertEqual(["aud_target_001", "aud_target_003"], [event.id for event in events])

    def test_list_by_experiment_works(self):
        self.service.record_event(**event_fields(id="aud_exp_001", experiment_id="exp_one"))
        self.service.record_event(**event_fields(id="aud_exp_002", experiment_id="exp_two"))
        self.service.record_event(**event_fields(id="aud_exp_003", experiment_id="exp_one"))

        events = self.service.list_by_experiment("exp_one")

        self.assertEqual(["aud_exp_001", "aud_exp_003"], [event.id for event in events])

    def test_get_event_returns_recorded_event(self):
        event = self.service.record_event(**event_fields(id="aud_get_001"))

        self.assertEqual(event, self.service.get_event("aud_get_001"))

    def test_permission_denied_helper_records_expected_action_and_metadata(self):
        event = self.service.record_permission_denied(
            actor_id="usr_outsider_001",
            resource="dataset",
            operation="read",
            target_type=AuditTargetType.DATASET,
            target_id="ds_muon_001",
            experiment_id="exp_muon_001",
            request_id="req_denied_001",
            reason="not a project participant",
        )

        self.assertEqual(AuditAction.PERMISSION_DENIED, event.action)
        self.assertEqual("usr_outsider_001", event.actor_id)
        self.assertEqual("dataset", event.metadata["resource"])
        self.assertEqual("read", event.metadata["operation"])
        self.assertEqual("not a project participant", event.metadata["reason"])

    def test_job_event_helper_records_expected_job_id(self):
        event = self.service.record_job_event(
            action=AuditAction.JOB_FAILED,
            job_id="job_analysis_001",
            actor_id="usr_instructor_001",
            experiment_id="exp_muon_001",
            dataset_id="ds_muon_001",
            request_id="req_job_001",
            metadata={"error_code": "CSV_VALIDATION_FAILED"},
        )

        self.assertEqual(AuditAction.JOB_FAILED, event.action)
        self.assertEqual(AuditTargetType.JOB, event.target_type)
        self.assertEqual("job_analysis_001", event.target_id)
        self.assertEqual("job_analysis_001", event.job_id)
        self.assertEqual("exp_muon_001", event.experiment_id)

    def test_artifact_download_helper_records_expected_artifact_id(self):
        event = self.service.record_artifact_download(
            artifact_id="art_report_pdf_001",
            actor_id="usr_instructor_001",
            experiment_id="exp_muon_001",
            dataset_id="ds_muon_001",
            job_id="job_report_001",
            request_id="req_download_001",
            metadata={"delivery": "file"},
        )

        self.assertEqual(AuditAction.ARTIFACT_DOWNLOADED, event.action)
        self.assertEqual(AuditTargetType.GENERATED_ARTIFACT, event.target_type)
        self.assertEqual("art_report_pdf_001", event.target_id)
        self.assertEqual("art_report_pdf_001", event.artifact_id)
        self.assertEqual("file", event.metadata["delivery"])

    def test_service_rejects_secret_metadata_keys(self):
        with self.assertRaises(AuditEventValidationError):
            self.service.record_event(
                action=AuditAction.AUTH_LOGIN_FAILED,
                target_type=AuditTargetType.SYSTEM,
                target_id=None,
                actor_id=None,
                request_id="req_secret_001",
                metadata={"access_token": "should-not-log"},
            )


if __name__ == "__main__":
    unittest.main()
