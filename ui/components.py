"""Small reusable screen parts: KPI cards, pills, progress bars, tables."""

from datetime import datetime
import html as _html


def _esc(value):
    """Make any text safe to place inside HTML."""
    return _html.escape("" if value is None else str(value))


_KPI_STYLES = {
    "Total Documents": ("📄", "blue"), "Total Tasks": ("📋", "blue"),
    "Total Assignments": ("🗂️", "blue"), "Assigned Tasks": ("📌", "blue"),
    "In Progress": ("⏳", "blue"), "Completed": ("✅", "green"),
    "Approved": ("✅", "green"), "Extracted": ("🧾", "green"),
    "Pending": ("🕒", "orange"), "Pending Review": ("🕒", "orange"),
    "Waiting for review": ("🕒", "orange"), "Evidence Waiting Review": ("🕒", "orange"),
    "Overdue": ("⚠️", "red"), "Rejected": ("⛔", "red"),
    "Unassigned": ("👤", "grey"), "Awaiting Assignment": ("👤", "grey"),
    "Other Statuses": ("📎", "grey"), "Total Evidence": ("📎", "blue"),
    "Total Users": ("👥", "blue"), "Active Users": ("🟢", "green"),
    "Inactive Users": ("⚪", "grey"),
}


def kpi(col, label, value, sub=None, icon=None, tone=None):
    """A KPI card: label, big number, small note and an icon."""

    default_icon, default_tone = _KPI_STYLES.get(label, ("📊", "blue"))

    shown = (
        f"{value:,}"
        if isinstance(value, int) and not isinstance(value, bool)
        else value
    )

    sub_html = f'<div class="sub">{_esc(sub)}</div>' if sub else ""

    col.markdown(
        f'<div class="kpi tone-{tone or default_tone}">'
        f'<div><div class="label">{_esc(label)}</div>'
        f'<div class="value">{_esc(shown)}</div>{sub_html}</div>'
        f'<div class="icon">{icon or default_icon}</div></div>',
        unsafe_allow_html=True
    )


def pill(text_value, tone="grey"):
    return f'<span class="pill {tone}">{_esc(text_value)}</span>'


_STATUS_PILLS = {
    "COMPLETED": ("Completed", "green"), "IN_PROGRESS": ("In Progress", "blue"),
    "PENDING": ("Pending", "orange"), "UNASSIGNED": ("Unassigned", "grey"),
    "SUBMITTED": ("Waiting for review", "orange"), "APPROVED": ("Approved", "green"),
    "REJECTED": ("Changes requested", "red"), "EXTRACTED": ("Extracted", "green"),
    "UPLOADED": ("Uploaded", "blue"), "PENDING_REVIEW": ("Pending review", "orange"),
}


def status_pill(raw):

    label, tone = _STATUS_PILLS.get(
        str(raw or "").upper(),
        (str(raw or "-").replace("_", " ").title(), "grey")
    )

    return pill(label, tone)


def progress_row(name, percent, colour, pill_html=""):

    percent = max(0, min(100, int(round(percent))))

    return (
        f'<div class="prow"><div class="top"><span class="name">{_esc(name)}</span>'
        f'<span class="pct">{percent}%</span>{pill_html}</div>'
        f'<div class="pbar"><span style="width:{percent}%;background:{colour}"></span></div></div>'
    )


def alert_card(kind, title, message, when=None):

    when_html = f'<div class="d">{_esc(when)}</div>' if when else ""

    return (
        f'<div class="alert-card {kind}"><div class="t">{_esc(title)}</div>'
        f'<div class="m">{_esc(message)}</div>{when_html}</div>'
    )


def stepper_html(steps):
    """steps: list of (label, state); state is done, active, bad or todo."""

    parts = []

    for number, (label, state) in enumerate(steps, 1):
        mark = {"done": "✓", "active": "●", "bad": "✕"}.get(state, "○")
        parts.append(
            f'<div class="step {state}"><div class="n">Step {number}</div>'
            f'<div class="s">{mark} {_esc(label)}</div></div>'
        )

    return '<div class="stepper">' + "".join(parts) + "</div>"


def html_table(headers, rows):
    """rows: lists of cells that are already safe HTML (use _esc for text)."""

    head = "".join(f"<th>{_esc(h)}</th>" for h in headers)

    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows
    )

    return (
        '<div class="table-wrap"><table class="dt"><thead><tr>'
        f"{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def greeting(name):

    hour = datetime.now().hour

    part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"

    return f"Good {part}, {name}"


def _status_label(value):
    """Readable status with a coloured dot, e.g. 'EXTRACTED' -> '🟢 Extracted'."""
    key = str(value or "").upper()
    label = str(value or "-").replace("_", " ").title()

    if key in ("EXTRACTED", "APPROVED", "COMPLETED"):
        icon = "🟢"
    elif key in ("FAILED", "REJECTED", "ERROR", "UNASSIGNED"):
        icon = "🔴"
    elif key in ("UPLOADED", "PROCESSING", "IN_PROGRESS"):
        icon = "🔵"
    elif key in ("PENDING", "PENDING_REVIEW"):
        icon = "🟠"
    else:
        icon = "⚪"

    return f"{icon} {label}"


def _evidence_label(status):
    """Readable evidence review status with a coloured dot."""

    labels = {
        "SUBMITTED": "🟠 Waiting for review",
        "APPROVED": "🟢 Approved",
        "REJECTED": "🔴 Rejected"
    }

    return labels.get(status or "SUBMITTED", str(status))
