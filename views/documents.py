"""Upload Documents page and Document Library page."""

import pandas as pd
from sqlalchemy import text
import streamlit as st

from database.connection import engine
from modules.document_management import (
    get_all_documents,
    get_document_extracted_text,
    upload_document
)
from services.document_processing import (
    get_documents_awaiting_ai,
    process_document
)
from services.tracking import log_audit
from ui.components import _status_label, kpi


def _documents_table(documents):
    """Turn document records into a clean table for display."""
    df = pd.DataFrame(documents)

    for column in ("issue_date", "upload_date"):
        df[column] = pd.to_datetime(
            df[column], errors="coerce"
        ).dt.strftime("%d %b %Y")

    df["processing_status"] = df["processing_status"].apply(_status_label)

    df = df[[
        "title", "order_number", "category",
        "issue_date", "upload_date", "processing_status"
    ]]

    df.columns = [
        "Document", "Order No.", "Category",
        "Issue Date", "Uploaded On", "Status"
    ]

    return df


def _processing_section(user):
    """List documents still waiting for AI extraction, with a Run button."""

    try:
        waiting = get_documents_awaiting_ai(user)
    except Exception as error:
        st.error(f"Unable to check documents: {error}")
        return

    if not waiting:
        return

    st.subheader("Waiting for AI extraction")

    st.caption(
        "Click Run to read the PDF and extract the order details. "
        "Documents whose extraction was rejected also appear here, so you "
        "can run the AI again. This can take a minute or two."
    )

    for record in waiting:

        info_col, button_col = st.columns([3, 1], vertical_alignment="center")

        info_col.write(
            f"**{record['title']}** "
            f"({record['order_number'] or 'no order number'})"
        )

        if button_col.button(
            "Run AI extraction",
            type="primary",
            width="stretch",
            key=f"process_{record['document_id']}"
        ):

            try:

                with st.spinner(
                    "Reading the PDF and extracting information with AI..."
                ):
                    process_document(user, record["document_id"])

                    log_audit(
                        user, "AI_EXTRACTION_COMPLETED", "document",
                        record["document_id"]
                    )

                st.session_state.upload_flash = (
                    "success",
                    "AI extraction complete. Open AI Review & Approval "
                    "to verify the extracted details."
                )

                st.rerun()

            except Exception as error:

                st.error(f"Extraction failed: {error}")


def document_upload_page(user):

    st.title("Upload Government Orders")

    st.caption("Upload PDF documents for AI extraction")

    flash = st.session_state.pop("upload_flash", None)

    if flash:
        getattr(st, flash[0])(flash[1])

    form_col, guide_col = st.columns([1.5, 1])

    with guide_col:

        st.info(
            "**Upload guidelines**\n\n"
            "- Use clear PDFs with selectable text (not photos or scans)\n"
            "- Enter the order number exactly as printed\n"
            "- Include all pages of the order\n"
            "- After upload, open **AI Review & Approval** to verify "
            "the extracted details"
        )

    with form_col:

        with st.form("document_upload_form"):

            title = st.text_input("Document Title")

            order_number = st.text_input("Order Number")

            issuing_authority = st.text_input("Issuing Authority")

            category = st.selectbox(
                "Document Category",
                [
                    "Government Order",
                    "Circular",
                    "Notification",
                    "Office Order",
                    "Other"
                ]
            )

            # Fetch departments from MySQL
            with engine.connect() as conn:
                departments = conn.execute(
                    text("""
                        SELECT department_id, department_name
                        FROM departments
                        ORDER BY department_name
                    """)
                ).mappings().all()

            department_options = {
                department["department_name"]: department["department_id"]
                for department in departments
            }

            selected_department = st.selectbox(
                "Department",
                list(department_options.keys())
            )

            issue_date = st.date_input("Issue Date")

            uploaded_file = st.file_uploader(
                "Select Government PDF",
                type=["pdf"]
            )

            submit = st.form_submit_button(
                "Upload Document",
                type="primary",
                width="stretch"
            )

            if submit:

                try:

                    result = upload_document(
                        user=user,
                        uploaded_file=uploaded_file,
                        department_id=department_options[selected_department],
                        title=title,
                        order_number=order_number,
                        issuing_authority=issuing_authority,
                        category=category,
                        issue_date=issue_date
                    )

                    st.success(result)

                    with engine.connect() as conn:
                        new_document_id = conn.execute(
                            text("""
                                SELECT document_id
                                FROM documents
                                WHERE uploaded_by = :u
                                ORDER BY document_id DESC
                                LIMIT 1
                            """),
                            {"u": user["user_id"]}
                        ).scalar_one()

                    log_audit(
                        user, "DOCUMENT_UPLOADED", "document",
                        new_document_id, title
                    )

                    try:

                        with st.spinner(
                            "Reading the PDF and extracting information "
                            "with AI. This can take a minute or two..."
                        ):
                            process_document(user, new_document_id)

                            log_audit(
                                user, "AI_EXTRACTION_COMPLETED", "document",
                                new_document_id
                            )

                        st.success(
                            "AI extraction complete. Open AI Review & "
                            "Approval to verify the extracted details."
                        )

                    except Exception as process_error:

                        st.warning(
                            "The document was uploaded, but AI extraction "
                            f"did not finish: {process_error} "
                            "You can retry from the list below."
                        )

                except Exception as e:

                    st.error(str(e))

    _processing_section(user)

    # ---------------------------------------------
    # RECENT UPLOADS
    # ---------------------------------------------

    st.subheader("Recent Uploads")

    try:

        recent = get_all_documents(user)[:5]

        if recent:

            st.dataframe(
                _documents_table(recent),
                hide_index=True,
                width="stretch"
            )

        else:

            st.info("No documents have been uploaded yet.")

    except Exception as e:

        st.error(f"Unable to load recent uploads: {e}")


