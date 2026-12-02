"""Evidence helpers and the evidence review card, shared by officer and district administrator screens."""

from pathlib import Path

from sqlalchemy import text
import streamlit as st

from database.connection import engine
from modules.task_management import review_task_evidence
from project_paths import PROJECT_ROOT
from services.tracking import _assigned_officer_id, _short, log_audit, notify
from ui.components import _esc, status_pill, stepper_html


def _mark_new_evidence_as_submitted():
    """Evidence uploaded with a progress update is saved without a review
    status. Mark it as SUBMITTED so the District Administrator can review it."""

    try:
        with engine.begin() as conn:
            conn.execute(
                text("""
                    UPDATE task_updates
                    SET evidence_status = 'SUBMITTED'
                    WHERE evidence_path IS NOT NULL
                      AND evidence_status IS NULL
                """)
            )
    except Exception:
        pass


def _is_task_locked(assignment_id):
    """A task is locked once it is COMPLETED and its latest evidence
    has been APPROVED by the District Administrator."""

    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT ta.status, tu.evidence_status
                FROM task_assignments ta
                LEFT JOIN task_updates tu
                    ON tu.assignment_id = ta.assignment_id
                   AND tu.update_id = (
                       SELECT MAX(update_id)
                       FROM task_updates
                       WHERE assignment_id = ta.assignment_id
                         AND evidence_path IS NOT NULL
                   )
                WHERE ta.assignment_id = :a
            """),
            {"a": assignment_id}
        ).mappings().first()

    return bool(
        row
        and row["status"] == "COMPLETED"
        and row["evidence_status"] == "APPROVED"
    )


def _evidence_download_button(record, key):
    """Download button for an evidence file."""

    evidence_file = PROJECT_ROOT / record["evidence_path"]

    if evidence_file.exists():

        with open(evidence_file, "rb") as file:
            st.download_button(
                label="Download Evidence",
                data=file.read(),
                file_name=evidence_file.name,
                key=key,
                width="stretch"
            )

    else:

        st.warning("Evidence file could not be found.")


def render_evidence_card(user, record, mode, key_prefix):
    """mode is 'review' (District Administrator) or 'view' (officer)."""

    status = record["evidence_status"] or "SUBMITTED"

    st.markdown(
        '<div class="rev-head"><div class="rev-title">Review: '
        f'{_esc(_short(record["action_description"], 90))}</div>'
        f'{status_pill(status)}</div>',
        unsafe_allow_html=True
    )

    submitted_col, banner_col = st.columns([1, 1.3])

    with submitted_col:

        submitted_at = record.get("created_at") or record.get("submitted_at")

        when = (
            '<br><span style="color:#5B6B85;font-size:.8rem">'
            f'{_esc(submitted_at)}</span>'
            if submitted_at else ""
        )

        st.markdown(
            '<div class="proof"><div class="row"><span class="k">Submitted by'
            f'</span><span class="v"><b>{_esc(record["uploaded_by"])}</b>{when}'
            '</span></div></div>',
            unsafe_allow_html=True
        )

    with banner_col:

        if status == "APPROVED":
            kind, mark, title = "ok", "✓", "Verified"
            note = record.get("review_remarks") or "All proof items look good."
        elif status == "REJECTED":
            kind, mark, title = "bad", "✕", "Changes requested"
            note = record.get("review_remarks") or "Please correct and resubmit."
        else:
            kind, mark, title = "wait", "…", "Waiting for review"
            note = (
                "Please review the proof below and decide."
                if mode == "review"
                else "The District Administrator has not reviewed this yet."
            )

        st.markdown(
            f'<div class="banner {kind}"><div class="big">{mark}</div><div>'
            f'<div class="bt">{title}</div><div class="bs">{_esc(note)}</div>'
            '</div></div>',
            unsafe_allow_html=True
        )

    final_step = {
        "APPROVED": ("Approved and closed", "done"),
        "REJECTED": ("Changes requested", "bad")
    }.get(status, ("Approved and closed", "todo"))

    st.markdown(
        stepper_html([
            ("Work reported", "done"),
            ("Proof submitted", "done"),
            ("Under review", "active" if status == "SUBMITTED" else "done"),
            final_step
        ]),
        unsafe_allow_html=True
    )

    evidence_name = (
        Path(str(record["evidence_path"])).name
        if record.get("evidence_path") else "No file"
    )

    extension = Path(evidence_name).suffix.lower()

    file_icon = {
        ".pdf": "📄", ".docx": "📝", ".jpg": "🖼️",
        ".jpeg": "🖼️", ".png": "🖼️"
    }.get(extension, "📎")

    st.markdown(
        '<div class="proof"><div class="hd">Proof Summary</div>'
        '<div class="row"><span class="k">Government order</span>'
        f'<span class="v">{_esc(record["document_title"])}</span></div>'
        '<div class="row"><span class="k">Progress reported</span>'
        f'<span class="v">{status_pill(record["new_status"])}</span></div>'
        '<div class="row"><span class="k">Officer notes</span>'
        f'<span class="v">{_esc(record["remarks"] or "No notes")}</span></div>'
        '<div class="row"><span class="k">Evidence file</span>'
        f'<span class="v">{file_icon} {_esc(evidence_name)}</span></div></div>',
        unsafe_allow_html=True
    )

    if record.get("evidence_path"):

        evidence_file = PROJECT_ROOT / record["evidence_path"]

        if extension in (".jpg", ".jpeg", ".png") and evidence_file.exists():
            st.image(str(evidence_file), width=260)

        _evidence_download_button(
            record,
            f"{key_prefix}_download_{record['update_id']}"
        )

    if mode == "review" and status == "SUBMITTED":

        with st.form(key=f"{key_prefix}_review_{record['update_id']}"):

            review_remarks = st.text_area(
                "Manager Notes (optional for approval, required to request changes)",
                placeholder="Add a note before approving..."
            )

            reject_col, approve_col = st.columns(2)

            reject = reject_col.form_submit_button(
                "Request Changes",
                key=f"reject_ev_{record['update_id']}",
                width="stretch"
            )

            approve = approve_col.form_submit_button(
                "Approve & Close",
                key=f"approve_ev_{record['update_id']}",
                width="stretch"
            )

            if approve or reject:

                if reject and not review_remarks.strip():

                    st.error(
                        "Please add a note explaining what must be changed."
                    )

                else:

                    success, message = review_task_evidence(
                        user=user,
                        update_id=record["update_id"],
                        decision="APPROVED" if approve else "REJECTED",
                        review_remarks=review_remarks.strip()
                    )

                    if success:

                        decision_text = "APPROVED" if approve else "REJECTED"

                        log_audit(
                            user, f"EVIDENCE_{decision_text}", "evidence",
                            record["update_id"], review_remarks.strip() or None
                        )

                        notify(
                            [_assigned_officer_id(record["assignment_id"])],
                            "REVIEW",
                            "Your evidence for "
                            f"\"{_short(record['action_description'])}\" was "
                            f"{decision_text.lower()}."
                            + (
                                f" Remarks: {review_remarks.strip()}"
                                if review_remarks.strip() else ""
                            ),
                            record["assignment_id"]
                        )

                        st.session_state.admin_flash = ("success", message)

                        st.rerun()

                    else:

                        st.error(message)

    elif record.get("reviewed_at"):

        st.caption(f"Reviewed at: {record['reviewed_at']}")
