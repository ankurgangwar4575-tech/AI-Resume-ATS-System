import io
import logging

try:
    from weasyprint import HTML, CSS

    WEASYPRINT_INSTALLED = True
    WEASYPRINT_IMPORT_ERROR = None
except Exception as exc:
    WEASYPRINT_INSTALLED = False
    WEASYPRINT_IMPORT_ERROR = exc

logger = logging.getLogger("ats_resume_scorer")


def generate_combined_pdf(html_docs: dict[str, str]) -> bytes:
    if not WEASYPRINT_INSTALLED:
        raise RuntimeError(
            "WeasyPrint could not load. Install its required native libraries "
            "for Windows or use a supported runtime. "
            f"Import error: {WEASYPRINT_IMPORT_ERROR}"
        )

    documents = []

    for name, html_str in html_docs.items():
        doc = HTML(string=html_str).render()
        documents.append(doc)

    first_doc = documents[0]
    for other_doc in documents[1:]:
        for page in other_doc.pages:
            first_doc.pages.append(page)

    pdf_bytes = first_doc.write_pdf()
    return pdf_bytes
