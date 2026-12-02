"""AI Review & Approval page."""

import pandas as pd
import streamlit as st

from modules.extraction_management import (
    get_extraction_details,
    get_pending_extractions,
    save_reviewed_extraction,
    update_extraction_review_status
)
from services.task_generation import (
    _clean_deadlines,
    generate_tasks_and_assignments,
    get_approved_extractions_without_tasks
)
from services.tracking import log_audit


def _task_creation_section(user):
    """Approved documents whose tasks have not been created yet."""

    try:
        waiting = get_approved_extractions_without_tasks(user)
    except Exception as error:
        st.error(f"Unable to check approved documents: {error}")
        return

    if not waiting:
        return

    st.divider()

    st.subheader("Approved documents waiting for task creation")

    for record in waiting:

        info_col, button_col = st.columns([3, 1], vertical_alignment="center")

        info_col.write(
            f"**{record['document_title']}** "
            f"({record['order_number'] or 'no order number'})"
        )

        if button_col.button(
            "Create tasks",
            type="primary",
            width="stretch",
            key=f"create_tasks_{record['extraction_id']}"
        ):

            try:

                task_total, assignment_total = generate_tasks_and_assignments(
                    user,
                    record["extraction_id"]
                )

                st.session_state.review_flash = (
                    "success",
                    f"Created {task_total} task(s) and "
                    f"{assignment_total} district assignment(s)."
                )

                st.rerun()

            except Exception as error:

                st.error(str(error))


