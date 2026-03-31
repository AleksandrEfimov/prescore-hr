import io
import os
import tempfile

import pytest

from parser import extract_text_from_pdf, extract_text_from_pdf_bytes, parse_resume


class DummyPage:
    def __init__(self, text):
        self._text = text

    def extract_text(self):
        return self._text


class DummyPDF:
    def __init__(self, pages):
        self.pages = pages

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_extract_text_from_pdf_bytes_text_only(monkeypatch):
    dummy_pdf = DummyPDF([DummyPage("Hello world"), DummyPage("Second page")])

    def fake_open(file_obj):
        return dummy_pdf

    monkeypatch.setattr("parser.pdfplumber.open", fake_open)

    result = extract_text_from_pdf_bytes(b"fake-pdf")

    assert "Hello world" in result
    assert "Second page" in result


def test_extract_text_from_pdf_bytes_scanned(monkeypatch):
    dummy_pdf = DummyPDF([DummyPage(""), DummyPage("")])

    def fake_open(file_obj):
        return dummy_pdf

    monkeypatch.setattr("parser.pdfplumber.open", fake_open)
    monkeypatch.setattr("parser._ocr_page_from_pdf_bytes", lambda _, page_num: f"OCR page {page_num+1}")

    result = extract_text_from_pdf_bytes(b"fake-pdf")

    assert "OCR page 1" in result
    assert "OCR page 2" in result


def test_extract_text_from_pdf_bytes_mixed(monkeypatch):
    dummy_pdf = DummyPDF([DummyPage("Text page"), DummyPage("")])

    def fake_open(file_obj):
        return dummy_pdf

    monkeypatch.setattr("parser.pdfplumber.open", fake_open)
    monkeypatch.setattr("parser._ocr_page_from_pdf_bytes", lambda _, page_num: f"OCR page {page_num+1}")

    result = extract_text_from_pdf_bytes(b"fake-pdf")

    assert "Text page" in result
    assert "OCR page 2" in result


def test_extract_text_from_pdf_path(tmp_path, monkeypatch):
    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(b"fake-pdf")

    monkeypatch.setattr("parser.extract_text_from_pdf_bytes", lambda _data: "text from bytes")

    result = extract_text_from_pdf(str(pdf_path))

    assert result == "text from bytes"


def test_parse_resume_prefers_upload(monkeypatch):
    monkeypatch.setattr("parser.extract_text_from_pdf_bytes", lambda _: "uploaded text")

    result = parse_resume(b"dummy", "fallback")

    assert result == "uploaded text"


def test_parse_resume_fallback_if_empty_upload(monkeypatch):
    monkeypatch.setattr("parser.extract_text_from_pdf_bytes", lambda _: "")

    result = parse_resume(b"dummy", "fallback")

    assert result == ""
