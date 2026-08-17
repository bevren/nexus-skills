---
name: pdf-reader
description: Read and extract text from PDF files. Use this when the user asks to read, summarize, extract text from, or search inside a PDF document.
---

# PDF Reader

Extract readable text from PDF files using pypdf (installed automatically into the shared skill venv).

## Dependencies

This skill uses pypdf. It installs automatically on first use into ~/.nexus/skills-venv (see requirements.txt in this skill folder). If install fails, report the error and suggest alternatives.

## Steps

1. Find the target PDF path. It must be inside the workspace; if not, copy it in first with copy_path.
2. Run the bundled extractor with the skill venv interpreter:
   print(run_shell([skill_python_path(), '<skill-scripts>/extract_pdf_text.py', '<pdf-path>', '--max-chars', '20000']))

   Replace <skill-scripts> with this skill's absolute scripts dir and <pdf-path> with the actual PDF.
   Optionally add --pages A-B to limit extraction to a page range.
3. Read the extracted text and answer the user's question: summarize, quote, or search for specific content.

## Notes

- Digital/text PDFs extract cleanly. Scanned/image PDFs produce '(no text extracted ...)' - tell the user the PDF appears to be scanned images.
- Encrypted PDFs are detected; reader.decrypt('') handles empty-password PDFs.
- Multi-column or complex layouts may scramble text; if unusable, suggest pdftotext (poppler) or pdfplumber.
- Keep output bounded with --max-chars (default 20000) to avoid flooding context.
