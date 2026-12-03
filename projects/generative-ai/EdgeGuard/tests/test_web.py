import csv
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from sklearn.model_selection import train_test_split

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from main import read_flows, train_model
from web import app, models, models_lock

HEADERS = {"X-EdgeGuard": "1"}


class EdgeGuardWebTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        with models_lock:
            models.clear()

    def upload(self, name):
        return (io.BytesIO((PROJECT / "examples" / name).read_bytes()), name)

    def train(self):
        return self.client.post(
            "/api/train",
            data={"file": self.upload("baseline.csv"), "contamination": "0.05"},
            headers=HEADERS,
        )

    def test_demo_data_trains_and_flags_injected_patterns(self):
        response = self.client.post("/api/demo", headers=HEADERS)
        self.assertEqual(response.status_code, 200)
        demo = response.json
        self.assertEqual(self.client.post("/api/demo", headers=HEADERS).json, demo)
        baseline_rows = list(csv.DictReader(io.StringIO(demo["baseline"])))
        flow_rows = list(csv.DictReader(io.StringIO(demo["flows"])))
        self.assertEqual(len(baseline_rows), 80)
        expected = [row for row in flow_rows if row["simulated_pattern"]]
        self.assertEqual(len(expected), 3)
        trained = self.client.post(
            "/api/train",
            data={"file": (io.BytesIO(demo["baseline"].encode()), "baseline.csv")},
            headers=HEADERS,
        )
        self.assertEqual(trained.status_code, 200)
        scored = self.client.post(
            "/api/score",
            data={
                "file": (io.BytesIO(demo["flows"].encode()), "flows.csv"),
                "model_id": trained.json["model_id"],
            },
            headers=HEADERS,
        )
        self.assertEqual(scored.status_code, 200)
        results = list(csv.DictReader(io.StringIO(scored.json["csv"])))
        self.assertEqual(len(results), 15)
        self.assertTrue(all(row["is_anomaly"] == "1" for row in results if row["simulated_pattern"]))

    def test_train_score_and_csv_download_data(self):
        trained = self.train()
        self.assertEqual(trained.status_code, 200)
        self.assertEqual(trained.json["flow_count"], 20)
        report = trained.json["report"]
        self.assertEqual(report["family"], "Isolation Forest")
        self.assertEqual(report["columns"], ["duration_seconds", "total_bytes", "packet_count"])
        self.assertEqual(report["tensor_shape"], [16, 3])
        self.assertEqual(report["split"], {"training": 16, "validation": 4})
        self.assertEqual([stage["id"] for stage in report["stages"]],
                         ["ingest", "tensor", "init", "fit", "calibrate", "validate", "ready"])
        for stage in report["stages"]:
            self.assertTrue(all(stage["lesson"][key] for key in ("what", "why", "observe")))
        self.assertIn("16 training rows and 4 validation rows", report["stages"][0]["lesson"]["observe"])
        self.assertIn("not accuracy", report["stages"][5]["lesson"]["observe"])
        points = report["trace"]["points"]
        self.assertEqual(points[-1]["step"], 100)
        self.assertEqual(points[-1]["value"], 0)
        self.assertGreater(points[0]["value"], points[-1]["value"])
        self.assertEqual(sum(report["scores"]["counts"]), 16)
        self.assertEqual(report["scores"]["threshold"], 0)
        response = self.client.post(
            "/api/score",
            data={"file": self.upload("flows.csv"), "model_id": trained.json["model_id"]},
            headers=HEADERS,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.json["total"], response.json["flagged"]), (4, 1))
        self.assertEqual(response.json["preview"][0]["row"]["flow_id"], "flow-04")
        rows = list(csv.DictReader(io.StringIO(response.json["csv"])))
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[-1]["is_anomaly"], "1")
        self.assertEqual(rows[0]["flow_id"], "flow-01")

    def test_training_with_constant_flows_still_returns_report(self):
        baseline = b"duration_seconds,total_bytes,packet_count\n" + b"1,100,2\n" * 13
        response = self.client.post(
            "/api/train",
            data={"file": (io.BytesIO(baseline), "constant.csv")},
            headers=HEADERS,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["report"]["tensor_shape"], [10, 3])
        self.assertEqual(response.json["report"]["validation"]["total"], 3)

    def test_split_is_reproducible_and_validation_is_held_out(self):
        _, _, values = read_flows(PROJECT / "examples" / "baseline.csv")
        training, validation = train_test_split(values, test_size=0.2, random_state=42)
        with patch("web.train_model", wraps=train_model) as fit:
            response = self.train()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(fit.call_args.args[0], training)
        model = models[response.json["model_id"]]
        summary = response.json["report"]["validation"]
        flagged = sum(model.predict(validation) == -1)
        self.assertEqual(summary["total"], len(validation))
        self.assertEqual(summary["flagged"], flagged)
        self.assertEqual(summary["flag_rate"], flagged / len(validation))
        self.assertEqual(response.json["report"]["raw_sample"], training[:5])
        self.assertEqual(self.train().json["report"]["validation"], summary)

    def test_split_rejects_too_few_flows(self):
        baseline = b"duration_seconds,total_bytes,packet_count\n" + b"1,100,2\n" * 12
        response = self.client.post(
            "/api/train",
            data={"file": (io.BytesIO(baseline), "small.csv")},
            headers=HEADERS,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("at least 13", response.json["error"])
        self.assertFalse(models)

    def test_invalid_upload_and_unavailable_model_return_errors(self):
        response = self.client.post(
            "/api/train",
            data={"file": (io.BytesIO(b"duration_seconds\n1\n"), "bad.csv")},
            headers=HEADERS,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("missing required columns", response.json["error"])
        response = self.client.post(
            "/api/score",
            data={"file": self.upload("flows.csv"), "model_id": "missing"},
            headers=HEADERS,
        )
        self.assertEqual(response.status_code, 409)
        self.assertIn("Train", response.json["error"])

    def test_cross_origin_and_large_upload_are_rejected(self):
        response = self.client.post("/api/train", headers={"Origin": "https://example.com", **HEADERS})
        self.assertEqual(response.status_code, 403)
        response = self.client.post(
            "/api/train",
            data={"file": (io.BytesIO(b"x" * (5 * 1024 * 1024 + 1)), "big.csv")},
            headers=HEADERS,
        )
        self.assertEqual(response.status_code, 413)
        self.assertIn("5 MB", response.json["error"])


if __name__ == "__main__":
    unittest.main()
