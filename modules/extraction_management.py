
import json

from sqlalchemy import text

from database.connection import engine
from modules.authorization import require_role


def save_ai_extraction(user, document_id, extracted_content):

    # Only State Administrator can save AI extraction
    require_role(user, ["State Administrator"])

    if not isinstance(extracted_content, dict):
        raise ValueError("Extracted content must be a dictionary.")

    if not extracted_content:
        raise ValueError("Extracted content cannot be empty.")

    # Convert Python dictionary into JSON
    json_content = json.dumps(
        extracted_content,
        ensure_ascii=False
    )

    query = text("""
        INSERT INTO extracted_data (
            document_id,
            extracted_content,
            model_version,
            review_status
        )
        VALUES (
            :document_id,
            :extracted_content,
            :model_version,
            :review_status
        )
    """)

    with engine.begin() as conn:

        # Check whether the original document exists
        document = conn.execute(
            text("""
                SELECT document_id
                FROM documents
                WHERE document_id = :document_id
            """),
            {"document_id": document_id}
        ).first()

        if not document:
            raise ValueError("Document not found.")

        result = conn.execute(
            query,
            {
                "document_id": document_id,
                "extracted_content": json_content,
                "model_version": "qwen2.5:3b",
                "review_status": "PENDING_REVIEW"
            }
        )

        extraction_id = result.lastrowid

    return extraction_id

def get_pending_extractions(user):

    # Only State Administrator can view pending AI extractions
    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            e.extraction_id,
            e.document_id,
            d.title AS original_document_title,
            d.order_number AS original_order_number,
            e.extracted_content,
            e.model_version,
            e.review_status,
            e.created_at
        FROM extracted_data e
        INNER JOIN documents d
            ON e.document_id = d.document_id
        WHERE e.review_status = 'PENDING_REVIEW'
        ORDER BY e.created_at DESC
    """)

    with engine.connect() as conn:
        result = conn.execute(query)
        records = result.mappings().all()

    extractions = []

    for record in records:
        extraction = dict(record)

        # Convert JSON string into Python dictionary if needed
        if isinstance(extraction["extracted_content"], str):
            extraction["extracted_content"] = json.loads(
                extraction["extracted_content"]
            )

        extractions.append(extraction)

    return extractions

def get_extraction_details(user, extraction_id):

    # Only State Administrator can view extraction details
    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            e.extraction_id,
            e.document_id,
            d.title AS original_document_title,
            d.order_number AS original_order_number,
            d.extracted_text AS original_document_text,
            e.extracted_content,
            e.model_version,
            e.review_status,
            e.created_at
        FROM extracted_data e
        INNER JOIN documents d
            ON e.document_id = d.document_id
        WHERE e.extraction_id = :extraction_id
    """)

    with engine.connect() as conn:
        result = conn.execute(
            query,
            {"extraction_id": extraction_id}
        ).mappings().first()

    if not result:
        raise ValueError("Extraction record not found.")

    extraction = dict(result)

    # Convert JSON string into Python dictionary if needed
    if isinstance(extraction["extracted_content"], str):
        extraction["extracted_content"] = json.loads(
            extraction["extracted_content"]
        )

    return extraction
def save_reviewed_extraction(user, extraction_id, reviewed_content):

    require_role(user, ["State Administrator"])

    if not isinstance(reviewed_content, dict) or not reviewed_content:
        raise ValueError("Reviewed content must be a non-empty dictionary.")

    json_content = json.dumps(reviewed_content, ensure_ascii=False)

    query = text("""
        UPDATE extracted_data
        SET reviewed_content = :reviewed_content
        WHERE extraction_id = :extraction_id
          AND review_status = 'PENDING_REVIEW'
    """)

    with engine.begin() as conn:
        result = conn.execute(
            query,
            {
                "reviewed_content": json_content,
                "extraction_id": extraction_id
            }
        )

        if result.rowcount == 0:
            raise ValueError(
                "Pending extraction not found or already reviewed."
            )

    return True

def update_extraction_review_status(
    user, extraction_id, status
):

    require_role(user, ["State Administrator"])

    if status not in ["APPROVED", "REJECTED"]:
        raise ValueError("Invalid review status.")

    query = text("""
        UPDATE extracted_data
        SET
            review_status = :status,
            reviewed_by = :reviewed_by,
            reviewed_at = CURRENT_TIMESTAMP
        WHERE extraction_id = :extraction_id
          AND review_status = 'PENDING_REVIEW'
          AND reviewed_content IS NOT NULL
    """)

    with engine.begin() as conn:
        result = conn.execute(
            query,
            {
                "status": status,
                "reviewed_by": user["user_id"],
                "extraction_id": extraction_id
            }
        )

        if result.rowcount == 0:
            raise ValueError(
                "Extraction not found, corrections not saved, "
                "or extraction already reviewed."
            )

    return True