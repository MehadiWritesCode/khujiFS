from pathlib import Path

SUPPORTED_EXTENSIONS = {"pdf", "txt", "md"}
MAX_TEXT_CHARS = 2_000_000  # safety limit on extracted text per file


def _read_text_file(path: Path) -> str:
    raw = path.read_bytes()
    # utf-8-sig strips a BOM if present; fall back to cp1252 for legacy files
    for encoding in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            return raw.decode(encoding)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return raw.decode("utf-8", errors="replace")


def _read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            # a single broken page should not fail the whole file
            pages.append("")
    return "\n".join(pages)


def extract_text(path: str | Path) -> str:
    """Return the text of a supported file, or an empty string."""
    path = Path(path)
    ext = path.suffix.lower().lstrip(".")
    if ext not in SUPPORTED_EXTENSIONS:
        return ""
    try:
        text = _read_pdf(path) if ext == "pdf" else _read_text_file(path)
    except Exception:
        return ""
    return text[:MAX_TEXT_CHARS]
