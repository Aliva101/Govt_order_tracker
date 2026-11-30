
from pathlib import Path

import pymupdf
from sqlalchemy import text

from database.connection import engine
from modules.authorization import require_role


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def extract_text_from_pdf(pdf_path):

    pdf_file = Path(pdf_path)

    if not pdf_file.exists():
        raise FileNotFoundError("PDF file not found.")

    document = pymupdf.open(pdf_file)

    extracted_text = []

    try:
        for page in document:
            page_text = page.get_text()
            extracted_text.append(page_text)

        final_text = "\n".join(extracted_text)

    finally:
        document.close()

    return final_text


def extract_and_save_document_text(document_id, user):

    # Step 1: Only State Administrator can perform extraction
    require_role(user, ["State Administrator"])

    # Step 2: Find the document in MySQL
    with engine.connect() as conn:

        document = conn.execute(
            text("""
                SELECT file_path
                FROM documents
                WHERE document_id = :document_id
            """),
            {"document_id": document_id}
        ).mappings().first()

    if not document:
        raise ValueError("Document not found.")

    # Step 3: Resolve the PDF file path
    stored_path = Path(document["file_path"])

    if stored_path.is_absolute():
        pdf_path = stored_path
    else:
        pdf_path = PROJECT_ROOT / stored_path

    # Step 4: Extract text from the PDF
    extracted_text = extract_text_from_pdf(pdf_path)

    if not extracted_text.strip():
        raise ValueError(
            "No selectable text found. OCR processing is required."
        )

    # Step 5: Save extracted text and update status
    with engine.begin() as conn:

        conn.execute(
            text("""
                UPDATE documents
                SET extracted_text = :extracted_text,
                    processing_status = 'EXTRACTED'
                WHERE document_id = :document_id
            """),
            {
                "extracted_text": extracted_text,
                "document_id": document_id
            }
        )

    return "PDF text extracted and saved successfully!"
