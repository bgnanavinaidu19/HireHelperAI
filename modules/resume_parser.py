import re
import fitz  # PyMuPDF
from modules.config import logger


def clean_resume_text(raw_text):
    """
    Cleans and normalizes raw text extracted from PDF resumes.
    - Joins hyphenated line breaks (e.g., 'Devel-\nopment' -> 'Development').
    - Normalizes strange Unicode spaces and control characters.
    - Preserves structural paragraph breaks and section headers.
    """
    if not raw_text:
        return ""

    text = str(raw_text)

    # Replace null bytes and non-printable control characters (except linebreaks and tabs)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)

    # Fix hyphenated words broken across lines: e.g. "Develop-\nment" -> "Development"
    text = re.sub(r"(\w+)-\s*\n\s*(\w+)", r"\1\2", text)

    # Normalize double line breaks and clean excessive horizontal spaces per line
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    
    # Remove empty line clutter (keep maximum 2 consecutive newlines)
    cleaned_lines = []
    empty_count = 0
    for line in lines:
        if not line:
            empty_count += 1
            if empty_count <= 2:
                cleaned_lines.append("")
        else:
            empty_count = 0
            cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines).strip()
    return cleaned_text


def extract_text_from_pdf(pdf_source):
    """
    Extracts text from a PDF source (file path string or Streamlit UploadedFile)
    and applies text normalization and cleaning.
    """
    text = ""
    document = None

    try:
        # If a file path is passed
        if isinstance(pdf_source, str):
            document = fitz.open(pdf_source)
        # If an uploaded file is passed
        else:
            pdf_bytes = pdf_source.read()
            if hasattr(pdf_source, "seek"):
                pdf_source.seek(0)
            document = fitz.open(stream=pdf_bytes, filetype="pdf")

        for page in document:
            text += page.get_text() + "\n"

    except Exception as e:
        logger.error(f"Error extracting text from PDF source: {e}")
    finally:
        if document is not None:
            document.close()

    cleaned_text = clean_resume_text(text)
    return cleaned_text