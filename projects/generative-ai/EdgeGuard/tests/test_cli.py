import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
MAIN = PROJECT / "main.py"
BASELINE = PROJECT / "examples" / "baseline.csv"
FLOWS = PROJECT / "examples" / "flows.csv"


class EdgeGuardCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.model = self.directory / "model.joblib"
        self.output = self.directory / "scored.csv"

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(MAIN), *map(str, args)],
            text=True,
            capture_output=True,
            check=False,
        )

    def train(self):
        result = self.run_cli("train", "--input", BASELINE, "--model", self.model)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_train_and_score_preserves_rows_and_flags_outlier(self):
        self.train()
        result = self.run_cli(
            "score", "--input", FLOWS, "--model", self.model, "--output", self.output
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.output.open(newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual([row["flow_id"] for row in rows], [
            "flow-01", "flow-02", "flow-03", "flow-04"
        ])
        self.assertEqual(rows[-1]["is_anomaly"], "1")
        self.assertGreater(float(rows[-1]["anomaly_score"]), 0)
        self.assertIn("Scored 4 flows", result.stdout)

    def test_invalid_flows_fail_without_creating_model(self):
        invalid = self.directory / "invalid.csv"
        invalid.write_text("duration_seconds,total_bytes,packet_count\n1,NaN,3\n")
        result = self.run_cli("train", "--input", invalid, "--model", self.model)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("finite and nonnegative", result.stderr)
        self.assertFalse(self.model.exists())

    def test_missing_columns_and_short_training_data_fail(self):
        invalid = self.directory / "invalid.csv"
        invalid.write_text("duration_seconds,total_bytes\n1,2\n")
        result = self.run_cli("train", "--input", invalid, "--model", self.model)
        self.assertIn("missing required columns: packet_count", result.stderr)
        invalid.write_text("duration_seconds,total_bytes,packet_count\n1,2,3\n")
        result = self.run_cli("train", "--input", invalid, "--model", self.model)
        self.assertIn("at least 10", result.stderr)
        self.assertFalse(self.model.exists())

    def test_existing_files_are_not_overwritten(self):
        self.train()
        original_model = self.model.read_bytes()
        result = self.run_cli("train", "--input", BASELINE, "--model", self.model)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.model.read_bytes(), original_model)
        self.output.write_text("keep this")
        result = self.run_cli(
            "score", "--input", FLOWS, "--model", self.model, "--output", self.output
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_text(), "keep this")

    def test_invalid_contamination_is_rejected(self):
        result = self.run_cli(
            "train", "--input", BASELINE, "--model", self.model, "--contamination", "0"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("contamination", result.stderr)
        self.assertFalse(self.model.exists())


if __name__ == "__main__":
    unittest.main()
