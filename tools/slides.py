import fitz  


def extract_text(file_path: str) -> str:
    try:
        doc = fitz.open(file_path)
    except Exception as e:
        raise ValueError(f"Could not open PDF: {e}")

    if len(doc) == 0:
        raise ValueError("The PDF has no pages.")

    all_text = []
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text().strip()
        if text:  # skip blank or image-only slides
            all_text.append(f"--- Slide {page_num} ---\n{text}")

    doc.close()

    if not all_text:
        raise ValueError(
            "No text found in the PDF. "
            "Make sure it has selectable text, not just images."
        )

    return "\n\n".join(all_text)


def truncate(text: str, max_chars: int = 3000) -> str:
    if len(text) <= max_chars:
        return text

    half = max_chars // 2
    return (
        text[:half]
        + "\n\n[... middle slides trimmed to fit context ...]\n\n"
        + text[-half:]
    )