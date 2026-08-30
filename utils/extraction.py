"""
utils/extraction.py
--------------------
Turns Gemini's raw text response into a clean, validated Pandas DataFrame.

Gemini's output can't always be trusted blindly -- it may wrap the JSON in
markdown fences, leave a field as 0/"Not readable", or (rarely) return
something that isn't valid JSON at all. Every function here is written to
fail loudly and safely instead of silently producing wrong numbers.
"""

import json
import pandas as pd


def clean_json_response(raw_text: str) -> str:
    """Strip markdown code fences and surrounding whitespace from Gemini's response."""
    text = raw_text.strip()
    if text.startswith("```"):
        # Remove a leading ```json or ``` line
        text = text.split("\n", 1)[1] if "\n" in text else text
    if text.endswith("```"):
        text = text.rsplit("```", 1)[0]
    return text.strip()


def parse_invoice_json(raw_text: str) -> dict:
    """
    Clean + parse Gemini's response into a Python dict.
    Raises json.JSONDecodeError if the response still isn't valid JSON --
    the caller (app.py) is responsible for showing the raw text to the user
    in that case, rather than crashing.
    """
    cleaned = clean_json_response(raw_text)
    data = json.loads(cleaned)

    # Make sure the expected keys always exist, even if Gemini omitted one.
    defaults = {
        "vendor": "Not readable",
        "date": "Not readable",
        "invoice_number": "Not readable",
        "subtotal": 0,
        "tax": 0,
        "discount": 0,
        "total": 0,
        "items": [],
    }
    for key, default_value in defaults.items():
        data.setdefault(key, default_value)
    return data


def create_items_dataframe(data: dict) -> pd.DataFrame:
    """
    Convert the "items" list from the parsed JSON into a cleaned DataFrame.
    Missing/invalid numeric fields are coerced to 0 rather than dropped, so
    the row (and the fact that it needed cleaning) stays visible to the user.
    """
    items = data.get("items", [])
    columns = ["name", "category", "quantity", "unit_price", "total_price"]

    if not items:
        return pd.DataFrame(columns=columns)

    df = pd.DataFrame(items)

    for col in columns:
        if col not in df.columns:
            df[col] = "" if col in ("name", "category") else 0

    df["name"] = df["name"].fillna("Not readable").replace("", "Not readable")
    df["category"] = df["category"].fillna("Other").replace("", "Other")

    for col in ["quantity", "unit_price", "total_price"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    return df[columns]


def validate_dataframe(df: pd.DataFrame, subtotal: float, tolerance: float = 2.0) -> dict:
    """
    Basic data-quality checks. Returns a dict of results rather than raising,
    so the app can display them in a "Data Quality" section regardless of
    whether anything looks wrong.
    """
    if df.empty:
        return {
            "item_count": 0,
            "missing_values": 0,
            "duplicate_items": 0,
            "invalid_numeric_rows": 0,
            "item_sum": 0.0,
            "subtotal": subtotal,
            "difference": subtotal,
            "arithmetic_check_passed": subtotal == 0,
        }

    missing_values = int(df.isnull().sum().sum())
    duplicate_items = int(df.duplicated(subset=["name"]).sum())
    invalid_numeric_rows = int(
        ((df["quantity"] <= 0) | (df["unit_price"] < 0) | (df["total_price"] < 0)).sum()
    )
    item_sum = float(df["total_price"].sum())
    difference = abs(item_sum - float(subtotal))

    return {
        "item_count": int(len(df)),
        "missing_values": missing_values,
        "duplicate_items": duplicate_items,
        "invalid_numeric_rows": invalid_numeric_rows,
        "item_sum": item_sum,
        "subtotal": float(subtotal),
        "difference": difference,
        "arithmetic_check_passed": difference <= tolerance,
    }


def items_to_text(df: pd.DataFrame) -> str:
    """Plain-text table of line items, used inside Gemini prompts (cheaper and
    clearer for the model than sending raw JSON back)."""
    if df.empty:
        return "(No line items were extracted.)"
    return df.to_string(index=False)
