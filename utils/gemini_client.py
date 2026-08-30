"""
utils/gemini_client.py
-----------------------
Everything related to talking to the Gemini API lives here:
- creating the client
- the extraction prompt (image -> JSON)
- the business-insights prompt (structured data -> text)
- the question-answering prompt (structured data + question -> text)

This project uses the current Google Gen AI SDK ("google-genai", imported as
`from google import genai`).
"""

import streamlit as st
from google import genai


# ---------------------------------------------------------------------------
# Model configuration
# ---------------------------------------------------------------------------

MODEL_NAME = "gemini-3.6-flash"


# ---------------------------------------------------------------------------
# Gemini client
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def get_client():
    """
    Create and cache a Gemini API client using the key stored in
    Streamlit secrets.
    """

    if "GOOGLE_API_KEY" not in st.secrets:
        raise RuntimeError(
            "GOOGLE_API_KEY not found in Streamlit secrets. "
            "Add it to .streamlit/secrets.toml."
        )

    api_key = st.secrets["GOOGLE_API_KEY"]

    return genai.Client(
        api_key=api_key
    )


# ---------------------------------------------------------------------------
# Prompt 1: Image -> structured JSON
# ---------------------------------------------------------------------------

EXTRACTION_PROMPT = """
You are an AI document intelligence system specializing in invoice
and receipt extraction.

Analyze the uploaded invoice or receipt image carefully.

Extract ONLY information that is clearly visible on the document.

IMPORTANT:
You MUST carefully inspect the document for the currency.

Currency can appear as:
- A currency symbol such as ₹, $, €, £, ¥, ₩, etc.
- A currency code such as INR, USD, EUR, GBP, JPY, etc.
- A currency name such as Indian Rupees, US Dollars, Euros,
  British Pounds, Japanese Yen, etc.
- A currency symbol or code appearing next to the subtotal,
  tax, total, unit price, or item prices.

If a currency symbol is clearly visible, extract it.

Examples:
₹ -> "₹"
$ -> "$"
€ -> "€"
£ -> "£"
¥ -> "¥"
INR -> "INR"
USD -> "USD"
EUR -> "EUR"
GBP -> "GBP"

Do NOT assume the currency based on the country, vendor name,
language, or location.

If the currency is genuinely not visible or cannot be determined,
return "Not readable".

Return ONLY valid JSON.

Use exactly this schema:

{
  "vendor": "",
  "date": "",
  "invoice_number": "",
  "currency": "",
  "subtotal": 0,
  "tax": 0,
  "discount": 0,
  "total": 0,
  "items": [
    {
      "name": "",
      "category": "",
      "quantity": 0,
      "unit_price": 0,
      "total_price": 0
    }
  ]
}

Rules:

1. Never invent missing information.

2. If text is unreadable, use "Not readable".

3. If a numeric value cannot be determined, use 0.

4. For currency:
   - Extract the exact visible currency symbol or code when possible.
   - Do not assume ₹, USD, EUR, GBP, or any other currency.
   - If the currency is not visible, use "Not readable".

5. Categorize items using useful categories such as:
   Grocery, Dairy, Beverage, Household, Personal Care,
   Electronics, Clothing, Food, Office, Other.

6. Extract every visible line item where possible.

7. Do not infer hidden fees or estimate missing prices.

8. Preserve numeric values exactly as they appear on the document.

9. If the invoice contains a currency symbol next to prices,
   make sure the extracted "currency" field reflects that symbol.

10. Check the entire document, including:
    - Header
    - Vendor information
    - Item prices
    - Subtotal
    - Tax
    - Discount
    - Grand Total
    - Footer

11. Return ONLY JSON.

12. Do not surround the JSON with markdown code fences.

13. Do not add commentary before or after the JSON.
"""


def extract_invoice_data(client, image):
    """
    Send the invoice/receipt image and extraction prompt to Gemini.

    Returns the raw text response.
    """

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            EXTRACTION_PROMPT,
            image,
        ],
    )

    return response.text


# ---------------------------------------------------------------------------
# Prompt 2: Structured data -> AI business insights
# ---------------------------------------------------------------------------

def build_insights_prompt(data: dict, items_text: str) -> str:

    return f"""
You are an AI Business Analyst.

Analyze the following structured invoice data.

Only use information contained in the data below.
Do not invent information.

Invoice summary:

Vendor: {data.get("vendor")}
Date: {data.get("date")}
Invoice Number: {data.get("invoice_number")}
Currency: {data.get("currency")}
Subtotal: {data.get("subtotal")}
Tax: {data.get("tax")}
Discount: {data.get("discount")}
Total: {data.get("total")}

Line items:

{items_text}

Provide:

1. Overall spending summary
2. Highest spending category
3. Most expensive item
4. Important spending patterns
5. Potential unusual purchases
6. Possible cost-saving opportunities
7. Three actionable recommendations

IMPORTANT:

Use the detected currency when discussing monetary values.

Do NOT convert currencies.

Do NOT assume a currency if the extracted currency says
"Not readable".

Keep the response concise and business-oriented.

Use short headings and bullet points.
"""


def generate_insights(
    client,
    data: dict,
    items_text: str
) -> str:

    prompt = build_insights_prompt(
        data,
        items_text
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text


# ---------------------------------------------------------------------------
# Prompt 3: Structured data + user question -> answer
# ---------------------------------------------------------------------------

def build_question_prompt(
    data: dict,
    items_text: str,
    question: str
) -> str:

    return f"""
You are an AI data analyst.

Answer the user's question using ONLY the invoice data below.

Do not invent information.

Perform calculations yourself when the required values are
available.

Invoice summary:

Vendor: {data.get("vendor")}
Date: {data.get("date")}
Invoice Number: {data.get("invoice_number")}
Currency: {data.get("currency")}
Subtotal: {data.get("subtotal")}
Tax: {data.get("tax")}
Discount: {data.get("discount")}
Total: {data.get("total")}

Line items:

{items_text}

User question:

{question}

IMPORTANT CURRENCY RULES:

1. Use the extracted currency when displaying monetary values.

2. Do NOT convert currencies.

3. Do NOT assume a currency.

4. If the currency is "Not readable", say that the currency
   could not be determined from the extracted invoice data.

5. When calculating percentages, use the numeric invoice values
   provided above.

6. If the answer cannot be determined from the data above,
   say exactly:

"It cannot be determined from the extracted invoice data."

Keep the answer concise.

Explain calculations briefly when appropriate.
"""


def answer_invoice_question(
    client,
    data: dict,
    items_text: str,
    question: str
) -> str:

    prompt = build_question_prompt(
        data,
        items_text,
        question
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text