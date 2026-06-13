import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.api.v1.health import build_health_payload  # noqa: E402
from backend.app.core.config import AppConfig, load_config  # noqa: E402
from backend.app.core.errors import build_error_response  # noqa: E402
from backend.app.main import FASTAPI_AVAILABLE, create_app  # noqa: E402


class BackendShellTests(unittest.TestCase):
    def test_configuration_defaults(self):
        config = load_config({})

        self.assertEqual("educational-lab-agent-backend", config.service_name)
        self.assertEqual("0.1.0", config.version)
        self.assertEqual("local", config.environment)
        self.assertEqual("/api/v1", config.api_v1_prefix)

    def test_configuration_uses_environment_overrides(self):
        config = load_config(
            {
                "ELA_SERVICE_NAME": "lab-agent-api",
                "ELA_SERVICE_VERSION": "1.2.3",
                "ELA_ENVIRONMENT": "test",
                "ELA_API_V1_PREFIX": "api/v1",
            }
        )

        self.assertEqual("lab-agent-api", config.service_name)
        self.assertEqual("1.2.3", config.version)
        self.assertEqual("test", config.environment)
        self.assertEqual("/api/v1", config.api_v1_prefix)

    def test_health_payload_builder(self):
        payload = build_health_payload(
            AppConfig(
                service_name="lab-backend",
                version="9.9.9",
                environment="test",
                api_v1_prefix="/api/v1",
            )
        )

        self.assertEqual(
            {
                "status": "ok",
                "service": "lab-backend",
                "version": "9.9.9",
                "environment": "test",
            },
            payload,
        )

    def test_error_response_builder(self):
        response = build_error_response(
            code="VALIDATION_ERROR",
            user_message="The request could not be processed.",
            developer_message="Field 'title' is required.",
            request_id="req_test",
            details={"field": "title"},
        )

        self.assertEqual("VALIDATION_ERROR", response["error"]["code"])
        self.assertEqual("VALIDATION_ERROR", response["error"]["error_code"])
        self.assertEqual("The request could not be processed.", response["error"]["user_message"])
        self.assertEqual("Field 'title' is required.", response["error"]["developer_message"])
        self.assertEqual("req_test", response["request_id"])
        self.assertEqual({"field": "title"}, response["details"])

    def test_create_app_is_optional_import_safe(self):
        app = create_app(load_config({}))

        if FASTAPI_AVAILABLE:
            self.assertIsNotNone(app)
        else:
            self.assertIsNone(app)

    def test_fastapi_health_route_when_available(self):
        if not FASTAPI_AVAILABLE:
            self.skipTest("FastAPI is not installed in this environment.")

        try:
            from fastapi.testclient import TestClient
        except Exception as exc:  # pragma: no cover - depends on optional deps.
            self.skipTest(f"FastAPI TestClient is unavailable: {exc}")

        config = AppConfig(environment="test")
        client = TestClient(create_app(config))
        response = client.get("/api/v1/health")

        self.assertEqual(200, response.status_code)
        self.assertEqual(
            {
                "status": "ok",
                "service": "educational-lab-agent-backend",
                "version": "0.1.0",
                "environment": "test",
            },
            response.json(),
        )


if __name__ == "__main__":
    unittest.main()

