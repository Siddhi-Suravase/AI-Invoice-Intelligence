# AI Invoice Intelligence & Analytics Platform

A Streamlit app that turns an uploaded invoice or receipt image into
structured, analyzable data using Google's Gemini multimodal AI -- then
validates it, visualizes spending, generates AI business insights, answers
natural-language questions about the invoice, and evaluates its own
extraction accuracy against manually labeled data.

```
Invoice/Receipt Image
        |
        v
  Gemini Vision Extraction
        |
        v
   Structured JSON
        |
        v
   Data Validation
        |
        v
  Pandas DataFrame
        |
        v
Analytics & Visualization  --->  AI Business Insights / Ask AI
        |
        v
      Evaluation
```

## Problem statement

Invoices and receipts are usually shared as photos or scans, which keeps the
information locked in an unstructured, non-analyzable format. Manually
retyping vendor names, line items, taxes, and totals is slow and error-prone.
This project uses multimodal Generative AI to read the document, convert it
into clean structured data, and let the user explore that data through
analytics and natural-language questions -- while staying transparent about
where the AI extraction may be uncertain.

## Features

- Upload a JPG/JPEG/PNG invoice or receipt
- Gemini Vision extracts vendor, date, invoice number, subtotal, tax,
  discount, total, and itemized line items as structured JSON
- Robust JSON cleaning/parsing (handles markdown fences and malformed output
  without crashing the app)
- Line items converted into a validated Pandas DataFrame
- Spending analytics: totals, averages, category breakdown, tax rate
- Bar and pie charts (Plotly) for category-wise spending
- AI-generated business insights (sent the structured data only, not the image)
- "Ask Your Invoice Data" natural-language Q&A
- Data-quality panel: missing values, duplicate items, arithmetic check
  (sum of line items vs. reported subtotal)
- CSV and JSON download of the extracted data
- A separate evaluation script that measures field-level extraction
  accuracy against a manually labeled ground-truth set

## Technology stack

| Component            | Technology                          |
|-----------------------|--------------------------------------|
| Programming language  | Python 3.10+                        |
| User interface         | Streamlit                          |
| Generative AI model    | Gemini 3.7 Flash (multimodal)      |
| AI SDK                 | google-genai (current official SDK) |
| Data handling           | Pandas                            |
| Visualization            | Plotly                          |
| Image handling             | Pillow (PIL)                  |
| Secrets management           | Streamlit secrets           |

**A note on the Gemini SDK:** this project uses the current `google-genai`
package (`from google import genai`). The older `google-generativeai`
package is deprecated (Google ended support for it on 30 Nov 2025) -- don't
mix the two.

**A note on the model name:** `MODEL_NAME` is set in
`utils/gemini_client.py` to `gemini-3.7-flash`, the current general-
availability Flash model as of August 2026. Google periodically retires
model IDs (for example `gemini-2.5-flash` is scheduled to shut down in
October 2026). If API calls start failing with a "model not found" error,
check the current list at https://ai.google.dev/gemini-api/docs/models and
update `MODEL_NAME`.

## Project structure

```
AI_Invoice_Intelligence/
|
+-- app.py                          Main Streamlit app
+-- requirements.txt
+-- README.md
+-- .gitignore
|
+-- .streamlit/
|   +-- secrets.toml.example        Copy to secrets.toml and add your key
|
+-- utils/
|   +-- __init__.py
|   +-- gemini_client.py            Client setup + all Gemini prompts
|   +-- extraction.py               JSON cleaning/parsing + DataFrame + validation
|   +-- analytics.py                Metrics, category summary, tax rate
|
+-- evaluation/
    +-- ground_truth_template.csv   Copy to ground_truth.csv and fill in
    +-- evaluate.py                 Run to measure extraction accuracy
```

## Installation

1. Create and activate a virtual environment:

   **Windows**
   ```
   python -m venv venv
   venv\Scripts\activate
   ```

   **Mac/Linux**
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## API key setup

1. Get a free Gemini API key at https://aistudio.google.com/apikey
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
3. Replace the placeholder with your real key:
   ```
   GOOGLE_API_KEY = "your-real-key-here"
   ```

`secrets.toml` is already listed in `.gitignore`, so it will never be
committed to GitHub. **Never** hard-code the API key inside `app.py`.

## Run

```
streamlit run app.py
```

Open the local URL Streamlit prints (usually http://localhost:8501).

## How to test

1. Take a clear photo of a real receipt (good lighting, flat surface).
2. Upload it and click **Analyze Invoice**.
3. Check the **Extraction** tab against the physical receipt.
4. Check the **Analytics** tab -- do the totals and category chart look right?
5. Try the **Ask AI** tab with a question like "Which category cost the most?"
6. Check the **Data Quality** tab -- does the arithmetic check pass?

## Evaluation (measuring accuracy)

1. Create an `evaluation/images/` folder and put 5-10 real invoice/receipt
   photos in it.
2. Copy `evaluation/ground_truth_template.csv` to
   `evaluation/ground_truth.csv` and fill in the correct values yourself by
   reading each receipt (leave a cell blank if you don't want that field
   scored).
3. Set your API key as an environment variable (this script doesn't use
   Streamlit secrets):
   ```
   export GOOGLE_API_KEY="your-real-key-here"     # Mac/Linux
   set GOOGLE_API_KEY=your-real-key-here            # Windows cmd
   ```
4. Run:
   ```
   python evaluation/evaluate.py
   ```
5. It prints per-field accuracy and saves a detailed mismatch report to
   `evaluation/evaluation_report.csv`.

## Common errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `GOOGLE_API_KEY not found in Streamlit secrets` | `secrets.toml` missing or misnamed | Copy `secrets.toml.example` to `secrets.toml` inside `.streamlit/` |
| `The Gemini API call failed: ... 404 ...` | Model ID no longer exists | Update `MODEL_NAME` in `utils/gemini_client.py` |
| "Gemini's response could not be parsed as JSON" | Blurry image / unusual layout | Retake the photo with better lighting; check the raw response shown in the expander |
| `ModuleNotFoundError: No module named 'google.genai'` | Wrong package installed | Run `pip install google-genai` (not `google-generativeai`) |
| Charts don't show / blank Analytics tab | No line items were extracted | Try a clearer image; check the Extraction tab first |

## Limitations

- AI extraction can contain errors, especially on blurry, handwritten, or
  unusually laid-out documents.
- Tax and discount interpretation is not guaranteed to be legally accurate.
- This is an analytical assistant, not a certified accounting system --
  always verify extracted totals against the original document.
- The evaluation numbers only reflect accuracy on whatever ground-truth
  images you provide; they are not a general accuracy guarantee.

## Future enhancements

- PDF invoice support (currently images only)
- Batch upload of multiple invoices at once
- Database storage for long-term spending history
- Vendor-wise spending comparison over time
- Monthly/yearly spending trend analysis
- Anomaly detection for unusually high or duplicate charges
- Field-level confidence scores shown next to each extracted value
- Regional-language support (e.g. Hindi, Marathi receipts)
- Human-in-the-loop correction before data is saved
- Cloud deployment with user authentication

## Deployment

This app is designed to deploy for free on
[Streamlit Community Cloud](https://streamlit.io/cloud):

1. Push this project to a public (or private) GitHub repository --
   `secrets.toml` will not be included, since it's gitignored.
2. On Streamlit Community Cloud, create a new app pointing at `app.py`.
3. In the app's **Settings -> Secrets**, paste the same key you have in your
   local `secrets.toml`.
