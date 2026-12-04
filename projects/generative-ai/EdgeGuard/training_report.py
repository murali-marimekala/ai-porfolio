"""Model-agnostic description of a training run for the web UI.

The UI renders any model through the same stages: data in, numeric tensor,
initial state, fitting trace, score calibration, ready. Each model family
supplies its own fitting trace; the rest is derived from the data and scores.
"""

import copy

import numpy as np

TRACE_ROW_LIMIT = 2000
TRACE_POINTS = 25
HISTOGRAM_BINS = 24


def _normalize(values):
    data = np.asarray(values, dtype=float)
    low, high = data.min(axis=0), data.max(axis=0)
    span = np.where(high > low, high - low, 1.0)
    return (data - low) / span


def _forest_trace(model, values):
    """Score drift of the growing forest relative to the finished forest."""
    data = np.asarray(values, dtype=float)[:TRACE_ROW_LIMIT]
    total = len(model.estimators_)
    final = model.score_samples(data)
    scale = float(np.ptp(final)) or 1.0
    counts = sorted({max(1, round(total * i / TRACE_POINTS)) for i in range(1, TRACE_POINTS + 1)})
    points = []
    for count in counts:
        partial = copy.copy(model)
        partial.estimators_ = model.estimators_[:count]
        partial.estimators_features_ = model.estimators_features_[:count]
        partial._average_path_length_per_tree = model._average_path_length_per_tree[:count]
        partial._decision_path_lengths = model._decision_path_lengths[:count]
        drift = float(np.mean(np.abs(partial.score_samples(data) - final)) / scale)
        points.append({"step": count, "value": drift})
    return {
        "metric": "Score drift vs finished model",
        "description": "How far scores of the partly built forest are from the final forest. Lower means more settled.",
        "step_unit": "trees",
        "total_steps": total,
        "direction": "down",
        "points": points,
    }


def build_report(model, values, validation_values, feature_names, contamination, timings):
    scores = -model.decision_function(values)
    counts, edges = np.histogram(scores, bins=HISTOGRAM_BINS)
    threshold = 0.0
    matrix = _normalize(values)
    sample = min(5, len(values))
    trace = _forest_trace(model, values)
    validation_flagged = int(np.sum(model.predict(validation_values) == -1))
    validation_count = len(validation_values)
    return {
        "family": "Isolation Forest",
        "stages": [
            {"id": "ingest", "title": "Data in", "ms": timings.get("ingest"),
             "detail": f"{len(values) + validation_count:,} flows split: {len(values):,} training, {validation_count:,} validation",
             "lesson": {
                 "what": "A network flow is a summary of a communication, not the contents of its packets. Each CSV row represents one flow.",
                 "why": "We randomly hold out 20% of rows before training so we can see how the fitted model behaves on data it did not learn from. Seed 42 makes this split repeatable.",
                 "observe": f"This file yielded {len(values):,} training rows and {validation_count:,} validation rows. The sample below shows training rows. Related or duplicate flows can still appear in both groups, so this split is not a substitute for an independent test.",
             }},
            {"id": "tensor", "title": "Feature matrix", "ms": timings.get("tensor"),
             "detail": f"Training matrix: {len(values):,} \u00d7 {len(feature_names)} numeric values",
             "lesson": {
                 "what": "A feature is a measurable property used by the model. Here each row contains duration in seconds, total bytes, and packet count.",
                 "why": "A matrix organizes these numeric values into rows (flows) and columns (features). A two-dimensional matrix can also be called a tensor, but this model is not a neural network.",
                 "observe": f"The training matrix has {len(values):,} rows and {len(feature_names)} columns. The shaded grid scales each feature to 0–1 only for display; the forest fits the original values.",
             }},
            {"id": "init", "title": "Initial state", "ms": 0,
             "detail": "Random seed fixed; no trees exist yet",
             "lesson": {
                 "what": "Before fitting, the forest contains no trees. A random seed controls the choices made while building them.",
                 "why": "Using the same seed and training data makes the random choices reproducible. Different seeds can produce different forests.",
                 "observe": "Unlike a neural network, Isolation Forest does not start with trainable weight tensors or improve through epochs and gradient descent.",
             }},
            {"id": "fit", "title": "Fitting", "ms": timings.get("fit"),
             "detail": f"{len(model.estimators_)} randomized trees built independently",
             "lesson": {
                 "what": "An Isolation Forest builds many trees using random feature choices and split values. Each split divides the training flows into smaller groups.",
                 "why": "An unusual flow often becomes isolated in fewer splits than typical flows. The forest combines path lengths across trees to assign an anomaly score.",
                 "observe": f"This forest has {len(model.estimators_)} trees. The curve compares scores from prefixes of the fitted forest with the final forest on up to {TRACE_ROW_LIMIT:,} training rows. Its final value is zero by definition; it is not loss, accuracy, or proof of detection quality.",
             }},
            {"id": "calibrate", "title": "Calibrate", "ms": timings.get("calibrate"),
             "detail": f"Threshold set using an assumed {contamination * 100:g}% anomaly fraction in training data",
             "lesson": {
                 "what": "The threshold is the boundary between scores marked for review and those treated as typical. Higher EdgeGuard scores mean more unusual.",
                 "why": "The expected anomaly fraction selects a threshold from training scores; it is an assumption, not the actual rate of attacks.",
                 "observe": f"The assumption for this run is {contamination * 100:g}%. In the chart, a score above 0 is flagged. Ties and new data can make the observed flag rate differ from the assumption.",
             }},
            {"id": "validate", "title": "Validate", "ms": None,
             "detail": f"{validation_flagged} of {validation_count:,} held-out flows flagged",
             "lesson": {
                 "what": "Validation applies the already fitted model and threshold to the held-out rows. They were not used to fit either.",
                 "why": "This gives an initial view of how often the model flags data it did not train on. Labels would be needed to check whether its flags are correct.",
                 "observe": f"The model flagged {validation_flagged} of {validation_count:,} validation flows ({validation_flagged / validation_count * 100:.1f}%). This rate is not accuracy, precision, or a false-positive rate.",
             }},
            {"id": "ready", "title": "Ready", "ms": 0,
             "detail": "Model ready to review separate flows",
             "lesson": {
                 "what": "The model is ready to score a separate CSV of new network flows.",
                 "why": "A flag is a prompt for an analyst to investigate, not proof of an attack. A typical score also does not guarantee a flow is safe.",
                 "observe": "Try Review new flows below. For credible detection metrics, evaluate with labeled, representative flows kept separate by time or source, and keep a final test set untouched during tuning.",
             }},
        ],
        "split": {"training": len(values), "validation": validation_count},
        "validation": {
            "total": validation_count,
            "flagged": validation_flagged,
            "flag_rate": validation_flagged / validation_count,
        },
        "columns": list(feature_names),
        "raw_sample": [list(map(float, row)) for row in values[:sample]],
        "tensor_sample": matrix[:sample].round(3).tolist(),
        "tensor_shape": [len(values), len(feature_names)],
        "trace": trace,
        "scores": {
            "counts": counts.tolist(),
            "edges": [float(edge) for edge in edges],
            "threshold": threshold,
        },
    }
