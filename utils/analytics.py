"""
utils/analytics.py
-------------------
Pure Pandas calculations on the extracted line-item DataFrame. Nothing in
this file calls the Gemini API -- it's plain descriptive statistics, kept
separate so it's easy to test and easy to explain in a viva/interview.
"""

import pandas as pd


def calculate_metrics(df: pd.DataFrame) -> dict:
    """Headline numbers shown as st.metric() cards in the app."""
    if df.empty:
        return {
            "total_spending": 0.0,
            "total_quantity": 0,
            "unique_items": 0,
            "average_item_value": 0.0,
            "highest_item": "N/A",
            "highest_item_value": 0.0,
            "lowest_item": "N/A",
            "lowest_item_value": 0.0,
        }

    highest_row = df.loc[df["total_price"].idxmax()]
    lowest_row = df.loc[df["total_price"].idxmin()]

    return {
        "total_spending": float(df["total_price"].sum()),
        "total_quantity": int(df["quantity"].sum()),
        "unique_items": int(df["name"].nunique()),
        "average_item_value": float(df["total_price"].mean()),
        "highest_item": str(highest_row["name"]),
        "highest_item_value": float(highest_row["total_price"]),
        "lowest_item": str(lowest_row["name"]),
        "lowest_item_value": float(lowest_row["total_price"]),
    }


def category_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Category -> total amount -> % of total spending, sorted highest first."""
    if df.empty:
        return pd.DataFrame(columns=["category", "amount", "percentage"])

    summary = df.groupby("category")["total_price"].sum().reset_index()
    summary.columns = ["category", "amount"]
    total = summary["amount"].sum()
    summary["percentage"] = (summary["amount"] / total * 100) if total > 0 else 0
    return summary.sort_values("amount", ascending=False).reset_index(drop=True)


def tax_analysis(subtotal: float, tax: float):
    """Returns tax rate as a percentage, or None if subtotal is 0 (avoids div/0)."""
    if not subtotal or subtotal <= 0:
        return None
    return (tax / subtotal) * 100


def highest_spending_category(df: pd.DataFrame):
    summary = category_summary(df)
    if summary.empty:
        return "N/A"
    return summary.iloc[0]["category"]