def ai_review_page(user):

    st.title("AI Review & Approval")

    st.caption("Review and verify extracted information")

    # Message saved before the page reloads (shown once)
    flash = st.session_state.pop("review_flash", None)

    if flash:
        getattr(st, flash[0])(flash[1])

    try:

        pending_records = get_pending_extractions(user)

        if not pending_records:
            st.success(
                "No pending AI extractions. All documents have been reviewed."
            )
            _task_creation_section(user)
            return

        list_col, detail_col = st.columns([1, 2])

        # ---------------------------------------------
        # LEFT: DOCUMENTS WAITING FOR REVIEW
        # ---------------------------------------------

        with list_col:

            st.markdown(
                f"**Waiting for review ({len(pending_records)})**"
            )

            list_df = pd.DataFrame([
                {
                    "ID": record["extraction_id"],
                    "Document": record["original_document_title"],
                    "Status": "🟠 Pending Review"
                }
                for record in pending_records
            ])

            event = st.dataframe(
                list_df,
                hide_index=True,
                width="stretch",
                on_select="rerun",
                selection_mode="single-row",
                key="review_list"
            )

            chosen_rows = event.selection.rows

            row_index = chosen_rows[0] if chosen_rows else 0
            row_index = min(row_index, len(pending_records) - 1)

            selected_id = pending_records[row_index]["extraction_id"]

            st.caption("Click a row to open that document.")

        # ---------------------------------------------
        # RIGHT: EXTRACTED INFORMATION
        # ---------------------------------------------

        with detail_col:

            details = get_extraction_details(user, selected_id)

            ai_data = details["extracted_content"]

            st.subheader(details["original_document_title"])

            st.caption(
                f"Order number: {details['original_order_number']}   |   "
                f"AI model: {details['model_version']}   |   "
                f"Status: {details['review_status']}"
            )

            important_fields = {
                "document_title": "Title",
                "order_number": "Order number",
                "issuing_authority": "Issuing authority",
                "issue_date": "Issue date",
                "deadline": "Deadline",
                "responsible_authority": "Responsible authority",
                "district_applicability": "District applicability",
                "required_actions": "Required actions"
            }

            missing_fields = [
                label for key, label in important_fields.items()
                if not ai_data.get(key)
                or (
                    isinstance(ai_data.get(key), str)
                    and not ai_data.get(key).strip()
                )
            ]

            if missing_fields:
                st.warning(
                    "The AI could not find: " + ", ".join(missing_fields)
                    + ". Please check the original PDF text and fill these "
                    "in if needed."
                )

            form_tab, text_tab = st.tabs(
                ["Review & Edit", "Original PDF Text"]
            )

            def to_text(value):

                if value is None:
                    return ""

                if isinstance(value, list):
                    return "\n".join(str(item) for item in value)

                return str(value)

            # ---------- Review and edit ----------
            with form_tab:

                with st.form(key=f"review_form_{selected_id}"):

                    document_title = st.text_input(
                        "Document Title",
                        value=to_text(ai_data.get("document_title"))
                    )

                    name_col, order_col = st.columns(2)

                    department = name_col.text_input(
                        "Department",
                        value=to_text(ai_data.get("department"))
                    )

                    order_number = order_col.text_input(
                        "Order Number",
                        value=to_text(ai_data.get("order_number"))
                    )

                    authority_col, date_col = st.columns(2)

                    issuing_authority = authority_col.text_input(
                        "Issuing Authority",
                        value=to_text(ai_data.get("issuing_authority"))
                    )

                    issue_date = date_col.text_input(
                        "Issue Date",
                        value=to_text(ai_data.get("issue_date"))
                    )

                    deadlines = st.text_area(
                        "Deadline (one per line)",
                        help="Labels are fine. When you save, the dates are "
                             "picked out and the latest date is used as the "
                             "order deadline.",
                        value=to_text(ai_data.get("deadline"))
                    )

                    responsible_authorities = st.text_area(
                        "Responsible Authorities (one per line)",
                        value=to_text(ai_data.get("responsible_authority"))
                    )

                    district_applicability = st.text_area(
                        "District Applicability",
                        help="Type ALL_DISTRICTS, or district names separated "
                             "by commas (for example: Puri).",
                        value=to_text(ai_data.get("district_applicability"))
                    )

                    required_actions = st.text_area(
                        "Required Actions (one per line)",
                        value=to_text(ai_data.get("required_actions")),
                        height=180
                    )

                    save_button = st.form_submit_button(
                        "Save Corrections",
                        width="stretch"
                    )

                if save_button:

                    reviewed_content = ai_data.copy()

                    reviewed_content.update({
                        "document_title": document_title.strip() or None,
                        "department": department.strip() or None,
                        "order_number": order_number.strip() or None,
                        "issuing_authority": issuing_authority.strip() or None,
                        "issue_date": issue_date.strip() or None,
                        "deadline": _clean_deadlines(deadlines.splitlines()),
                        "responsible_authority": [
                            item.strip()
                            for item in responsible_authorities.splitlines()
                            if item.strip()
                        ],
                        "district_applicability": (
                            district_applicability.strip() or None
                        ),
                        "required_actions": [
                            item.strip()
                            for item in required_actions.splitlines()
                            if item.strip()
                        ]
                    })

                    save_reviewed_extraction(
                        user,
                        selected_id,
                        reviewed_content
                    )

                    log_audit(
                        user, "EXTRACTION_CORRECTED", "extraction", selected_id
                    )

                    st.success("Corrections saved successfully.")

                    if deadlines.strip() and not _clean_deadlines(
                        deadlines.splitlines()
                    ):
                        st.warning(
                            "No valid date was found in the Deadline box, so "
                            "tasks will have no due date. Use a date such as "
                            "10 December 2026."
                        )

                # ---------- Final decision ----------
                st.info(
                    "Please verify and correct if needed, then save your "
                    "corrections. When you approve, tasks are created "
                    "automatically for the districts listed."
                )

                approve_col, reject_col = st.columns(2)

                with approve_col:

                    if st.button(
                        "Approve Extraction",
                        type="primary",
                        width="stretch",
                        key=f"approve_{selected_id}"
                    ):

                        try:

                            update_extraction_review_status(
                                user,
                                selected_id,
                                "APPROVED"
                            )

                        except Exception as error:

                            st.error(str(error))

                        else:

                            log_audit(
                                user, "EXTRACTION_APPROVED", "extraction",
                                selected_id
                            )

                            try:

                                task_total, assignment_total = (
                                    generate_tasks_and_assignments(
                                        user,
                                        selected_id
                                    )
                                )

                                st.session_state.review_flash = (
                                    "success",
                                    "Extraction approved. Created "
                                    f"{task_total} task(s) and "
                                    f"{assignment_total} district "
                                    "assignment(s)."
                                )

                            except Exception as error:

                                st.session_state.review_flash = (
                                    "warning",
                                    "Extraction approved, but tasks were "
                                    f"not created: {error} You can create "
                                    "them from the list at the bottom of "
                                    "this page."
                                )

                            st.rerun()

                with reject_col:

                    if st.button(
                        "Reject Extraction",
                        width="stretch",
                        key=f"reject_{selected_id}"
                    ):

                        update_extraction_review_status(
                            user,
                            selected_id,
                            "REJECTED"
                        )

                        log_audit(
                            user, "EXTRACTION_REJECTED", "extraction",
                            selected_id
                        )

                        st.session_state.review_flash = (
                            "warning",
                            "Extraction rejected."
                        )

                        st.rerun()

            # ---------- Original text ----------
            with text_tab:

                st.text_area(
                    "Original Document Text",
                    value=details["original_document_text"],
                    height=450,
                    disabled=True,
                    key=f"original_text_{selected_id}"
                )

        _task_creation_section(user)

    except Exception as error:

        st.error(f"Unable to load AI review page: {error}")
