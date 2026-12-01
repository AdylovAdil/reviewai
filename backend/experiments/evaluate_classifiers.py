"""Evaluate baseline and the verified local NLP model on the Russian subset only."""

import csv
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.analysis import analyze_review

LABELS = ("positive", "negative", "neutral", "mixed")
DATASET = Path(__file__).resolve().parents[2] / "data" / "reviews_evaluation.csv"


def calculate_metrics(expected: list[str], predicted: list[str]) -> dict:
    confusion = {actual: {guess: 0 for guess in LABELS} for actual in LABELS}
    for actual, guess in zip(expected, predicted):
        confusion[actual][guess] += 1

    per_label = {}
    for label in LABELS:
        true_positive = confusion[label][label]
        false_positive = sum(confusion[actual][label] for actual in LABELS if actual != label)
        false_negative = sum(confusion[label][guess] for guess in LABELS if guess != label)
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_label[label] = {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)}

    accuracy = sum(actual == guess for actual, guess in zip(expected, predicted)) / len(expected)
    return {
        "samples": len(expected),
        "accuracy": round(accuracy, 4),
        "macro_precision": round(sum(item["precision"] for item in per_label.values()) / len(LABELS), 4),
        "macro_recall": round(sum(item["recall"] for item in per_label.values()) / len(LABELS), 4),
        "macro_f1": round(sum(item["f1"] for item in per_label.values()) / len(LABELS), 4),
        "per_label": per_label,
        "confusion_matrix": confusion,
    }


def main() -> None:
    with DATASET.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["language"] == "ru"]

    expected = [row["label"] for row in rows]
    baseline = [analyze_review(row["text"], "baseline").sentiment for row in rows]
    nlp_results = [analyze_review(row["text"], "nlp") for row in rows]
    nlp = [result.sentiment for result in nlp_results]

    output = {
        "dataset": str(DATASET.name),
        "scope": "Russian subset only. The local NLP model was not evaluated on Kyrgyz or mixed texts.",
        "classifier_usage": dict(Counter(result.classifier for result in nlp_results)),
        "baseline": calculate_metrics(expected, baseline),
        "nlp_rubert_tiny2": calculate_metrics(expected, nlp),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
