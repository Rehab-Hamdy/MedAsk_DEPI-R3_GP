# Text extraction service
# app/services/extractor.py
from pdfminer.high_level import extract_text
import pytesseract
from PIL import Image
import docx
import os

def extract_from_pdf(path: str):
    return extract_text(path)

def extract_from_docx(path: str):
    doc = docx.Document(path)
    return "\n".join([p.text for p in doc.paragraphs])

def extract_from_image(path: str):
    img = Image.open(path)
    return pytesseract.image_to_string(img)

def extract_text_auto(file_path: str):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        return extract_from_pdf(file_path)
    elif ext == ".docx":
        return extract_from_docx(file_path)
    elif ext in [".png", ".jpg", ".jpeg", ".bmp"]:
        return extract_from_image(file_path)
    elif ext == ".txt":
        with open(file_path, "r") as f:
            return f.read()
    else:
        raise ValueError(f"Unsupported file type: {ext}")
