"""
evaluation/evaluate.py
-----------------------
Measures how accurate the Gemini extraction is by comparing it against a
manually labeled ground-truth CSV.

How to use:
1. Put a handful of real invoice/receipt images in evaluation/images/
   (create that folder yourself).
2. Copy ground_truth_template.csv to ground_truth.csv and fill in the
   correct values for each image by reading the invoice yourself.
3. Run this script from the project root:
       python evaluation/evaluate.py
4. It prints per-field accuracy to the terminal and saves a detailed
   error report to evaluation/evaluation_report.csv

This script talks to the Gemini API directly (not through Streamlit), so it
reads the API key from the GOOGLE_API_KEY environment variable instead of
st.secrets. Set it before running, e.g.:
    export GOOGLE_API_KEY="your-key-here"        (Mac/Linux)
    set GOOGLE_API_KEY=your-key-here              (Windows cmd)
"""

import os
import sys
import json
import csv

# Allow "from utils..." imports when running this file directly.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from google import genai
from PIL import Image

from utils.gemini_client import EXTRACTION_PROMPT, MODEL_NAME
from utils.extraction import parse_invoice_json

GROUND_TRUTH_CSV = os.path.join(os.path.dirname(__file__), "ground_truth.csv")
IMAGES_DIR = os.path.join(os.path.dirname(__file__), "images")
REPORT_CSV = os.path.join(os.path.dirname(__file__), "evaluation_report.csv")

TEXT_FIELDS = ["vendor", "date", "invoice_number"]
NUMERIC_FIELDS = ["subtotal", "tax", "discount", "total"]
NUMERIC_TOLERANCE = 1.0  # allow +/- Rs 1 for rounding differences


def get_client():
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY environment variable is not set. "
            "See the instructions at the top of this file."
        )
    return genai.Client(api_key=api_key)


def normalize_text(value) -> str:
    return str(value).strip().lower()


def values_match(field: str, predicted, truth) -> bool:
    if truth is None or str(truth).strip() == "":
        # No ground truth provided for this field -- skip, don't count as wrong.
        return None
    if field in TEXT_FIELDS:
        return normalize_text(predicted) == normalize_text(truth)
    try:
        return abs(float(predicted) - float(truth)) <= NUMERIC_TOLERANCE
    except (TypeError, ValueError):
        return normalize_text(predicted) == normalize_text(truth)


def run_evaluation():
    if not os.path.exists(GROUND_TRUTH_CSV):
        print(f"Ground truth file not found: {GROUND_TRUTH_CSV}")
        print("Copy ground_truth_template.csv to ground_truth.csv and fill it in first.")
        return

    client = get_client()

    with open(GROUND_TRUTH_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("ground_truth.csv is empty.")
        return

    all_fields = TEXT_FIELDS + NUMERIC_FIELDS
    correct_counts = {field: 0 for field in all_fields}
    total_counts = {field: 0 for field in all_fields}
    error_rows = []

    for row in rows:
        filename = row.get("file", "").strip()
        image_path = os.path.join(IMAGES_DIR, filename)

        if not filename or not os.path.exists(image_path):
            print(f"Skipping '{filename}': image not found in {IMAGES_DIR}")
            continue

        print(f"Evaluating {filename} ...")
        image = Image.open(image_path)

        try:
            response = client.models.generate_content(
                model=MODEL_NAME, contents=[EXTRACTION_PROMPT, image]
            )
            predicted = parse_invoice_json(response.text)
        except Exception as e:
            print(f"  Extraction failed for {filename}: {e}")
            continue

        for field in all_fields:
            truth_value = row.get(field, "")
            match = values_match(field, predicted.get(field), truth_value)
            if match is None:
                continue  # no ground truth supplied for this field
            total_counts[field] += 1
            if match:
                correct_counts[field] += 1
            else:
                error_rows.append({
                    "file": filename,
                    "field": field,
                    "ground_truth": truth_value,
                    "predicted": predicted.get(field),
                })

    # ---- Print per-field accuracy -------------------------------------
    print("\nField Extraction Accuracy")
    print("-" * 40)
    summary_rows = []
    for field in all_fields:
        total = total_counts[field]
        correct = correct_counts[field]
        accuracy = (correct / total * 100) if total > 0 else None
        acc_display = f"{accuracy:.0f}%" if accuracy is not None else "N/A (no labels)"
        print(f"{field:<20} {acc_display}")
        summary_rows.append({"field": field, "accuracy_percent": accuracy, "n": total})

    # ---- Save detailed report -------------------------------------------
    with open(REPORT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["field", "accuracy_percent", "n_labeled"])
        for r in summary_rows:
            writer.writerow([r["field"], r["accuracy_percent"], r["n"]])
        writer.writerow([])
        writer.writerow(["file", "field", "ground_truth", "predicted"])
        for r in error_rows:
            writer.writerow([r["file"], r["field"], r["ground_truth"], r["predicted"]])

    print(f"\nDetailed report saved to {REPORT_CSV}")
    if error_rows:
        print(f"{len(error_rows)} field mismatch(es) found -- see the report for details.")


if __name__ == "__main__":
    run_evaluation()
