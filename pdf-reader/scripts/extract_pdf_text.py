"""Extract text from a PDF using pypdf (installed into the shared skill venv)."""

import sys
from pathlib import Path


def extract_text(pdf_path: str, start_page: int = 1, end_page: int | None = None) -> str:
    """Extract text from a PDF. Pages are 1-based. Returns text joined by newlines."""
    from pypdf import PdfReader

    reader = PdfReader(pdf_path)
    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception:
            return "(PDF is encrypted; provide an unencrypted copy or the password.)"

    total = len(reader.pages)
    start = max(1, start_page)
    end = min(total, end_page if end_page else total)

    chunks = []
    for i in range(start - 1, end):
        try:
            page_text = reader.pages[i].extract_text() or ""
        except Exception:
            page_text = ""
        chunks.append(page_text.strip())
    return "\n\n".join(c for c in chunks if c).strip()


def main() -> int:
    args = [a for a in sys.argv[1:]]
    if not args:
        print("usage: python extract_pdf_text.py <file.pdf> [--max-chars N] [--pages A-B]", file=sys.stderr)
        return 2

    pdf_path = args[0]
    max_chars = -1
    start_page, end_page = 1, None

    if "--max-chars" in args:
        i = args.index("--max-chars")
        try:
            max_chars = int(args[i + 1])
        except (IndexError, ValueError):
            max_chars = -1

    if "--pages" in args:
        i = args.index("--pages")
        try:
            rng = args[i + 1].split("-")
            start_page = int(rng[0])
            if len(rng) > 1:
                end_page = int(rng[1])
        except (IndexError, ValueError):
            pass

    if not Path(pdf_path).exists():
        print(f"error: file not found: {pdf_path}", file=sys.stderr)
        return 1

    try:
        text = extract_text(pdf_path, start_page, end_page)
    except Exception as exc:
        print(f"error: failed to read PDF: {exc}", file=sys.stderr)
        return 1

    if not text:
        print("(no text extracted -- PDF may be scanned/image-based or contain no text layer)")
        return 0

    if max_chars > 0 and len(text) > max_chars:
        text = text[:max_chars] + "\n...[truncated]"
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
