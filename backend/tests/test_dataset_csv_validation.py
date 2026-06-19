import codecs
import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.datasets import validate_csv_bytes  # noqa: E402


SAMPLES_DIR = PROJECT_ROOT / "samples"


class DatasetCsvValidationTests(unittest.TestCase):
    def validate_sample(self, filename):
        return validate_csv_bytes((SAMPLES_DIR / filename).read_bytes())

    def test_valid_counts_fixture_detects_counts_schema(self):
        result = self.validate_sample("valid_muon_lifetime_counts.csv")

        self.assertTrue(result.is_valid)
        self.assertEqual("valid", result.status)
        self.assertEqual("counts", result.source_format)
        self.assertEqual("utf-8", result.detected_encoding)
        self.assertEqual(",", result.detected_delimiter)
        self.assertEqual(21, result.row_count_raw)
        self.assertEqual([], [issue.to_dict() for issue in result.issues])

        schema = result.to_schema_dict()
        roles = {column["name"]: column.get("mapped_role") for column in schema["columns"]}
        self.assertEqual("time", roles["time_us"])
        self.assertEqual("count", roles["count"])
        self.assertEqual("CSV validation passed.", schema["user_message"])

    def test_valid_events_fixture_detects_events_schema(self):
        result = self.validate_sample("valid_muon_lifetime_events.csv")

        self.assertTrue(result.is_valid)
        self.assertEqual("events", result.source_format)
        self.assertEqual(40, result.row_count_raw)

        schema = result.to_schema_dict()
        event_time = next(column for column in schema["columns"] if column["name"] == "event_time_us")
        self.assertEqual("event_time", event_time["mapped_role"])
        self.assertTrue(event_time["required"])

    def test_boundary_time_ns_counts_fixture_detects_unit(self):
        result = self.validate_sample("boundary_time_ns_counts.csv")

        self.assertTrue(result.is_valid)
        self.assertEqual("counts", result.source_format)
        self.assertEqual(9, result.row_count_raw)

        schema = result.to_schema_dict()
        time_column = next(column for column in schema["columns"] if column["name"] == "time_ns")
        self.assertEqual("time", time_column["mapped_role"])
        self.assertEqual("ns", time_column["unit"])

    def test_missing_required_column_returns_user_readable_error(self):
        result = self.validate_sample("invalid_missing_required_column.csv")

        self.assertFalse(result.is_valid)
        self.assertEqual("invalid", result.status)
        self.assertEqual("unknown", result.source_format)
        self.assertIn("Missing required column", result.user_message())
        self.assertIn("MISSING_REQUIRED_COLUMN", self.issue_codes(result))

    def test_malformed_rows_report_rows_columns_and_actual_values(self):
        result = self.validate_sample("invalid_malformed_rows.csv")

        self.assertFalse(result.is_valid)
        codes = self.issue_codes(result)
        self.assertIn("MALFORMED_NUMERIC_VALUE", codes)
        self.assertIn("INVALID_NUMERIC_VALUE", codes)
        self.assertIn("MISSING_VALUE", codes)

        malformed_count = next(
            issue
            for issue in result.issues
            if issue.code == "MALFORMED_NUMERIC_VALUE" and issue.column == "count"
        )
        self.assertEqual(3, malformed_count.row)
        self.assertEqual("not_a_number", malformed_count.actual)

    def test_semicolon_delimiter_is_detected_as_invalid(self):
        result = validate_csv_bytes(b"time_us;count\n0;10\n1;7\n")

        self.assertFalse(result.is_valid)
        self.assertEqual(";", result.detected_delimiter)
        self.assertIn("INVALID_DELIMITER", self.issue_codes(result))
        self.assertEqual("counts", result.source_format)

    def test_utf8_bom_is_valid_with_warning(self):
        result = validate_csv_bytes(codecs.BOM_UTF8 + b"time_us,count\n0,10\n")

        self.assertTrue(result.is_valid)
        self.assertEqual("valid_with_warnings", result.status)
        self.assertEqual("utf-8-sig", result.detected_encoding)
        self.assertIn("UTF8_BOM_DETECTED", self.issue_codes(result))

    @staticmethod
    def issue_codes(result):
        return {issue.code for issue in result.issues}


if __name__ == "__main__":
    unittest.main()
