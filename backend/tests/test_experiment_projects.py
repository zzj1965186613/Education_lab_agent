import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.auth import (  # noqa: E402
    AuthService,
    InMemoryUserRepository,
    PermissionDeniedError,
    UserRole,
)
from backend.app.experiments import (  # noqa: E402
    ExperimentProjectService,
    ExperimentProjectStateTransitionError,
    ExperimentStatus,
    ExperimentType,
    ExperimentValidationError,
    InMemoryExperimentProjectRepository,
)


class ExperimentProjectServiceTests(unittest.TestCase):
    def setUp(self):
        self.auth = AuthService(InMemoryUserRepository())
        self.owner = self.auth.create_user(
            id="usr_exp_owner",
            email="owner@example.edu",
            name="Owner",
            role=UserRole.INSTRUCTOR,
            password="owner-password",
        )
        self.ta = self.auth.create_user(
            id="usr_exp_ta",
            email="ta@example.edu",
            name="Teaching Assistant",
            role=UserRole.TEACHING_ASSISTANT,
            password="ta-password",
        )
        self.outsider = self.auth.create_user(
            id="usr_exp_outsider",
            email="outsider@example.edu",
            name="Outsider",
            role=UserRole.INSTRUCTOR,
            password="outsider-password",
        )
        self.repository = InMemoryExperimentProjectRepository()
        self.service = ExperimentProjectService(self.repository)

    def create_muon_project(self, **overrides):
        fields = {
            "actor": self.owner,
            "id": "exp_muon_lifetime_001",
            "title": "Muon Lifetime Measurement",
            "input_prompt": "I want to conduct a muon lifetime measurement experiment.",
        }
        fields.update(overrides)
        return self.service.create_project(**fields)

    def test_create_muon_lifetime_project_with_prompt_defaults_to_draft(self):
        project = self.create_muon_project()

        self.assertEqual("exp_muon_lifetime_001", project.id)
        self.assertEqual(self.owner.id, project.owner_id)
        self.assertEqual(ExperimentType.MUON_LIFETIME, project.experiment_type)
        self.assertEqual(ExperimentStatus.DRAFT, project.status)
        self.assertEqual(
            "I want to conduct a muon lifetime measurement experiment.",
            project.input_prompt,
        )
        self.assertEqual(project, self.service.get_project(project.id, actor=self.owner))

    def test_create_requires_muon_lifetime_type_and_nonempty_prompt(self):
        with self.assertRaises(ExperimentValidationError):
            self.create_muon_project(id="exp_blank_prompt", input_prompt="  ")

        with self.assertRaises(ExperimentValidationError):
            self.create_muon_project(
                id="exp_unsupported_type",
                experiment_type="muon_velocity",
            )

    def test_student_role_cannot_create_project(self):
        student = self.auth.create_user(
            id="usr_exp_student",
            email="student@example.edu",
            name="Student",
            role=UserRole.STUDENT,
            password="student-password",
        )

        with self.assertRaises(PermissionDeniedError):
            self.service.create_project(
                actor=student,
                id="exp_student_denied",
                title="Student Project",
                input_prompt="Student prompt",
            )

    def test_list_projects_returns_owner_and_participant_projects_only(self):
        accessible = self.create_muon_project(
            participant_ids=frozenset({self.ta.id}),
        )
        other = self.service.create_project(
            actor=self.outsider,
            id="exp_other_owner",
            title="Other Experiment",
            input_prompt="Other muon lifetime prompt",
        )

        self.assertEqual([accessible.id], [project.id for project in self.service.list_projects(actor=self.owner)])
        self.assertEqual([accessible.id], [project.id for project in self.service.list_projects(actor=self.ta)])
        self.assertEqual([other.id], [project.id for project in self.service.list_projects(actor=self.outsider)])

    def test_list_projects_can_filter_by_status(self):
        draft = self.create_muon_project(id="exp_status_draft")
        archived = self.create_muon_project(id="exp_status_archived")
        self.service.update_status(archived.id, ExperimentStatus.ARCHIVED, actor=self.owner)

        projects = self.service.list_projects(actor=self.owner, status=ExperimentStatus.ARCHIVED)

        self.assertEqual(["exp_status_archived"], [project.id for project in projects])
        self.assertEqual(ExperimentStatus.DRAFT, self.service.get_project(draft.id, actor=self.owner).status)

    def test_get_project_denies_non_participant(self):
        project = self.create_muon_project()

        with self.assertRaises(PermissionDeniedError):
            self.service.get_project(project.id, actor=self.outsider)

    def test_participant_can_update_project_status(self):
        project = self.create_muon_project(
            participant_ids=frozenset({self.ta.id}),
        )

        updated = self.service.update_status(
            project.id,
            ExperimentStatus.GENERATING_DESIGN,
            actor=self.ta,
        )

        self.assertEqual(ExperimentStatus.GENERATING_DESIGN, updated.status)
        self.assertGreaterEqual(updated.updated_at, project.updated_at)

    def test_status_update_rejects_invalid_transition(self):
        project = self.create_muon_project()

        with self.assertRaises(ExperimentProjectStateTransitionError):
            self.service.update_status(project.id, ExperimentStatus.ANALYSIS_READY, actor=self.owner)

        self.assertEqual(
            ExperimentStatus.DRAFT,
            self.service.get_project(project.id, actor=self.owner).status,
        )

    def test_status_update_rejects_same_status(self):
        project = self.create_muon_project()

        with self.assertRaises(ExperimentProjectStateTransitionError):
            self.service.update_status(project.id, ExperimentStatus.DRAFT, actor=self.owner)

    def test_reopen_archived_project_restores_draft_and_preserves_prompt(self):
        project = self.create_muon_project()
        archived = self.service.update_status(project.id, ExperimentStatus.ARCHIVED, actor=self.owner)

        reopened = self.service.reopen_project(project.id, actor=self.owner)

        self.assertEqual(ExperimentStatus.DRAFT, reopened.status)
        self.assertEqual(project.input_prompt, reopened.input_prompt)
        self.assertGreaterEqual(reopened.updated_at, archived.updated_at)

    def test_reopen_failed_project_restores_draft(self):
        project = self.create_muon_project()
        self.service.update_status(project.id, ExperimentStatus.FAILED, actor=self.owner)

        reopened = self.service.reopen_project(project.id, actor=self.owner)

        self.assertEqual(ExperimentStatus.DRAFT, reopened.status)

    def test_reopen_requires_archived_or_failed_status(self):
        project = self.create_muon_project()

        with self.assertRaises(ExperimentProjectStateTransitionError):
            self.service.reopen_project(project.id, actor=self.owner)


if __name__ == "__main__":
    unittest.main()

