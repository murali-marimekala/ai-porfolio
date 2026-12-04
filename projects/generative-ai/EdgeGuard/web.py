"""Local web interface for EdgeGuard."""

import argparse
import csv
import io
import random
import secrets
import time
from collections import OrderedDict
from threading import Lock
from urllib.parse import urlsplit

from flask import Flask, jsonify, request, send_from_directory
from sklearn.model_selection import train_test_split
from werkzeug.exceptions import RequestEntityTooLarge

from main import FEATURES, OUTPUT_FIELDS, read_flow_stream, score_flows, train_model
from training_report import build_report

app = Flask(__name__, static_folder="static")
MAX_FILE_BYTES = 5 * 1024 * 1024
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES + 64 * 1024
models = OrderedDict()
models_lock = Lock()
MAX_MODELS = 16


@app.before_request
def restrict_requests():
    if request.host.split(":", 1)[0] not in {"127.0.0.1", "localhost"}:
        return jsonify(error="Only local requests are supported."), 403
    if request.path.startswith("/api/"):
        origin = request.headers.get("Origin")
        if origin:
            parsed = urlsplit(origin)
            if parsed.scheme != "http" or parsed.netloc != request.host:
                return jsonify(error="Cross-origin requests are not allowed."), 403
        if request.headers.get("X-EdgeGuard") != "1":
            return jsonify(error="Missing request header."), 403


@app.after_request
def security_headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self'; script-src 'self'; "
        "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    )
    return response


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify(error="File is too large. The upload limit is 5 MB."), 413


def uploaded_flows():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise ValueError("Choose a CSV file.")
    contents = upload.stream.read(MAX_FILE_BYTES + 1)
    if len(contents) > MAX_FILE_BYTES:
        raise RequestEntityTooLarge()
    with io.StringIO(contents.decode("utf-8-sig"), newline="") as text:
        return read_flow_stream(text, "CSV")


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.post("/api/demo")
def demo():
    rng = random.Random(42)

    def typical(prefix, count):
        return [
            [f"{prefix}-{i + 1:03d}", f"{rng.uniform(0.2, 3):.3f}",
             rng.randint(2000, 40000), rng.randint(10, 100)]
            for i in range(count)
        ]

    def as_csv(header, rows):
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(header)
        writer.writerows(rows)
        return output.getvalue()

    header = ["flow_id", *FEATURES]
    baseline = typical("baseline", 80)
    flows = [row + [""] for row in typical("new", 12)]
    flows.extend([
        ["demo-long", 90, 800000, 8000, "Long duration"],
        ["demo-bytes", 30, 2000000, 6000, "High byte volume"],
        ["demo-packets", 25, 1000000, 20000, "High packet count"],
    ])
    return jsonify(
        baseline=as_csv(header, baseline),
        flows=as_csv(header + ["simulated_pattern"], flows),
    )


@app.post("/api/train")
def train():
    try:
        started = time.perf_counter()
        _, rows, values = uploaded_flows()
        ingested = time.perf_counter()
        contamination = float(request.form.get("contamination", "0.05"))
        if len(values) < 13:
            raise ValueError("the web split requires at least 13 baseline flows")
        training_values, validation_values = train_test_split(
            values, test_size=0.2, random_state=42
        )
        fit_start = time.perf_counter()
        model = train_model(training_values, contamination)
        fit_end = time.perf_counter()
    except (ValueError, csv.Error) as exc:
        return jsonify(error=str(exc)), 400
    timings = {
        "ingest": round((ingested - started) * 1000),
        "tensor": 0,
        "fit": round((fit_end - fit_start) * 1000),
    }
    report = build_report(
        model, training_values, validation_values, FEATURES, contamination, timings
    )
    token = secrets.token_urlsafe(24)
    with models_lock:
        models[token] = model
        while len(models) > MAX_MODELS:
            models.popitem(last=False)
    return jsonify(
        model_id=token,
        flow_count=len(rows),
        train_count=len(training_values),
        validation_count=len(validation_values),
        contamination=contamination,
        report=report,
    )


@app.post("/api/score")
def score():
    token = request.form.get("model_id", "")
    with models_lock:
        model = models.get(token)
        if model is not None:
            models.move_to_end(token)
    if model is None:
        return jsonify(error="Model unavailable. Train the baseline again."), 409
    try:
        fields, rows, values = uploaded_flows()
        results = score_flows(model, rows, values)
    except (ValueError, csv.Error) as exc:
        return jsonify(error=str(exc)), 400
    indexed = [{"row": row, "number": index + 1} for index, row in enumerate(results)]
    flagged = [item for item in indexed if item["row"]["is_anomaly"]]
    normal = [item for item in indexed if not item["row"]["is_anomaly"]]
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields + list(OUTPUT_FIELDS))
    writer.writeheader()
    writer.writerows(results)
    return jsonify(
        total=len(results),
        flagged=len(flagged),
        preview=(flagged + normal)[:100],
        csv=output.getvalue(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    app.run(host="127.0.0.1", port=args.port, debug=False)
