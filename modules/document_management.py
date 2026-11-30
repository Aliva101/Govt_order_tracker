
import uuid
from pathlib import Path

from sqlalchemy import text

from database.connection import engine
from modules.authorization import require_role


# =====================================================
# DOCUMENT STORAGE LOCATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DOCUMENT_STORAGE = PROJECT_ROOT / "storage" / "documents"


# =====================================================
# UPLOAD GOVERNMENT DOCUMENT
# =====================================================

def upload_document(
    user,
    uploaded_file,
    department_id,
    title,
    order_number=None,
    issuing_authority=None,
    category=None,
    issue_date=None
):

    # Step 1: Check user permission
    require_role(user, ["State Administrator"])

    # Step 2: Validate required information
    if not uploaded_file:
        raise ValueError("Please select a PDF file.")

    if not title or not title.strip():
        raise ValueError("Document title is required.")

    if not department_id:
        raise ValueError("Please select a department.")

    # Step 3: Validate PDF extension
    original_filename = Path(uploaded_file.name).name

    if Path(original_filename).suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are allowed.")

    # Step 4: Read uploaded file
    file_data = uploaded_file.getvalue()

    if not file_data:
        raise ValueError("The selected PDF is empty.")

    if len(file_data) > 20 * 1024 * 1024:
        raise ValueError("PDF size must not exceed 20 MB.")

    # Step 5: Create a unique filename
    unique_filename = f"{uuid.uuid4().hex}.pdf"

    # Step 6: Create storage folder if needed
    DOCUMENT_STORAGE.mkdir(parents=True, exist_ok=True)

    file_path = DOCUMENT_STORAGE / unique_filename

    # Step 7: Save the actual PDF
    file_path.write_bytes(file_data)

    # Step 8: Save document information in MySQL
    try:

        with engine.begin() as conn:

            conn.execute(
                text("""
                    INSERT INTO documents (
                        department_id,
                        uploaded_by,
                        title,
                        order_number,
                        issuing_authority,
                        category,
                        issue_date,
                        file_path,
                        file_type,
                        processing_status
                    )
                    VALUES (
                        :department_id,
                        :uploaded_by,
                        :title,
                        :order_number,
                        :issuing_authority,
                        :category,
                        :issue_date,
                        :file_path,
                        :file_type,
                        'UPLOADED'
                    )
                """),
                {
                    "department_id": department_id,
                    "uploaded_by": user["user_id"],
                    "title": title.strip(),
                    "order_number": order_number,
                    "issuing_authority": issuing_authority,
                    "category": category,
                    "issue_date": issue_date,
                    "file_path": str(
                        Path("storage") / "documents" / unique_filename
                    ),
                    "file_type": "PDF"
                }
            )

    except Exception:
        # Remove saved PDF if database insertion fails
        file_path.unlink(missing_ok=True)
        raise

    return "Government document uploaded successfully!"
def get_all_documents(user):

    # Only State Administrator can view uploaded documents for now
    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            document_id,
            title,
            order_number,
            issuing_authority,
            category,
            issue_date,
            upload_date,
            processing_status
        FROM documents
        ORDER BY upload_date DESC
    """)

    with engine.connect() as conn:
        result = conn.execute(query)

        documents = [dict(row) for row in result.mappings().all()]

    return documents

def get_document_extracted_text(user, document_id):

    # Only State Administrator can view extracted text for now
    require_role(user, ["State Administrator"])

    query = text("""
        SELECT
            document_id,
            title,
            extracted_text,
            processing_status
        FROM documents
        WHERE document_id = :document_id
    """)

    with engine.connect() as conn:
        result = conn.execute(
            query,
            {"document_id": document_id}
        ).mappings().first()

    if not result:
        raise ValueError("Document not found.")

    if not result["extracted_text"]:
        raise ValueError("No extracted text is available for this document.")

    return dict(result)

