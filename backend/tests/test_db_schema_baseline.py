import re
import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.artifacts.types import ArtifactStatus, ArtifactType  # noqa: E402
from backend.app.audit.types import AuditAction, AuditTargetType  # noqa: E402
from backend.app.db.constraints import USER_ROLES  # noqa: E402
from backend.app.db.schema import INITIAL_MIGRATION, REQUIRED_COLUMNS, REQUIRED_TABLES  # noqa: E402
from backend.app.jobs.types import JobStatus, JobType  # noqa: E402


def load_sql() -> str:
    return INITIAL_MIGRATION.read_text(encoding="utf-8")


def table_block(sql: str, table_name: str) -> str:
    pattern = re.compile(
        rf"CREATE TABLE IF NOT EXISTS {re.escape(table_name)} \((.*?)\n\);",
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(sql)
    if match is None:
        raise AssertionError(f"Missing table block: {table_name}")
    return match.group(1)


class DatabaseSchemaBaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = load_sql()

    def test_initial_migration_exists(self):
        self.assertTrue(INITIAL_MIGRATION.exists())
        self.assertIn("001_initial_schema.sql", INITIAL_MIGRATION.name)

    def test_required_tables_exist(self):
        for table_name in REQUIRED_TABLES:
            with self.subTest(table=table_name):
                self.assertRegex(
                    self.sql,
                    rf"CREATE TABLE IF NOT EXISTS {re.escape(table_name)}\b",
                )

    def test_required_columns_exist(self):
        for table_name, columns in REQUIRED_COLUMNS.items():
            block = table_block(self.sql, table_name)
            for column in columns:
                with self.subTest(table=table_name, column=column):
                    self.assertRegex(block, rf"\b{re.escape(column)}\b")

    def test_primary_keys_exist_for_required_tables(self):
        for table_name in REQUIRED_TABLES:
            with self.subTest(table=table_name):
                self.assertIn("PRIMARY KEY", table_block(self.sql, table_name))

    def test_foreign_keys_cover_core_relationships(self):
        expected_relationships = (
            "owner_id TEXT NOT NULL REFERENCES users(id)",
            "experiment_id TEXT NOT NULL REFERENCES experiments(id)",
            "uploader_id TEXT NOT NULL REFERENCES users(id)",
            "dataset_id TEXT REFERENCES datasets(id)",
            "job_id TEXT NOT NULL UNIQUE REFERENCES jobs(id)",
            "content_artifact_id TEXT REFERENCES generated_artifacts(id)",
            "document_id TEXT NOT NULL REFERENCES knowledge_documents(id)",
            "actor_id TEXT REFERENCES users(id)",
        )
        for relationship in expected_relationships:
            with self.subTest(relationship=relationship):
                self.assertIn(relationship, self.sql)

    def test_artifact_enum_values_match_domain_types(self):
        block = table_block(self.sql, "generated_artifacts")
        for artifact_type in ArtifactType:
            with self.subTest(artifact_type=artifact_type.value):
                self.assertIn(f"'{artifact_type.value}'", block)

        for status in ArtifactStatus:
            with self.subTest(status=status.value):
                self.assertIn(f"'{status.value}'", block)

    def test_job_enum_values_match_domain_types(self):
        block = table_block(self.sql, "jobs")
        for job_type in JobType:
            with self.subTest(job_type=job_type.value):
                self.assertIn(f"'{job_type.value}'", block)

        for status in JobStatus:
            with self.subTest(status=status.value):
                self.assertIn(f"'{status.value}'", block)

    def test_user_role_constraint_matches_rbac_roles(self):
        block = table_block(self.sql, "users")
        for role in USER_ROLES:
            with self.subTest(role=role):
                self.assertIn(f"'{role}'", block)

    def test_audit_enum_values_match_domain_types(self):
        block = table_block(self.sql, "audit_logs")
        for action in AuditAction:
            with self.subTest(action=action.value):
                self.assertIn(f"'{action.value}'", block)

        for target_type in AuditTargetType:
            with self.subTest(target_type=target_type.value):
                self.assertIn(f"'{target_type.value}'", block)

        self.assertIn("audit_logs_target_id_required_check", block)
        self.assertIn("target_type = 'system' OR target_id IS NOT NULL", block)

    def test_checksum_and_storage_uri_constraints_exist(self):
        artifact_block = table_block(self.sql, "generated_artifacts")

        self.assertIn("generated_artifacts_checksum_sha256_check", artifact_block)
        self.assertIn("^[0-9A-Fa-f]{64}$", artifact_block)
        self.assertIn("generated_artifacts_storage_uri_relative_check", artifact_block)
        self.assertIn("storage_uri !~ '^[A-Za-z]:'", artifact_block)
        self.assertIn("storage_uri !~ '^/'", artifact_block)
        self.assertIn("storage_uri !~ '\\\\'", artifact_block)
        self.assertIn("storage_uri !~ '(^|/)\\\\.\\\\.(/|$)'", artifact_block)

    def test_json_schema_version_constraint_exists_for_json_artifacts(self):
        artifact_block = table_block(self.sql, "generated_artifacts")

        self.assertIn("generated_artifacts_json_schema_version_check", artifact_block)
        self.assertIn("schema_version IS NOT NULL", artifact_block)
        self.assertIn("'analysis_result_json'", artifact_block)
        self.assertIn("'report_content_json'", artifact_block)

    def test_job_idempotency_and_attempt_constraints_exist(self):
        jobs_block = table_block(self.sql, "jobs")

        self.assertIn("jobs_attempts_check", jobs_block)
        self.assertIn("attempt_count <= max_attempts", jobs_block)
        self.assertIn("jobs_idempotency_scope_idx", self.sql)
        self.assertIn("WHERE idempotency_key IS NOT NULL", self.sql)

    def test_pgvector_extension_and_embedding_column_are_declared(self):
        self.assertIn("CREATE EXTENSION IF NOT EXISTS vector", self.sql)
        self.assertIn("embedding vector(1536)", table_block(self.sql, "knowledge_chunks"))

    def test_forbidden_sql_patterns_absent(self):
        forbidden_patterns = (
            r"\bCREATE\s+DATABASE\b",
            r"\bDROP\s+TABLE\b",
            r"\bALTER\s+SYSTEM\b",
            r"\bCOPY\s+.*\bFROM\b",
            r"E:\\",
            r"C:\\",
        )
        for pattern in forbidden_patterns:
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, self.sql, re.IGNORECASE))


if __name__ == "__main__":
    unittest.main()
