from pypdf import PdfReader
from typing import List
import pytesseract
import fitz
from PIL import Image
import io

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_text_from_pdf(file_path: str) -> List[str]:
    reader = PdfReader(file_path)
    pdf_doc = fitz.open(file_path)
    chunks = []
    current_chunk = ""

    for page_num, page in enumerate(reader.pages):
        text = page.extract_text()

        if not text or len(text.strip()) < 50:
            fitz_page = pdf_doc[page_num]
            mat = fitz.Matrix(2, 2)
            clip = fitz_page.get_pixmap(matrix=mat)
            img_data = clip.tobytes("png")
            image = Image.open(io.BytesIO(img_data))
            text = pytesseract.image_to_string(image)

        if not text or not text.strip():
            continue

        words = text.split()

        for word in words:
            current_chunk += word + " "

            if len(current_chunk.split()) >= 400:
                chunks.append(current_chunk.strip())
                current_chunk = ""

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    pdf_doc.close()
    return chunks