"""Offline evaluation helper for defense/reporting.

This script intentionally uses a simple label format so the team can manually
create expected roles for 5-10 CV samples and compare ranking variants later.
"""

from __future__ import annotations

import json
from pathlib import Path

from metrics import summarize_rankings

ROOT = Path(__file__).resolve().parents[1]
LABELS_PATH = ROOT / "evaluation" / "expected_results.sample.json"
OUTPUT_PATH = ROOT / "evaluation" / "evaluation_report.json"


SAMPLE_LABELS = [
    {
        "case_id": "CV_DA_001",
        "description": "Sample Data Analyst CV",
        "relevant_roles": ["Data Analyst", "BI Analyst", "Business Analyst"],
        "predicted_roles": ["Data Analyst", "Accountant", "BI Analyst", "Data Scientist"],
    },
    {
        "case_id": "CV_BE_001",
        "description": "Sample Backend Developer CV",
        "relevant_roles": ["Backend Developer", "Software Engineer"],
        "predicted_roles": ["Software Engineer", "Backend Developer", "Frontend Developer"],
    },
]


def ensure_sample_labels() -> None:
    if not LABELS_PATH.exists():
        LABELS_PATH.write_text(
            json.dumps(SAMPLE_LABELS, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def load_cases():
    labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    return [
        {
            "case_id": item["case_id"],
            "predicted": item.get("predicted_roles", []),
            "relevant": item.get("relevant_roles", []),
        }
        for item in labels
    ]


def main() -> None:
    ensure_sample_labels()
    cases = load_cases()
    report = summarize_rankings(cases, k_values=(3, 5, 10))
    OUTPUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nLabels: {LABELS_PATH}")
    print(f"Report: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
