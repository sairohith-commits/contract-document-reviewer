import sys
import os
import fitz  # PyMuPDF


def extract_text_from_pdf(file_path: str) -> dict:
    """
    Extract text from every page of a PDF file.

    Args:
        file_path: Path to the PDF file.

    Returns:
        A dict with:
            "total_pages" (int)  — number of pages in the document
            "pages"       (list) — one entry per page with "page_number" and "text"
            "full_text"   (str)  — all pages joined with double newlines

    Raises:
        FileNotFoundError: If the file does not exist at the given path.
        ValueError:        If the file exists but is not a valid PDF.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"No file found at path: '{file_path}'")

    try:
        doc = fitz.open(file_path)
    except Exception as exc:
        raise ValueError(f"Could not open '{file_path}' as a PDF: {exc}") from exc

    pages = []
    for page_index in range(len(doc)):
        page = doc[page_index]
        text = page.get_text()
        pages.append({
            "page_number": page_index + 1,
            "text": text,
        })

    doc.close()

    full_text = "\n\n".join(p["text"] for p in pages)

    return {
        "total_pages": len(pages),
        "pages": pages,
        "full_text": full_text,
    }


def extract_sections(full_text: str) -> list[dict]:
    """
    Split contract full_text into labelled sections.

    Recognises headings like:
      SECTION 1 — SCOPE OF SERVICES
      Section 2. Term
      ARTICLE III. Confidentiality
      2.1  Payment Terms
      1.   Definitions

    Returns a list of dicts with keys:
        "section_number" (str)  — e.g. "Section 1", "2.1", "Article III"
        "title"          (str)  — heading text after the number, may be empty
        "text"           (str)  — full text of that section (including heading)
    """
    import re

    # Matches lines that look like section headings.
    # Group 1: the numeric/roman identifier
    # Group 2: optional title text on the same line
    HEADING_RE = re.compile(
        r"^(?:"
        r"(?:SECTION|Section|ARTICLE|Article)\s+(\d+(?:\.\d+)*|[IVXLC]+)\b"  # "Section 3" / "Article IV"
        r"|(\d+(?:\.\d+)+)\s"                                                   # "2.1 " (sub-clause)
        r"|(\d+)\.\s"                                                            # "3. " (top-level numbered)
        r")"
        r"[–\-]?\s*(.*)$",
        re.MULTILINE,
    )

    matches = list(HEADING_RE.finditer(full_text))

    if not matches:
        return [{
            "section_number": "Full Document",
            "title": "",
            "text": full_text.strip(),
        }]

    sections = []
    for i, match in enumerate(matches):
        # Derive the section identifier from whichever group matched
        num = match.group(1) or match.group(2) or match.group(3) or ""
        prefix = ""
        if match.group(1):
            # Was preceded by "Section" / "Article" — recover it from the raw text
            raw_prefix = full_text[match.start(): match.start() + 12].split(num)[0].strip()
            prefix = raw_prefix + " " if raw_prefix else ""
        section_number = f"{prefix}{num}".strip()

        title = (match.group(4) or "").strip(" \t-–—")

        # Text runs from this heading to the start of the next (or end of doc)
        text_start = match.start()
        text_end   = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        text       = full_text[text_start:text_end].strip()

        sections.append({
            "section_number": section_number,
            "title":          title,
            "text":           text,
        })

    return sections


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python pdf_parser.py <path_to_pdf>")
    else:
        path = sys.argv[1]
        result = extract_text_from_pdf(path)
        print(f"Total pages: {result['total_pages']}")
        print(f"\n--- Preview (first 500 characters) ---")
        print(result["full_text"][:500])
