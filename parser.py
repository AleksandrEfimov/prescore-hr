"""Утилиты для извлечения и очистки текста резюме."""

import io
import logging
import os
import re
from typing import Optional

import pdfplumber

try:
    import pytesseract
except ImportError:
    pytesseract = None  # type: ignore

try:
    from pdf2image import convert_from_bytes
except ImportError:
    convert_from_bytes = None  # type: ignore

MAX_TEXT_LENGTH = 6000
POPPLER_PATH = os.getenv("POPPLER_PATH")


def extract_text_from_pdf(path: str) -> str:
    """Извлекает текст из PDF-файла с поддержкой OCR, возвращает строку."""
    try:
        with open(path, "rb") as f:
            data = f.read()
        return extract_text_from_pdf_bytes(data)
    except Exception:
        logging.exception("Failed to read PDF file %s", path)
        return ""


def extract_text_from_pdf_bytes(binary_data: bytes) -> str:
    """Извлекает текст из PDF-байтов с поддержкой pdfplumber и OCR для пустых страниц."""
    try:
        with pdfplumber.open(io.BytesIO(binary_data)) as pdf:
            page_texts = []
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                if text.strip():
                    page_texts.append(text)
                else:
                    ocr_text = _ocr_page_from_pdf_bytes(binary_data, i)
                    page_texts.append(ocr_text)
            return "\n\n".join(page_texts).strip()
    except Exception:
        logging.exception("PDF parsing failed")
        return ""


def _ocr_page_from_pdf_bytes(binary_data: bytes, page_number: int) -> str:
    """Применяет OCR к отдельной странице PDF и возвращает распознанный текст."""
    if pytesseract is None or convert_from_bytes is None:
        logging.warning("OCR dependencies are not installed, skipping OCR for page %s", page_number + 1)
        return ""

    try:
        poppler_args = {"poppler_path": POPPLER_PATH} if POPPLER_PATH else {}
        images = convert_from_bytes(
            binary_data,
            first_page=page_number + 1,
            last_page=page_number + 1,
            dpi=300,
            **poppler_args,
        )
        if not images:
            logging.warning("PDF page %s could not be rendered as image for OCR", page_number + 1)
            return ""
        image = images[0]
        return _ocr_image(image)
    except Exception:
        logging.exception("OCR failed for page %s", page_number + 1)
        return ""


def _ocr_image(image) -> str:
    """Применяет Tesseract к PIL Image и возвращает текст."""
    if pytesseract is None:
        logging.warning("pytesseract is not installed")
        return ""

    try:
        raw_text = pytesseract.image_to_string(image, lang="rus+eng")
        return raw_text.strip()
    except Exception:
        logging.exception("pytesseract failed")
        return ""


def clean_text(text: str) -> str:
    """Нормализует пробельные символы и укорачивает текст."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned[:MAX_TEXT_LENGTH]


def parse_resume(uploaded_file: Optional[bytes], fallback_text: str) -> str:
    """Выбирает источник текста и возвращает очищенную строку."""
    if uploaded_file:
        text = extract_text_from_pdf_bytes(uploaded_file)
    else:
        text = fallback_text

    if not text:
        return ""

    return clean_text(text)
