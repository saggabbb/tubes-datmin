"""Unit tests for modules.file_reader."""

from __future__ import annotations

import os

import docx
from fpdf import FPDF
import pytest

from modules.file_reader import (
    FileReadError,
    UnsupportedFormatError,
    list_documents,
    read_document,
    read_document_bytes,
    read_docx,
    read_pdf,
    read_txt,
    scan_folder,
)


def _create_sample_pdf(path: str, text: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, text)
    pdf.output(path)


def _create_sample_docx(path: str, paragraphs: list[str]) -> None:
    document = docx.Document()
    for para in paragraphs:
        document.add_paragraph(para)
    document.save(path)


def test_read_pdf_valid(tmp_path) -> None:
    pdf_path = tmp_path / "berita.pdf"
    _create_sample_pdf(str(pdf_path), "Pemerintah mengumumkan kebijakan ekonomi digital terbaru.")

    text = read_pdf(str(pdf_path))
    assert "Pemerintah mengumumkan kebijakan ekonomi digital terbaru." in text


def test_read_docx_valid(tmp_path) -> None:
    docx_path = tmp_path / "berita.docx"
    _create_sample_docx(
        str(docx_path),
        ["Judul Berita Olahraga", "Tim nasional menang pada laga persahabatan."],
    )

    text = read_docx(str(docx_path))
    assert "Judul Berita Olahraga" in text
    assert "Tim nasional menang pada laga persahabatan." in text


def test_read_txt_valid_and_bom(tmp_path) -> None:
    txt_path = tmp_path / "berita.txt"
    txt_path.write_bytes("\ufeffBerita teknologi kecerdasan buatan.\r\nBaris kedua.".encode("utf-8"))

    text = read_txt(str(txt_path))
    assert text == "Berita teknologi kecerdasan buatan.\nBaris kedua."


def test_read_document_dispatcher_and_bytes(tmp_path) -> None:
    pdf_path = tmp_path / "a.pdf"
    docx_path = tmp_path / "b.docx"
    txt_path = tmp_path / "c.txt"
    _create_sample_pdf(str(pdf_path), "Konten PDF valid")
    _create_sample_docx(str(docx_path), ["Konten DOCX valid"])
    txt_path.write_text("Konten TXT valid", encoding="utf-8")

    assert "Konten PDF valid" in read_document(str(pdf_path))
    assert "Konten DOCX valid" in read_document(str(docx_path))
    assert read_document(str(txt_path)) == "Konten TXT valid"

    assert "Konten PDF valid" in read_document_bytes(pdf_path.read_bytes(), "upload.pdf")
    assert "Konten DOCX valid" in read_document_bytes(docx_path.read_bytes(), "upload.docx")
    assert read_document_bytes(txt_path.read_bytes(), "upload.txt") == "Konten TXT valid"


def test_corrupt_files_raise_file_read_error(tmp_path) -> None:
    bad_pdf = tmp_path / "rusak.pdf"
    bad_docx = tmp_path / "rusak.docx"
    bad_txt = tmp_path / "rusak.txt"

    bad_pdf.write_bytes(b"bukan file pdf yang valid")
    bad_docx.write_bytes(b"bukan arsip zip docx yang valid")
    bad_txt.write_bytes(b"\xff\xfe\x00\x00\x80\x81")

    with pytest.raises(FileReadError):
        read_pdf(str(bad_pdf))
    with pytest.raises(FileReadError):
        read_docx(str(bad_docx))
    with pytest.raises(FileReadError):
        read_txt(str(bad_txt))
    with pytest.raises(FileReadError):
        read_document_bytes(b"corrupt pdf", "rusak.pdf")


def test_file_not_found_errors(tmp_path) -> None:
    missing = str(tmp_path / "tidak_ada.txt")
    with pytest.raises(FileNotFoundError):
        read_txt(missing)
    with pytest.raises(FileNotFoundError):
        read_pdf(str(tmp_path / "tidak_ada.pdf"))
    with pytest.raises(FileNotFoundError):
        read_docx(str(tmp_path / "tidak_ada.docx"))
    with pytest.raises(FileNotFoundError):
        read_document(missing)
    with pytest.raises(FileNotFoundError):
        list_documents(str(tmp_path / "folder_kosong_tidak_ada"))


def test_unsupported_extension_and_list_documents(tmp_path) -> None:
    (tmp_path / "doc1.txt").write_text("Teks satu", encoding="utf-8")
    _create_sample_docx(str(tmp_path / "doc2.docx"), ["Teks dua"])
    _create_sample_pdf(str(tmp_path / "doc3.PDF"), "Teks tiga")
    unsupported = tmp_path / "laporan.doc"
    unsupported.write_text("Format lama", encoding="utf-8")
    (tmp_path / "catatan.csv").write_text("a,b,c", encoding="utf-8")
    (tmp_path / "subfolder").mkdir()

    valid = list_documents(str(tmp_path))
    assert valid == ["doc1.txt", "doc2.docx", "doc3.PDF"]

    scan = scan_folder(str(tmp_path))
    assert scan["valid_files"] == ["doc1.txt", "doc2.docx", "doc3.PDF"]
    assert scan["ignored_files"] == ["catatan.csv", "laporan.doc"]
    assert set(scan["file_metadata"].keys()) == {"doc1.txt", "doc2.docx", "doc3.PDF"}

    with pytest.raises(UnsupportedFormatError):
        read_document(str(unsupported))
    with pytest.raises(UnsupportedFormatError):
        read_document_bytes(b"abc", "laporan.doc")
