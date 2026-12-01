# AI Government Order & Document Tracker

Streamlit application for the **School & Mass Education Department, Odisha**.
A State Administrator uploads a government order (PDF); a local AI model
extracts the actions, deadlines and applicable districts; the administrator
reviews and approves them; tasks are created for each district and tracked
until completion with evidence.

## Workflow

1. **Upload** - State Administrator uploads the PDF. Text extraction and AI
   extraction start automatically.
2. **Review** - On *AI Review & Approval* the administrator edits the extracted
   details and clicks *Save Corrections*.
3. **Approve or reject**
   - *Approve* creates the task and one assignment per applicable district.
     The first active District Department Officer of that district and
     department is assigned; otherwise the assignment is `UNASSIGNED`.
   - *Reject* returns the document to the *Waiting for AI extraction* list on
     the Upload page, where the AI can be run again.
4. **Progress** - District Department Officers update status and attach
   evidence. A task cannot be marked *Completed* without evidence.
5. **Verification** - The District Administrator approves or rejects the
   evidence. A completed task with approved evidence is locked.

## Requirements

- Python 3.10+
- MySQL 8.0 (InnoDB, utf8mb4)
- [Ollama](https://ollama.com) with the model used in
  `modules/ai_extraction.py`:

  ```
  ollama pull qwen2.5:3b
  ```

## Setup

```
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

Create a `.env` file in the project root (never commit it):

```
DB_HOST=localhost
DB_PORT=3306
DB_NAME=your_database
DB_USER=your_user
DB_PASSWORD=your_password
```

Create the database tables (see *Database* below), then create the first
State Administrator:

```
python -m database.create_admin
```

Run the application:

```
streamlit run app.py
```

## Database

The application expects these tables: `roles`, `users`, `states`, `districts`,
`departments`, `documents`, `extracted_data`, `tasks`, `task_assignments`,
`task_updates`, `audit_events` and `user_notifications`.

The table definitions are not stored in this repository yet. Export them from
your working database and commit the file as `database/schema.sql`:

```
mysqldump --no-data -u your_user -p your_database > database/schema.sql
```

The Audit Log and the alerts bell use `audit_events` and `user_notifications`.
Create them once with `database/tracking_tables.sql`, run as a database
administrator. Older `notifications` and `audit_logs` tables, if present, are
not used by the application.

## Roles

| Role | Access |
| --- | --- |
| State Administrator | Users, uploads, AI review, task assignments, dashboards, alerts, audit log |
| Department Officer | Read-only monitoring of the department across districts |
| District Administrator | District dashboard, evidence verification |
| District Department Officer | Own assigned tasks, progress, evidence |

## Current scope

School & Mass Education Department only. PDF upload only (no OCR yet).

## Tests

```
python -m pytest tests
```

The tests need a configured database and the `.env` file.