def document_list_page(user):

    st.title("Document Library")

    st.caption("Search and manage all uploaded documents")

    try:

        documents = get_all_documents(user)

        if not documents:
            st.info("No documents have been uploaded yet.")
            return

        table_df = _documents_table(documents)

        # ---- Summary cards ----
        total_docs = len(table_df)
        extracted_docs = int(
            table_df["Status"].str.contains("Extracted").sum()
        )

        col1, col2, col3 = st.columns(3)
        kpi(col1, "Total Documents", total_docs)
        kpi(col2, "Extracted", extracted_docs)
        kpi(col3, "Other Statuses", total_docs - extracted_docs)

        # ---- Search and filters ----
        search_col, category_col, status_col = st.columns([2, 1, 1])

        with search_col:
            search_text = st.text_input(
                "Search",
                placeholder="Search by document name or order number...",
                key="library_search"
            ).strip().lower()

        with category_col:
            selected_category = st.selectbox(
                "Category",
                ["All Categories"] + sorted(
                    table_df["Category"].dropna().unique().tolist()
                ),
                key="library_category"
            )

        with status_col:
            selected_status = st.selectbox(
                "Status",
                ["All Statuses"] + sorted(
                    table_df["Status"].dropna().unique().tolist()
                ),
                key="library_status"
            )

        filtered_df = table_df.copy()

        if search_text:
            filtered_df = filtered_df[
                filtered_df["Document"].str.lower().str.contains(
                    search_text, na=False
                )
                | filtered_df["Order No."].astype(str).str.lower().str.contains(
                    search_text, na=False
                )
            ]

        if selected_category != "All Categories":
            filtered_df = filtered_df[
                filtered_df["Category"] == selected_category
            ]

        if selected_status != "All Statuses":
            filtered_df = filtered_df[
                filtered_df["Status"] == selected_status
            ]

        st.caption(
            f"Showing {len(filtered_df)} of {total_docs} documents"
        )

        st.dataframe(
            filtered_df,
            hide_index=True,
            width="stretch"
        )

        st.download_button(
            "Export list (CSV)",
            data=filtered_df.to_csv(index=False).encode("utf-8"),
            file_name="document_library.csv",
            mime="text/csv"
        )

        # ---- View extracted text ----
        st.divider()

        st.subheader("View Extracted Text")

        doc_options = {
            f"{doc['title']} ({doc['order_number'] or 'no order no.'})":
            doc["document_id"]
            for doc in documents
        }

        pick_col, button_col = st.columns([3, 1], vertical_alignment="bottom")

        with pick_col:
            chosen_label = st.selectbox(
                "Select a document",
                list(doc_options.keys()),
                key="library_doc_pick"
            )

        with button_col:
            if st.button("View text", type="primary", width="stretch"):
                st.session_state.selected_document_id = (
                    doc_options[chosen_label]
                )
                st.rerun()

        selected_id = st.session_state.selected_document_id

        if selected_id is not None:

            try:

                result = get_document_extracted_text(user, selected_id)

                with st.container(border=True):

                    st.subheader(result["title"])

                    st.caption(
                        "Processing status: "
                        f"{_status_label(result['processing_status'])}"
                    )

                    st.text_area(
                        "Extracted PDF Text",
                        value=result["extracted_text"],
                        height=400,
                        disabled=True
                    )

                    if st.button("Close extracted text"):
                        st.session_state.selected_document_id = None
                        st.rerun()

            except Exception as e:

                st.error(f"Unable to display extracted text: {e}")

    except Exception as e:

        st.error(f"Unable to load documents: {e}")
