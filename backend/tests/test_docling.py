"""Real Docling + OCR. Slow; downloads models on first run. Skip with: pytest -m "not slow"."""
from pathlib import Path

import pytest

SAMPLES = Path(__file__).resolve().parents[2] / "samples"


@pytest.fixture(scope="module")
def parser():
    from paperpilot.parser import DoclingParser

    return DoclingParser()


@pytest.mark.slow
def test_image_only_scan_is_read_by_ocr(parser):
    pages = parser.parse((SAMPLES / "os-paper-2024-scanned.pdf").read_bytes())
    assert len(pages) == 1
    assert "Belady" in pages[0] and "banker" in pages[0]


@pytest.mark.slow
def test_notes_keep_page_numbers(parser):
    pages = parser.parse((SAMPLES / "os-notes.pdf").read_bytes())
    assert len(pages) == 5
    assert "circular wait" in " ".join(pages[2].split())


@pytest.mark.slow
def test_corrupt_pdf_raises(parser):
    with pytest.raises(Exception):
        parser.parse(b"%PDF-1.4 garbage")
