"""Reading a PDF and running the AI extraction for a document."""

from sqlalchemy import text

from database.connection import engine
from modules.authorization import require_role
from modules.document_management import get_document_extracted_text


def get_documents_awaiting_ai(user):
    """Documents that do not have an AI extraction yet."""

    require_role(user, ["State Administrator"])

    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT
                    d.document_id,
                    d.title,
                    d.order_number,
                    d.processing_status
                FROM documents d
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM extracted_data e
                    WHERE e.document_id = d.document_id
                      AND e.review_status <> 'REJECTED'
                )
                ORDER BY d.document_id DESC
            """)
        ).mappings().all()

    return [dict(row) for row in rows]


def process_document(user, document_id):
    """Read the PDF text, run the local AI, and save the result for review."""

    require_role(user, ["State Administrator"])

    # Imported here so the app still opens if the AI package has a problem
    from modules.pdf_extraction import extract_and_save_document_text
    from modules.ai_extraction import extract_information_with_ai
    from modules.extraction_management import save_ai_extraction

    with engine.connect() as conn:

        already = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM extracted_data
                WHERE document_id = :d
                  AND review_status <> 'REJECTED'
            """),
            {"d": document_id}
        ).scalar_one()

        stored_text = conn.execute(
            text("""
                SELECT extracted_text
                FROM documents
                WHERE document_id = :d
            """),
            {"d": document_id}
        ).scalar_one_or_none()

    if already:
        raise ValueError(
            "AI extraction has already been created for this document."
        )

    # Step 1: PDF text (skipped if it was already saved)
    if not stored_text or not str(stored_text).strip():
        extract_and_save_document_text(document_id, user)

    document_text = get_document_extracted_text(
        user,
        document_id
    )["extracted_text"]

    # Step 2: AI extraction (local Ollama model)
    ai_data = extract_information_with_ai(document_text)

    # Step 3: save for human review
    return save_ai_extraction(user, document_id, ai_data)
