import pymupdf
import pytest

from app.core.errors import (
    InvalidPathError,
    OperationCancelled,
    PageOutOfRangeError,
    PdfOpenError,
)
from app.core.models import PageRange, SplitJob
from app.modules.pdf.application.pdf_split_service import PDFSplitService
from app.modules.pdf.infrastructure.pdf_splitter import PyMuPDFSplitter


def _make_pdf(tmp_path, pages: int, name: str = "doc.pdf"):
    path = tmp_path / name
    doc = pymupdf.open()
    for _ in range(pages):
        doc.new_page()
    doc.save(path)
    doc.close()
    return path


def _make_service():
    return PDFSplitService(PyMuPDFSplitter())


def _never_cancel() -> bool:
    return False


def test_get_page_count(tmp_path):
    source = _make_pdf(tmp_path, pages=7)
    service = _make_service()
    assert service.get_page_count(source) == 7


def test_get_page_count_rejects_missing_file(tmp_path):
    service = _make_service()
    with pytest.raises(InvalidPathError):
        service.get_page_count(tmp_path / "no_existe.pdf")


def test_get_page_count_rejects_non_pdf_extension(tmp_path):
    text_file = tmp_path / "nota.txt"
    text_file.write_text("hola")
    service = _make_service()
    with pytest.raises(InvalidPathError):
        service.get_page_count(text_file)


def test_get_page_count_rejects_corrupt_pdf(tmp_path):
    fake_pdf = tmp_path / "fake.pdf"
    fake_pdf.write_bytes(b"esto no es un pdf")
    service = _make_service()
    with pytest.raises(PdfOpenError):
        service.get_page_count(fake_pdf)


def test_split_all_pages_individually(tmp_path):
    source = _make_pdf(tmp_path, pages=5)
    service = _make_service()
    ranges = [PageRange(i, i) for i in range(1, 6)]
    job = SplitJob(source=source, dest_dir=tmp_path, page_ranges=tuple(ranges))
    progress: list[int] = []

    outputs = service.split(job, progress.append, _never_cancel)

    assert len(outputs) == 5
    assert sorted(p.name for p in outputs) == [
        "doc_p1.pdf", "doc_p2.pdf", "doc_p3.pdf", "doc_p4.pdf", "doc_p5.pdf",
    ]
    assert all(p.exists() for p in outputs)
    for output in outputs:
        with pymupdf.open(output) as out_doc:
            assert out_doc.page_count == 1
    assert progress[-1] == 100


def test_split_with_dynamic_padding(tmp_path):
    source = _make_pdf(tmp_path, pages=100, name="informe.pdf")
    service = _make_service()
    job = SplitJob(
        source=source,
        dest_dir=tmp_path,
        page_ranges=(PageRange(1, 3), PageRange(4, 4), PageRange(100, 100)),
    )

    outputs = service.split(job, lambda pct: None, _never_cancel)

    assert [p.name for p in outputs] == [
        "informe_p001_p003.pdf", "informe_p004.pdf", "informe_p100.pdf",
    ]
    with pymupdf.open(outputs[0]) as out_doc:
        assert out_doc.page_count == 3


def test_split_manual_ranges_single_padding(tmp_path):
    source = _make_pdf(tmp_path, pages=50, name="corto.pdf")
    service = _make_service()
    job = SplitJob(source=source, dest_dir=tmp_path, page_ranges=(PageRange(2, 9),))

    outputs = service.split(job, lambda pct: None, _never_cancel)

    assert outputs[0].name == "corto_p02_p09.pdf"


def test_collision_auto_numerates(tmp_path):
    source = _make_pdf(tmp_path, pages=3)
    service = _make_service()
    ranges = (PageRange(1, 1), PageRange(2, 2), PageRange(3, 3))
    job = SplitJob(source=source, dest_dir=tmp_path, page_ranges=ranges)

    first = service.split(job, lambda pct: None, _never_cancel)
    second = service.split(job, lambda pct: None, _never_cancel)

    assert len(second) == 3
    assert all(p.exists() for p in second)
    assert any("(2)" in p.name for p in second)
    assert not any(p.name in [f.name for f in first] for p in second)


def test_cancellation_removes_partial_files(tmp_path):
    source = _make_pdf(tmp_path, pages=10)
    service = _make_service()
    ranges = [PageRange(i, i) for i in range(1, 11)]
    job = SplitJob(source=source, dest_dir=tmp_path, page_ranges=tuple(ranges))

    pages_seen = {"count": 0}

    def cancel_after_two() -> bool:
        pages_seen["count"] += 1
        return pages_seen["count"] > 2

    with pytest.raises(OperationCancelled):
        service.split(job, lambda pct: None, cancel_after_two)

    assert list(tmp_path.glob("doc_p*.pdf")) == []


def test_range_exceeding_page_count_raises(tmp_path):
    source = _make_pdf(tmp_path, pages=5)
    service = _make_service()
    job = SplitJob(source=source, dest_dir=tmp_path, page_ranges=(PageRange(1, 8),))

    with pytest.raises(PageOutOfRangeError) as exc_info:
        service.split(job, lambda pct: None, _never_cancel)
    assert exc_info.value.total_pages == 5


def test_missing_dest_dir_raises(tmp_path):
    source = _make_pdf(tmp_path, pages=5)
    service = _make_service()
    job = SplitJob(
        source=source,
        dest_dir=tmp_path / "no_existe",
        page_ranges=(PageRange(1, 1),),
    )

    with pytest.raises(InvalidPathError):
        service.split(job, lambda pct: None, _never_cancel)