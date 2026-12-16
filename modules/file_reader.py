"""Document reading and folder scanning utilities for PDF, DOCX, and TXT files."""

from __future__ import annotations

import io
import os
import re
from typing import Any, BinaryIO, Dict, List, Tuple
from zipfile import BadZipFile

import docx
from docx.opc.exceptions import PackageNotFoundError
import pdfplumber

SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".txt")


class FileReadError(ValueError):
    """Raised when a supported document exists but cannot be parsed."""


class UnsupportedFormatError(ValueError):
    """Raised when a document does not have a supported extension."""


def _normalize_pdf_text(text: str) -> str:
    """Normalize excess spaces and newlines extracted from PDFs while preserving paragraphs."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.split("\n")]
    joined = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", joined).strip()


def _extract_pdf_from_source(source: str | BinaryIO, label: str) -> str:
    try:
        pages_text: List[str] = []
        with pdfplumber.open(source) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text() or ""
                if extracted.strip():
                    pages_text.append(extracted)
        return _normalize_pdf_text("\n\n".join(pages_text))
    except FileNotFoundError:
        raise
    except Exception as exc:
        raise FileReadError(f"Gagal membaca file PDF '{label}': {exc}") from exc


def _extract_docx_from_source(source: str | BinaryIO, label: str) -> str:
    try:
        document = docx.Document(source)
        parts: List[str] = [
            para.text.strip()
            for para in document.paragraphs
            if para.text and para.text.strip()
        ]
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts).strip()
    except FileNotFoundError:
        raise
    except (PackageNotFoundError, BadZipFile, OSError, ValueError) as exc:
        raise FileReadError(f"Gagal membaca file DOCX '{label}': {exc}") from exc
    except Exception as exc:
        raise FileReadError(f"Gagal membaca file DOCX '{label}': {exc}") from exc


def _decode_txt_bytes(raw_bytes: bytes, label: str) -> str:
    if b"\x00" in raw_bytes and not raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise FileReadError(f"File TXT '{label}' terindikasi biner atau rusak.")

    encodings = ("utf-8-sig", "utf-16") if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig",)
    for encoding in encodings:
        try:
            text = raw_bytes.decode(encoding)
            if "\x00" in text:
                raise FileReadError(f"File TXT '{label}' mengandung karakter null dan tidak valid.")
            return text.replace("\r\n", "\n").replace("\r", "\n").strip()
        except UnicodeDecodeError as exc:
            raise FileReadError(f"File TXT '{label}' gagal didekode ({encoding}): {exc}") from exc

    raise FileReadError(f"File TXT '{label}' tidak dapat didekode.")


def list_documents(folder_path: str) -> List[str]:
    """Return sorted list of supported (.pdf, .docx, .txt) filenames in folder_path."""
    valid_files, _ = _partition_folder_entries(folder_path)
    return valid_files


def _partition_folder_entries(folder_path: str) -> Tuple[List[str], List[str]]:
    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Folder tidak ditemukan: '{folder_path}'")
    if not os.path.isdir(folder_path):
        raise NotADirectoryError(f"Path bukan direktori: '{folder_path}'")

    valid_files: List[str] = []
    ignored_files: List[str] = []

    for entry in sorted(os.listdir(folder_path)):
        full_path = os.path.join(folder_path, entry)
        if not os.path.isfile(full_path):
            continue
        if entry.startswith(".") or entry.startswith("~$"):
            continue
        ext = os.path.splitext(entry)[1].lower()
        if ext in SUPPORTED_EXTENSIONS:
            valid_files.append(entry)
        else:
            ignored_files.append(entry)

    return valid_files, ignored_files


def scan_folder(folder_path: str) -> Dict[str, Any]:
    """Scan folder for valid documents, ignored unsupported files, and file metadata."""
    valid_files, ignored_files = _partition_folder_entries(folder_path)
    file_metadata: Dict[str, Dict[str, Any]] = {}

    for filename in valid_files:
        full_path = os.path.join(folder_path, filename)
        stat = os.stat(full_path)
        file_metadata[filename] = {
            "size": int(stat.st_size),
            "mtime": float(stat.st_mtime),
            "ext": os.path.splitext(filename)[1].lower().lstrip("."),
        }

    return {
        "valid_files": valid_files,
        "ignored_files": ignored_files,
        "file_metadata": file_metadata,
    }


def read_pdf(file_path: str) -> str:
    """Extract and normalize text from a PDF file using pdfplumber."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File PDF tidak ditemukan: '{file_path}'")
    return _extract_pdf_from_source(file_path, file_path)


def read_docx(file_path: str) -> str:
    """Extract text from a DOCX file using python-docx."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File DOCX tidak ditemukan: '{file_path}'")
    return _extract_docx_from_source(file_path, file_path)


def read_txt(file_path: str) -> str:
    """Read plain UTF-8 text from a TXT file."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File TXT tidak ditemukan: '{file_path}'")
    try:
        with open(file_path, "rb") as handle:
            raw_bytes = handle.read()
    except OSError as exc:
        raise FileReadError(f"Gagal membuka file TXT '{file_path}': {exc}") from exc
    return _decode_txt_bytes(raw_bytes, file_path)


def read_document(file_path: str) -> str:
    """Dispatch document reading by extension (.pdf, .docx, .txt)."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File tidak ditemukan: '{file_path}'")

    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return read_pdf(file_path)
    if ext == ".docx":
        return read_docx(file_path)
    if ext == ".txt":
        return read_txt(file_path)
    raise UnsupportedFormatError(
        f"Ekstensi file '{ext or '(tanpa ekstensi)'}' tidak didukung untuk '{file_path}'."
    )


def read_document_bytes(file_bytes: bytes, filename: str) -> str:
    """Read an uploaded document in memory without persisting it to the corpus folder."""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        return _extract_pdf_from_source(io.BytesIO(file_bytes), filename)
    if ext == ".docx":
        return _extract_docx_from_source(io.BytesIO(file_bytes), filename)
    if ext == ".txt":
        return _decode_txt_bytes(file_bytes, filename)
    raise UnsupportedFormatError(
        f"Ekstensi file '{ext or '(tanpa ekstensi)'}' tidak didukung untuk '{filename}'."
    )
