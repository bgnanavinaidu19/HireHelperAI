import fitz  # PyMuPDF


def extract_text_from_pdf(pdf_source):
    """
    Extract text from a PDF.

    Parameters:
        pdf_source:
            - File path (str)
            - UploadedFile from Streamlit

    Returns:
        str: Extracted text
    """

    text = ""

    # If a file path is passed
    if isinstance(pdf_source, str):
        document = fitz.open(pdf_source)

    # If an uploaded file is passed
    else:
        pdf_bytes = pdf_source.read()
        document = fitz.open(stream=pdf_bytes, filetype="pdf")

    for page in document:
        text += page.get_text()

    document.close()

    return text