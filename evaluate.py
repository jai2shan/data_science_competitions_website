"""
evaluate.py — Score a submitted CSV against the ground truth CSV.

Supported metrics:
  - accuracy  : fraction of correct predictions (higher is better)
  - rmse      : root mean squared error (lower is better)
  - logloss   : binary cross-entropy loss (lower is better)

Ground truth file format  (CSV):
    id,target
    1,0
    2,1
    ...

Submission file format  (CSV, same layout):
    id,target
    1,0
    2,1
    ...

Both files must have an 'id' column and a 'target' column.
Rows are matched by the 'id' column.
"""

import csv
import math


def load_csv(filepath):
    """Read a CSV file and return a dict mapping id → target value."""
    data = {}
    with open(filepath, newline="") as f:
        reader = csv.DictReader(f)
        if "id" not in reader.fieldnames or "target" not in reader.fieldnames:
            raise ValueError("CSV must have 'id' and 'target' columns")
        for row in reader:
            data[row["id"]] = row["target"]
    return data


def score_submission(submission_path, ground_truth_path, metric):
    """
    Compare submission against ground truth and return (score, error_message).
    On success: (float_score, None)
    On failure: (None, "error description")
    """
    try:
        truth = load_csv(ground_truth_path)
        predictions = load_csv(submission_path)
    except FileNotFoundError as e:
        return None, f"File not found: {e}"
    except ValueError as e:
        return None, str(e)
    except Exception as e:
        return None, f"Could not read CSV: {e}"

    # Make sure submission has exactly the same IDs as ground truth
    if set(truth.keys()) != set(predictions.keys()):
        missing = set(truth.keys()) - set(predictions.keys())
        extra   = set(predictions.keys()) - set(truth.keys())
        msg = []
        if missing:
            msg.append(f"Missing IDs: {list(missing)[:5]}")
        if extra:
            msg.append(f"Extra IDs: {list(extra)[:5]}")
        return None, "ID mismatch. " + " | ".join(msg)

    ids = list(truth.keys())

    try:
        if metric == "accuracy":
            correct = sum(1 for i in ids if truth[i] == predictions[i])
            score = correct / len(ids)

        elif metric == "rmse":
            squared_errors = [(float(truth[i]) - float(predictions[i])) ** 2 for i in ids]
            score = math.sqrt(sum(squared_errors) / len(ids))

        elif metric == "logloss":
            epsilon = 1e-15  # Avoid log(0)
            total = 0.0
            for i in ids:
                y_true = float(truth[i])
                y_pred = max(epsilon, min(1 - epsilon, float(predictions[i])))
                total += y_true * math.log(y_pred) + (1 - y_true) * math.log(1 - y_pred)
            score = -total / len(ids)

        else:
            return None, f"Unknown metric: {metric}"

    except ValueError as e:
        return None, f"Non-numeric value in predictions: {e}"

    return round(score, 6), None
