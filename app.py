"""
app.py
------
AI Invoice Intelligence & Analytics Platform

Streamlit app that turns an uploaded invoice/receipt image into structured
data using Gemini, then validates, analyzes, visualizes, and lets the user
question that data.

Run with:
    streamlit run app.py
"""

import json

import pandas as pd
import plotly.express as px
import streamlit as st

from PIL import Image

from utils.gemini_client import (
    get_client,
    extract_invoice_data,
    generate_insights,
    answer_invoice_question,
)

from utils.extraction import (
    parse_invoice_json,
    create_items_dataframe,
    validate_dataframe,
    items_to_text,
)

from utils.analytics import (
    calculate_metrics,
    category_summary,
    tax_analysis,
)


# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="AI Invoice Intelligence",
    page_icon="\U0001F9FE",
    layout="wide",
)


st.title(
    "\U0001F9FE AI Invoice Intelligence & Analytics"
)


st.caption(
    "Convert invoice and receipt images into structured data, analytics, "
    "and AI-powered business insights."
)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:

    st.header(
        "AI Invoice Intelligence"
    )

    st.markdown(
        "**Sections**\n"
        "- Upload & Extraction\n"
        "- Analytics\n"
        "- AI Insights\n"
        "- Data Quality\n"
        "- Ask AI\n"
    )

    st.divider()

    st.caption(
        "This is an analytical assistant, not a certified accounting tool. "
        "Always double-check extracted totals against the original document."
    )


# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------

for key in [
    "invoice_data",
    "items_df",
    "last_file_id",
    "insights_text",
]:

    if key not in st.session_state:
        st.session_state[key] = None


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------

uploaded_file = st.file_uploader(
    "Upload an invoice or receipt (JPG, JPEG, or PNG)",
    type=[
        "jpg",
        "jpeg",
        "png",
    ],
)


if uploaded_file is not None:

    col_img, col_info = st.columns(
        [1, 1]
    )

    image = Image.open(
        uploaded_file
    )

    with col_img:

        st.image(
            image,
            caption="Uploaded document",
            use_container_width=True,
        )

    with col_info:

        st.markdown(
            "**File details**"
        )

        st.write(
            f"- Name: `{uploaded_file.name}`"
        )

        st.write(
            f"- Type: `{uploaded_file.type}`"
        )

        st.write(
            f"- Dimensions: "
            f"{image.width} x {image.height} px"
        )

        analyze_clicked = st.button(
            "\U0001F50D Analyze Invoice",
            type="primary",
        )


    # -----------------------------------------------------------------------
    # Analyze invoice
    # -----------------------------------------------------------------------

    if analyze_clicked:

        # Reset previous results
        st.session_state["invoice_data"] = None
        st.session_state["items_df"] = None
        st.session_state["insights_text"] = None

        try:

            client = get_client()

        except RuntimeError as e:

            st.error(
                str(e)
            )

            st.stop()


        with st.spinner(
            "Gemini is reading the document..."
        ):

            try:

                raw_response = extract_invoice_data(
                    client,
                    image,
                )

            except Exception as e:

                st.error(
                    f"The Gemini API call failed: {e}"
                )

                st.stop()


            try:

                data = parse_invoice_json(
                    raw_response
                )

            except json.JSONDecodeError:

                st.error(
                    "Gemini's response could not be parsed as JSON. "
                    "This can happen with blurry images or unusual layouts."
                )

                with st.expander(
                    "View raw AI response"
                ):

                    st.code(
                        raw_response
                    )

                st.stop()


            df = create_items_dataframe(
                data
            )


            # Save extracted results
            st.session_state["invoice_data"] = data
            st.session_state["items_df"] = df


        st.success(
            "Invoice analyzed successfully."
        )


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------

