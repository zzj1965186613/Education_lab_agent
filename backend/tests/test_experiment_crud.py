import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.experiments import (  # noqa: E402
    ExperimentService,
    ExperimentStateTransitionError,
    ExperimentStatus,
    ExperimentType,
    ExperimentValidationError,
    InMemoryExperimentRepository,
)


def experiment_fields(**overrides):
    fields = {
        "id": "exp_muon_001",
        "owner_id": "usr_instructor_001",
        "title": "Muon lifetime lab",
        "experiment_type": ExperimentType.MUON_LIFETIME,
        "input_prompt": "Design a muon lifetime experiment for an undergraduate lab.",
    }
    fields.update(overrides)
    return fields


class ExperimentCrudTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryExperimentRepository()
        self.service = ExperimentService(self.repository)

    def test_create_experiment_defaults_to_draft(self):
        experiment = self.service.create(**experiment_fields())

        self.assertEqual("exp_muon_001", experiment.id)
        self.assertEqual("usr_instructor_001", experiment.owner_id)
        self.assertEqual(ExperimentType.MUON_LIFETIME, experiment.experiment_type)
        self.assertEqual(ExperimentStatus.DRAFT, experiment.status)
        self.assertIsNotNone(experiment.created_at)
        self.assertIsNotNone(experiment.updated_at)

    def test_create_rejects_invalid_experiment_id(self):
        with self.assertRaises(ExperimentValidationError):
            self.service.create(**experiment_fields(id="muon_001"))

    def test_get_experiment(self):
        created = self.service.create(**experiment_fields())

        loaded = self.service.get("exp_muon_001")

        self.assertEqual(created, loaded)

    def test_list_by_owner_filters_and_preserves_insert_order(self):
        self.service.create(**experiment_fields(id="exp_owner_one_a", owner_id="usr_owner_one"))
        self.service.create(**experiment_fields(id="exp_owner_one_b", owner_id="usr_owner_one"))
        self.service.create(**experiment_fields(id="exp_owner_two", owner_id="usr_owner_two"))

        experiments = self.service.list_by_owner("usr_owner_one")

        self.assertEqual(["exp_owner_one_a", "exp_owner_one_b"], [experiment.id for experiment in experiments])

    def test_status_transitions_follow_project_lifecycle(self):
        experiment = self.service.create(**experiment_fields())
        original_updated_at = experiment.updated_at

        for status in (
            ExperimentStatus.GENERATING_DESIGN,
            ExperimentStatus.DESIGN_READY,
            ExperimentStatus.DATASET_UPLOADED,
            ExperimentStatus.ANALYSIS_RUNNING,
            ExperimentStatus.ANALYSIS_READY,
            ExperimentStatus.REPORT_READY,
            ExperimentStatus.PPT_READY,
        ):
            experiment = self.service.update_status("exp_muon_001", status)
            self.assertEqual(status, experiment.status)

        self.assertGreaterEqual(experiment.updated_at, original_updated_at)

    def test_invalid_status_transition_is_rejected(self):
        self.service.create(**experiment_fields())

        with self.assertRaises(ExperimentStateTransitionError):
            self.service.update_status("exp_muon_001", ExperimentStatus.ANALYSIS_READY)

    def test_failed_experiments_are_terminal(self):
        self.service.create(**experiment_fields())
        failed = self.service.update_status("exp_muon_001", ExperimentStatus.FAILED)

        self.assertEqual(ExperimentStatus.FAILED, failed.status)
        with self.assertRaises(ExperimentStateTransitionError):
            self.service.update_status("exp_muon_001", ExperimentStatus.ARCHIVED)

    def test_reopen_from_archived(self):
        self.service.create(**experiment_fields())
        archived = self.service.update_status("exp_muon_001", ExperimentStatus.ARCHIVED)

        reopened = self.service.reopen("exp_muon_001")

        self.assertEqual(ExperimentStatus.ARCHIVED, archived.status)
        self.assertEqual(ExperimentStatus.DRAFT, reopened.status)
        self.assertGreaterEqual(reopened.updated_at, archived.updated_at)

    def test_reopen_requires_archived_status(self):
        self.service.create(**experiment_fields())

        with self.assertRaises(ExperimentStateTransitionError):
            self.service.reopen("exp_muon_001")


if __name__ == "__main__":
    unittest.main()
