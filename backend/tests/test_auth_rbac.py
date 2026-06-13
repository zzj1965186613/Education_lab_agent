import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.auth import (  # noqa: E402
    AuthService,
    DuplicateUserEmailError,
    InMemoryUserRepository,
    Operation,
    PermissionDeniedError,
    PermissionService,
    ProjectAccessContext,
    ResourceType,
    SystemExecutionContext,
    UserRole,
    hash_password,
    verify_password,
)


def build_auth_service():
    return AuthService(InMemoryUserRepository())


class AuthServiceTests(unittest.TestCase):
    def setUp(self):
        self.auth = build_auth_service()

    def test_password_hash_is_not_plaintext(self):
        password = "correct-horse-battery-staple"

        user = self.auth.create_user(
            id="usr_instructor_001",
            email="Instructor@Example.edu",
            name="Instructor",
            role=UserRole.INSTRUCTOR,
            password=password,
        )

        self.assertNotEqual(password, user.password_hash)
        self.assertTrue(user.password_hash.startswith("pbkdf2_sha256$"))
        self.assertTrue(verify_password(password, user.password_hash))
        self.assertEqual("instructor@example.edu", user.email)

    def test_valid_password_authentication_succeeds(self):
        user = self.auth.create_user(
            id="usr_ta_001",
            email="ta@example.edu",
            name="Teaching Assistant",
            role=UserRole.TEACHING_ASSISTANT,
            password="valid-password",
        )

        authenticated = self.auth.authenticate_with_password("TA@example.edu", "valid-password")

        self.assertEqual(user, authenticated)

    def test_invalid_password_authentication_fails(self):
        self.auth.create_user(
            id="usr_ta_002",
            email="ta2@example.edu",
            name="Teaching Assistant",
            role=UserRole.TEACHING_ASSISTANT,
            password="valid-password",
        )

        self.assertIsNone(self.auth.authenticate_with_password("ta2@example.edu", "wrong-password"))
        self.assertIsNone(self.auth.authenticate_with_password("missing@example.edu", "valid-password"))

    def test_malformed_password_hash_fails_closed(self):
        self.assertFalse(verify_password("password", "not-a-valid-hash"))
        self.assertFalse(verify_password("password", "pbkdf2_sha256$0$bad-base64$bad-base64"))
        self.assertFalse(verify_password("wrong-password", hash_password("password")))

    def test_duplicate_email_is_rejected(self):
        self.auth.create_user(
            id="usr_duplicate_a",
            email="duplicate@example.edu",
            name="First",
            role=UserRole.INSTRUCTOR,
            password="password-a",
        )

        with self.assertRaises(DuplicateUserEmailError):
            self.auth.create_user(
                id="usr_duplicate_b",
                email="DUPLICATE@example.edu",
                name="Second",
                role=UserRole.TEACHING_ASSISTANT,
                password="password-b",
            )