if st.session_state["invoice_data"] is not None:

    data = st.session_state["invoice_data"]

    df = st.session_state["items_df"]


    # -----------------------------------------------------------------------
    # Currency
    # -----------------------------------------------------------------------

    currency = data.get(
        "currency",
        "Not readable",
    )

    if not currency:

        currency = "Not readable"


    # -----------------------------------------------------------------------
    # Tabs
    # -----------------------------------------------------------------------

    (
        tab_extract,
        tab_analytics,
        tab_insights,
        tab_quality,
        tab_ask,
    ) = st.tabs(
        [
            "\U0001F4C4 Extraction",
            "\U0001F4CA Analytics",
            "\U0001F916 AI Insights",
            "\U0001F50E Data Quality",
            "\U0001F4AC Ask AI",
        ]
    )


    # =======================================================================
    # EXTRACTION TAB
    # =======================================================================

    with tab_extract:

        st.subheader(
            "Extracted Invoice Information"
        )


        # ---------------------------------------------------------------
        # Currency information
        # ---------------------------------------------------------------

        if currency == "Not readable":

            st.warning(
                "\U0001F4B1 Currency could not be detected from the invoice."
            )

        else:

            st.success(
                f"\U0001F4B1 Detected Currency: {currency}"
            )


        # ---------------------------------------------------------------
        # Main invoice information
        # ---------------------------------------------------------------

        c1, c2, c3, c4 = st.columns(
            4
        )


        c1.metric(
            "Vendor",
            data.get(
                "vendor",
                "Unknown",
            ),
        )


        c2.metric(
            "Invoice Number",
            data.get(
                "invoice_number",
                "Unknown",
            ),
        )


        c3.metric(
            "Subtotal",
            f"{currency} "
            f"{float(data.get('subtotal', 0) or 0):,.2f}",
        )


        c4.metric(
            "Total",
            f"{currency} "
            f"{float(data.get('total', 0) or 0):,.2f}",
        )


        st.write(
            f"**Date:** "
            f"{data.get('date', 'Not available')}"
        )


        if data.get(
            "discount",
            0,
        ):

            st.write(
                f"**Discount:** "
                f"{currency} "
                f"{float(data.get('discount', 0)):,.2f}"
            )


        # ---------------------------------------------------------------
        # Line items
        # ---------------------------------------------------------------

        st.subheader(
            "Extracted Line Items"
        )


        if df.empty:

            st.info(
                "No line items were extracted from this document."
            )

        else:

            display_df = df.rename(
                columns={
                    "name": "Item",
                    "category": "Category",
                    "quantity": "Quantity",
                    "unit_price": "Unit Price",
                    "total_price": "Total Price",
                }
            )


            st.dataframe(
                display_df,
                use_container_width=True,
            )


            dl1, dl2 = st.columns(
                2
            )


            with dl1:

                st.download_button(
                    "\u2b07\ufe0f Download Extracted Data (CSV)",
                    data=df.to_csv(
                        index=False
                    ).encode("utf-8"),
                    file_name="invoice_data.csv",
                    mime="text/csv",
                )


            with dl2:

                st.download_button(
                    "\u2b07\ufe0f Download Raw JSON",
                    data=json.dumps(
                        data,
                        indent=2,
                    ).encode("utf-8"),
                    file_name="invoice_data.json",
                    mime="application/json",
                )


    # =======================================================================
    # ANALYTICS TAB
    # =======================================================================

    with tab_analytics:

        if df.empty:

            st.info(
                "No line items to analyze."
            )

        else:

            metrics = calculate_metrics(
                df
            )


            st.subheader(
                "Purchase Analytics"
            )


            c1, c2, c3, c4 = st.columns(
                4
            )


            c1.metric(
                "Total Spending",
                f"{currency} "
                f"{metrics['total_spending']:,.2f}",
            )


            c2.metric(
                "Items Purchased",
                metrics["total_quantity"],
            )


            c3.metric(
                "Average Item Value",
                f"{currency} "
                f"{metrics['average_item_value']:,.2f}",
            )


            c4.metric(
                "Most Expensive Item",
                metrics["highest_item"],
            )


            # ---------------------------------------------------------------
            # Tax
            # ---------------------------------------------------------------

            subtotal = float(
                data.get(
                    "subtotal",
                    0,
                ) or 0
            )


            tax = float(
                data.get(
                    "tax",
                    0,
                ) or 0
            )


            tax_pct = tax_analysis(
                subtotal,
                tax,
            )


            if tax_pct is not None:

                st.caption(
                    f"Tax rate: {tax_pct:.2f}% of subtotal"
                )


            # ---------------------------------------------------------------
            # Category summary
            # ---------------------------------------------------------------

            cat_summary = category_summary(
                df
            )


            st.subheader(
                "Spending by Category"
            )


            col_bar, col_pie = st.columns(
                2
            )


            with col_bar:

                fig_bar = px.bar(
                    cat_summary,
                    x="category",
                    y="amount",
                    labels={
                        "category": "Category",
                        "amount": f"Amount ({currency})",
                    },
                    title="Spending by Category",
                )


                st.plotly_chart(
                    fig_bar,
                    use_container_width=True,
                )


            with col_pie:

                fig_pie = px.pie(
                    cat_summary,
                    names="category",
                    values="amount",
                    title="Spending Distribution",
                )


                st.plotly_chart(
                    fig_pie,
                    use_container_width=True,
                )


            st.dataframe(
                cat_summary.rename(
                    columns={
                        "category": "Category",
                        "amount": "Amount",
                        "percentage": "% of Total",
                    }
                ).style.format(
                    {
                        "Amount": f"{currency} {{:.2f}}",
                        "% of Total": "{:.1f}%",
                    }
                ),
                use_container_width=True,
            )


    # =======================================================================
    # AI INSIGHTS TAB
    # =======================================================================

    with tab_insights:

        st.subheader(
            "AI Business Insights"
        )


        st.caption(
            "This sends only the structured data extracted above "
            "(not the original image) back to Gemini for interpretation."
        )


        if st.button(
            "Generate Insights"
        ):

            try:

                client = get_client()

            except RuntimeError as e:

                st.error(
                    str(e)
                )

                st.stop()


            with st.spinner(
                "Generating insights..."
            ):

                try:

                    items_text = items_to_text(
                        df
                    )


                    insights = generate_insights(
                        client,
                        data,
                        items_text,
                    )


                    st.session_state[
                        "insights_text"
                    ] = insights


                except Exception as e:

                    st.error(
                        f"The Gemini API call failed: {e}"
                    )


        if st.session_state.get(
            "insights_text"
        ):

            st.markdown(
                st.session_state[
                    "insights_text"
                ]
            )


    # =======================================================================
    # DATA QUALITY TAB
    # =======================================================================

    with tab_quality:

        st.subheader(
            "Data Quality"
        )


        subtotal = float(
            data.get(
                "subtotal",
                0,
            ) or 0
        )


        quality = validate_dataframe(
            df,
            subtotal,
        )


        c1, c2, c3 = st.columns(
            3
        )


        c1.metric(
            "Extracted Items",
            quality["item_count"],
        )


        c2.metric(
            "Missing Values",
            quality["missing_values"],
        )


        c3.metric(
            "Potential Duplicates",
            quality["duplicate_items"],
        )


        st.write(
            f"**Sum of line items:** "
            f"{currency} "
            f"{quality['item_sum']:,.2f}"
        )


        st.write(
            f"**Reported subtotal:** "
            f"{currency} "
            f"{quality['subtotal']:,.2f}"
        )


        st.write(
            f"**Difference:** "
            f"{currency} "
            f"{quality['difference']:,.2f}"
        )


        if quality[
            "arithmetic_check_passed"
        ]:

            st.success(
                "Arithmetic check: Passed"
            )

        else:

            st.warning(
                "Arithmetic check: Review required. This can happen because "
                "of taxes, fees, discounts, or a line item that wasn't "
                "readable -- it does not necessarily mean the invoice itself "
                "is wrong."
            )


        if quality[
            "invalid_numeric_rows"
        ] > 0:

            st.warning(
                f"{quality['invalid_numeric_rows']} row(s) have a zero or "
                "negative quantity/price and may need a manual check."
            )


    # =======================================================================
    # ASK AI TAB
    # =======================================================================

    with tab_ask:

        st.subheader(
            "Ask Your Invoice Data"
        )


        st.caption(
            "Examples: "
            "\"Which category has the highest spending?\", "
            "\"What was the most expensive item?\", "
            "\"What percentage of the bill was tax?\""
        )


        question = st.text_input(
            "Ask something about this invoice:"
        )


        if st.button(
            "Ask AI"
        ) and question:

            try:

                client = get_client()

            except RuntimeError as e:

                st.error(
                    str(e)
                )

                st.stop()


            with st.spinner(
                "Thinking..."
            ):

                try:

                    items_text = items_to_text(
                        df
                    )


                    answer = answer_invoice_question(
                        client,
                        data,
                        items_text,
                        question,
                    )


                    st.markdown(
                        answer
                    )


                except Exception as e:

                    st.error(
                        f"The Gemini API call failed: {e}"
                    )


# ---------------------------------------------------------------------------
# No invoice uploaded
# ---------------------------------------------------------------------------

else:

    st.info(
        "Upload an invoice or receipt image above, then click "
        "**Analyze Invoice** to begin."
    )