"""Train and run an offline network-flow anomaly detector."""

import argparse
import csv
import math
import pickle
import sys
from pathlib import Path

import joblib
from sklearn.ensemble import IsolationForest

FEATURES = ("duration_seconds", "total_bytes", "packet_count")
OUTPUT_FIELDS = ("anomaly_score", "is_anomaly")


def read_flows(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return read_flow_stream(file, str(path))


def read_flow_stream(file, source):
    reader = csv.DictReader(file)
    fields = reader.fieldnames
    if not fields or any(not field for field in fields):
        raise ValueError(f"{source}: CSV must have a nonempty header")
    if len(set(fields)) != len(fields):
        raise ValueError(f"{source}: duplicate CSV column names")
    missing = [field for field in FEATURES if field not in fields]
    if missing:
        raise ValueError(f"{source}: missing required columns: {', '.join(missing)}")
    if any(field in fields for field in OUTPUT_FIELDS):
        raise ValueError(f"{source}: output columns already exist in input")

    rows, values = [], []
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"{source}: malformed CSV row at line {reader.line_num}")
        numbers = []
        for field in FEATURES:
            try:
                number = float(row[field])
            except ValueError as exc:
                raise ValueError(
                    f"{source}: {field} must be a number at line {reader.line_num}"
                ) from exc
            if not math.isfinite(number) or number < 0:
                raise ValueError(
                    f"{source}: {field} must be finite and nonnegative "
                    f"at line {reader.line_num}"
                )
            numbers.append(number)
        rows.append(row)
        values.append(numbers)
    if not rows:
        raise ValueError(f"{source}: CSV has no data rows")
    return fields, rows, values


def train_model(values, contamination):
    if len(values) < 10:
        raise ValueError("training requires at least 10 baseline flows")
    if not 0 < contamination <= 0.5:
        raise ValueError("contamination must be greater than 0 and at most 0.5")
    model = IsolationForest(
        contamination=contamination, random_state=42, n_estimators=100
    )
    model.fit(values)
    return model


def score_flows(model, rows, values):
    scores = -model.decision_function(values)
    predictions = model.predict(values)
    return [
        {**row, "anomaly_score": f"{value:.8f}", "is_anomaly": int(prediction == -1)}
        for row, value, prediction in zip(rows, scores, predictions)
    ]


def train(args):
    _, rows, values = read_flows(args.input)
    model = train_model(values, args.contamination)
    with args.model.open("xb") as file:
        joblib.dump(model, file)
    print(f"Trained on {len(rows)} flows; saved model to {args.model}")


def score(args):
    fields, rows, values = read_flows(args.input)
    model = joblib.load(args.model)
    if not isinstance(model, IsolationForest) or getattr(model, "n_features_in_", None) != len(FEATURES):
        raise ValueError("model is not a compatible EdgeGuard Isolation Forest")
    results = score_flows(model, rows, values)
    with args.output.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields + list(OUTPUT_FIELDS))
        writer.writeheader()
        writer.writerows(results)
    flagged = sum(row["is_anomaly"] for row in results)
    print(f"Scored {len(rows)} flows; flagged {flagged}; saved to {args.output}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    train_parser = commands.add_parser("train", help="train on baseline flows")
    train_parser.add_argument("--input", type=Path, required=True, help="baseline CSV")
    train_parser.add_argument("--model", type=Path, required=True, help="new model file")
    train_parser.add_argument(
        "--contamination", type=float, default=0.05,
        help="expected anomaly fraction in training data (default: 0.05)",
    )
    train_parser.set_defaults(run=train)
    score_parser = commands.add_parser("score", help="score flows from a CSV")
    score_parser.add_argument("--input", type=Path, required=True, help="flows CSV")
    score_parser.add_argument("--model", type=Path, required=True, help="trusted model file")
    score_parser.add_argument("--output", type=Path, required=True, help="new output CSV")
    score_parser.set_defaults(run=score)
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except (OSError, ValueError, EOFError, csv.Error, pickle.UnpicklingError) as exc:
        print(f"EdgeGuard: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
