"""District Department Officer dashboard."""

import pandas as pd
import streamlit as st

from modules.task_management import (
    get_officer_assignments,
    get_task_evidence,
    resubmit_task_evidence,
    update_assignment_progress,
    upload_task_evidence
)
from project_paths import PROJECT_ROOT
from services.tracking import _short, _users_with_role, log_audit, notify
from ui.components import _evidence_label, _status_label, kpi
from views.evidence import (
    _is_task_locked,
    _mark_new_evidence_as_submitted,
    render_evidence_card
)


def district_department_officer_dashboard(user):

    _mark_new_evidence_as_submitted()

    flash = st.session_state.pop("officer_flash", None)

    if flash:
        getattr(st, flash[0])(flash[1])

    try:
        assignments = get_officer_assignments(user)
        evidence_records = get_task_evidence(user)
    except Exception as error:
        st.error(f"Unable to load your tasks: {error}")
        return

    # Latest evidence record for each task
    latest_records = {}

    for record in evidence_records:
        task_key = record["assignment_id"]
        if (
            task_key not in latest_records
            or record["update_id"] > latest_records[task_key]["update_id"]
        ):
            latest_records[task_key] = record

    rejected_count = sum(
        1 for record in latest_records.values()
        if (record["evidence_status"] or "SUBMITTED") == "REJECTED"
    )

    def count_status(name):
        return sum(1 for a in assignments if a["assignment_status"] == name)

    col1, col2, col3, col4 = st.columns(4)

    kpi(col1, "Assigned Tasks", len(assignments))
    kpi(col2, "Pending", count_status("PENDING"))
    kpi(col3, "In Progress", count_status("IN_PROGRESS"))
    kpi(col4, "Completed", count_status("COMPLETED"))

    if rejected_count:
        st.error(
            f"{rejected_count} evidence file(s) were rejected. Open the "
            "Submitted Evidence tab to correct and resubmit."
        )

    tasks_tab, evidence_tab = st.tabs(["My Tasks", "Submitted Evidence"])

    # ---------------------------------------------
    # MY TASKS
    # ---------------------------------------------

    with tasks_tab:

        if not assignments:

            st.info("No tasks have been assigned to you yet.")

        else:

            search_col, status_col = st.columns([2, 1])

            search_text = search_col.text_input(
                "Search",
                placeholder="Search by task or government order...",
                key="officer_task_search"
            ).strip().lower()

            selected_status = status_col.selectbox(
                "Status",
                ["All Statuses", "PENDING", "IN_PROGRESS", "COMPLETED"],
                format_func=lambda s: s.replace("_", " ").title(),
                key="officer_task_status"
            )

            filtered = [
                a for a in assignments
                if (
                    not search_text
                    or search_text in str(a["action_description"]).lower()
                    or search_text in str(a["document_title"]).lower()
                )
                and (
                    selected_status == "All Statuses"
                    or a["assignment_status"] == selected_status
                )
            ]

            if not filtered:

                st.info("No tasks match your filters.")

            else:

                task_df = pd.DataFrame([
                    {
                        "Task": a["action_description"],
                        "Government Order": a["document_title"],
                        "Due Date": str(a["due_date"]) if a["due_date"] else "Not specified",
                        "Status": _status_label(a["assignment_status"])
                    }
                    for a in filtered
                ])

                event = st.dataframe(
                    task_df,
                    hide_index=True,
                    width="stretch",
                    on_select="rerun",
                    selection_mode="single-row",
                    key="officer_tasks_table"
                )

                chosen = event.selection.rows

                if not chosen:

                    st.caption("Click a task to update its progress.")

                else:

                    task = filtered[min(chosen[0], len(filtered) - 1)]

                    with st.container(border=True):

                        st.subheader("Update Task Progress")

                        st.write("**Task:**", task["action_description"])

                        info1, info2, info3 = st.columns(3)

                        info1.write(
                            "**Order No.:** " + str(task["order_number"])
                        )
                        info2.write(
                            "**Due Date:** "
                            + str(task["due_date"] or "Not specified")
                        )
                        info3.write(
                            "**Current Status:** "
                            + _status_label(task["assignment_status"])
                        )

                        if _is_task_locked(task["assignment_id"]):

                            st.success(
                                "This task is completed and its evidence "
                                "has been approved by the District "
                                "Administrator. It is locked and cannot "
                                "be changed."
                            )

                        else:

                            status_options = ["PENDING", "IN_PROGRESS", "COMPLETED"]

                            current_index = (
                                status_options.index(task["assignment_status"])
                                if task["assignment_status"] in status_options
                                else 0
                            )

                            with st.form(
                                key=f"progress_form_{task['assignment_id']}"
                            ):

                                new_status = st.selectbox(
                                    "Update Status",
                                    options=status_options,
                                    index=current_index,
                                    format_func=lambda s: s.replace("_", " ").title()
                                )

                                remarks = st.text_area(
                                    "Progress Remarks",
                                    placeholder=(
                                        "Describe the work completed "
                                        "or progress made..."
                                    )
                                )

                                uploaded_evidence = st.file_uploader(
                                    "Attach Evidence (required to mark as Completed)",
                                    type=["pdf", "docx", "jpg", "jpeg", "png"],
                                    key=f"evidence_{task['assignment_id']}"
                                )

                                submit_update = st.form_submit_button(
                                    "Submit Progress",
                                    type="primary",
                                    width="stretch"
                                )

                                if submit_update:

                                    try:

                                        evidence_path = None  # set first, so the cleanup below can use it
                                        existing_evidence = latest_records.get(task["assignment_id"])

                                        evidence_on_file = bool(existing_evidence) and (
                                            existing_evidence["evidence_status"] or "SUBMITTED"
                                        ) in ("SUBMITTED", "APPROVED")

                                        if (
                                            new_status == "COMPLETED"
                                            and uploaded_evidence is None
                                            and not evidence_on_file
                                        ):
                                            raise ValueError(
                                                "Please attach evidence before marking the task "
                                                "as completed."
                                            )

                                        evidence_path = None

                                        if uploaded_evidence is not None:
                                            evidence_path = upload_task_evidence(
                                                user,
                                                task["assignment_id"],
                                                uploaded_evidence
                                            )

                                        result = update_assignment_progress(
                                            user=user,
                                            assignment_id=task["assignment_id"],
                                            new_status=new_status,
                                            remarks=remarks,
                                            evidence_path=evidence_path
                                        )

                                        _mark_new_evidence_as_submitted()

                                        log_audit(
                                            user, "TASK_STATUS_UPDATED", "assignment",
                                            task["assignment_id"], f"Status set to {new_status}"
                                        )

                                        if evidence_path:

                                            log_audit(
                                                user, "EVIDENCE_SUBMITTED", "assignment",
                                                task["assignment_id"]
                                            )

                                            notify(
                                                _users_with_role(
                                                    "District Administrator",
                                                    district_id=user["district_id"]
                                                ),
                                                "EVIDENCE",
                                                "Evidence submitted for "
                                                f"\"{_short(task['action_description'])}\" by "
                                                f"{user['full_name']}. Waiting for your review.",
                                                task["assignment_id"]
                                            )

                                        st.session_state.officer_flash = (
                                            "success",
                                            result
                                        )

                                        st.rerun()

                                    except Exception as error:

                                        # Do not keep an evidence file that was never saved to the task
                                        if evidence_path:
                                            (PROJECT_ROOT / evidence_path).unlink(
                                                missing_ok=True
                                            )

                                        st.error(str(error))

    # ---------------------------------------------
    # SUBMITTED EVIDENCE
    # ---------------------------------------------

    with evidence_tab:

        if not evidence_records:

            st.info("No evidence has been submitted yet.")

        else:

            records = sorted(
                evidence_records,
                key=lambda r: r["update_id"],
                reverse=True
            )

            evidence_df = pd.DataFrame([
                {
                    "Task": r["action_description"],
                    "Progress": str(r["new_status"]).replace("_", " ").title(),
                    "Review Status": _evidence_label(r["evidence_status"]),
                    "Review Remarks": r["review_remarks"] or "-"
                }
                for r in records
            ])

            event = st.dataframe(
                evidence_df,
                hide_index=True,
                width="stretch",
                on_select="rerun",
                selection_mode="single-row",
                key="officer_evidence_table"
            )

            chosen = event.selection.rows

            if not chosen:

                st.caption("Click a row to see details.")

            else:

                record = records[min(chosen[0], len(records) - 1)]

                status = record["evidence_status"] or "SUBMITTED"

                with st.container(border=True):

                    render_evidence_card(user, record, "view", "officer")

                    latest_record = latest_records[record["assignment_id"]]

                    if (
                        record["update_id"] == latest_record["update_id"]
                        and status == "REJECTED"
                    ):

                        st.warning(
                            "Please correct the issues mentioned by the "
                            "District Administrator."
                        )

                        with st.form(
                            key=f"resubmit_evidence_{record['assignment_id']}"
                        ):

                            st.write("**Upload Corrected Evidence**")

                            corrected_file = st.file_uploader(
                                "Select corrected evidence",
                                type=["pdf", "docx", "jpg", "jpeg", "png"],
                                key=f"corrected_file_{record['assignment_id']}"
                            )

                            resubmission_remarks = st.text_area(
                                "Resubmission Remarks",
                                placeholder=(
                                    "Explain what corrections you have made..."
                                ),
                                key=f"resubmission_remarks_{record['assignment_id']}"
                            )

                            submit_correction = st.form_submit_button(
                                "Resubmit Evidence",
                                type="primary",
                                width="stretch"
                            )

                            if submit_correction:

                                if not corrected_file:

                                    st.error(
                                        "Please select a corrected evidence file."
                                    )

                                elif not resubmission_remarks.strip():

                                    st.error(
                                        "Please provide resubmission remarks."
                                    )

                                else:

                                    try:

                                        message = resubmit_task_evidence(
                                            user=user,
                                            assignment_id=record["assignment_id"],
                                            uploaded_file=corrected_file,
                                            remarks=resubmission_remarks
                                        )

                                        log_audit(
                                            user, "EVIDENCE_RESUBMITTED", "assignment",
                                            record["assignment_id"]
                                        )

                                        notify(
                                            _users_with_role(
                                                "District Administrator",
                                                district_id=user["district_id"]
                                            ),
                                            "EVIDENCE",
                                            "Corrected evidence submitted for "
                                            f"\"{_short(record['action_description'])}\". "
                                            "Waiting for your review.",
                                            record["assignment_id"]
                                        )

                                        st.session_state.officer_flash = (
                                            "success",
                                            message
                                        )

                                        st.rerun()

                                    except Exception as error:

                                        st.error(
                                            f"Evidence resubmission failed: {error}"
                                        )
