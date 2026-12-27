"""PDF bytes -> one text per page, one line per printed line. Only the worker imports Docling."""
from io import BytesIO

MAX_PAGES = 200


class DoclingParser:
    def __init__(self):
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption

        options = PdfPipelineOptions(do_table_structure=False, generate_parsed_pages=True)
        self.converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})

    def parse(self, pdf: bytes) -> list[str]:
        from docling.datamodel.base_models import DocumentStream

        result = self.converter.convert(DocumentStream(name="upload.pdf", stream=BytesIO(pdf)), max_num_pages=MAX_PAGES)
        # Line cells, not document items: items merge "1. ... 2. ..." into one paragraph.
        return ["\n".join(c.text for c in page.parsed_page.textline_cells) if page.parsed_page else ""
                for page in sorted(result.pages, key=lambda p: p.page_no)]