class PermissionServiceTests(unittest.TestCase):
    def setUp(self):
        self.auth = build_auth_service()
        self.permissions = PermissionService()
        self.instructor = self.auth.create_user(
            id="usr_owner_001",
            email="owner@example.edu",
            name="Owner",
            role=UserRole.INSTRUCTOR,
            password="owner-password",
        )
        self.ta = self.auth.create_user(
            id="usr_ta_003",
            email="assistant@example.edu",
            name="Assistant",
            role=UserRole.TEACHING_ASSISTANT,
            password="assistant-password",
        )
        self.outsider = self.auth.create_user(
            id="usr_outsider_001",
            email="outsider@example.edu",
            name="Outsider",
            role=UserRole.INSTRUCTOR,
            password="outsider-password",
        )

    def test_instructor_owner_permission_works(self):
        context = ProjectAccessContext(
            experiment_id="exp_muon_001",
            owner_id=self.instructor.id,
        )

        self.assertTrue(self.permissions.can_access_experiment(self.instructor, context))
        self.assertTrue(
            self.permissions.can_perform(
                ResourceType.EXPERIMENT,
                Operation.GENERATE_DESIGN,
                self.instructor,
                context,
            )
        )
        self.assertTrue(
            self.permissions.can_perform(
                ResourceType.EXPERIMENT,
                Operation.DELETE_ARCHIVE,
                self.instructor,
                context,
            )
        )

    def test_teaching_assistant_participant_permission_works(self):
        context = ProjectAccessContext(
            experiment_id="exp_muon_001",
            owner_id=self.instructor.id,
            participant_ids=frozenset({self.ta.id}),
        )

        self.assertTrue(self.permissions.can_access_experiment(self.ta, context))
        self.assertTrue(
            self.permissions.can_perform(
                ResourceType.DATASET,
                Operation.UPLOAD,
                self.ta,
                context,
            )
        )
        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.EXPERIMENT,
                Operation.DELETE_ARCHIVE,
                self.ta,
                context,
            )
        )

    def test_non_participant_access_is_denied(self):
        context = ProjectAccessContext(
            experiment_id="exp_muon_001",
            owner_id=self.instructor.id,
            participant_ids=frozenset({self.ta.id}),
        )

        self.assertFalse(self.permissions.can_access_experiment(self.outsider, context))
        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.DATASET,
                Operation.READ,
                self.outsider,
                context,
            )
        )

        with self.assertRaises(PermissionDeniedError) as caught:
            self.permissions.require_permission(
                ResourceType.DATASET,
                Operation.READ,
                self.outsider,
                context,
            )

        self.assertEqual("FORBIDDEN", caught.exception.error_code)
        self.assertEqual("dataset", caught.exception.to_error_details()["resource"])

    def test_deferred_student_write_and_generate_permissions_are_denied(self):
        student = self.auth.create_user(
            id="usr_student_001",
            email="student@example.edu",
            name="Student",
            role=UserRole.STUDENT,
            password="student-password",
        )
        context = ProjectAccessContext(
            experiment_id="exp_muon_001",
            owner_id=student.id,
        )

        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.EXPERIMENT,
                Operation.CREATE,
                student,
                None,
            )
        )
        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.EXPERIMENT,
                Operation.GENERATE_DESIGN,
                student,
                context,
            )
        )

    def test_reserved_roles_are_denied(self):
        administrator = self.auth.create_user(
            id="usr_admin_001",
            email="admin@example.edu",
            name="Administrator",
            role=UserRole.SYSTEM_ADMINISTRATOR,
            password="admin-password",
        )

        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.KNOWLEDGE_DOCUMENT,
                Operation.READ,
                administrator,
                None,
            )
        )

    def test_artifact_download_requires_project_access_and_available_status(self):
        owner_context = ProjectAccessContext(
            experiment_id="exp_muon_001",
            owner_id=self.instructor.id,
            artifact_status="available",
        )
        pending_context = ProjectAccessContext(
            experiment_id="exp_muon_001",
            owner_id=self.instructor.id,
            artifact_status="pending",
        )

        self.assertTrue(
            self.permissions.can_perform(
                ResourceType.GENERATED_ARTIFACT,
                Operation.DOWNLOAD,
                self.instructor,
                owner_context,
            )
        )
        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.GENERATED_ARTIFACT,
                Operation.DOWNLOAD,
                self.outsider,
                owner_context,
            )
        )
        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.GENERATED_ARTIFACT,
                Operation.DOWNLOAD,
                self.instructor,
                pending_context,
            )
        )

    def test_system_context_is_narrow_and_explicit(self):
        system_context = SystemExecutionContext(
            job_id="job_authorized_001",
            experiment_id="exp_muon_001",
            requested_by=self.instructor.id,
            allowed_resource_operations=frozenset(
                {
                    (ResourceType.JOB, Operation.UPDATE),
                    (ResourceType.GENERATED_ARTIFACT, Operation.CREATE),
                }
            ),
        )

        self.assertTrue(
            self.permissions.can_perform(
                ResourceType.JOB,
                Operation.UPDATE,
                None,
                system_context,
            )
        )
        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.GENERATED_ARTIFACT,
                Operation.DOWNLOAD,
                None,
                system_context,
            )
        )
        self.assertFalse(
            self.permissions.can_perform(
                ResourceType.JOB,
                Operation.UPDATE,
                self.instructor,
                system_context,
            )
        )

    def test_system_context_requires_allowed_operations(self):
        with self.assertRaises(ValueError):
            SystemExecutionContext(
                job_id="job_authorized_002",
                experiment_id="exp_muon_001",
                requested_by=self.instructor.id,
                allowed_resource_operations=frozenset(),
            )


if __name__ == "__main__":
    unittest.main()
