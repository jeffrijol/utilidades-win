from abc import ABC, abstractmethod
from pathlib import Path
from typing import Callable

import pymupdf

from app.core.errors import AppError, OperationCancelled, PageOutOfRangeError, PdfOpenError
from app.core.models import PageRange

ProgressCallback = Callable[[], None]
CancelCallback = Callable[[], bool]


class ISplitter(ABC):
    @abstractmethod
    def get_page_count(self, source: Path) -> int:
        pass

    @abstractmethod
    def split(
        self,
        source: Path,
        page_ranges: list[PageRange],
        dest_dir: Path,
        progress_cb: ProgressCallback,
        cancel_cb: CancelCallback,
    ) -> list[Path]:
        pass


class PyMuPDFSplitter(ISplitter):
    def get_page_count(self, source: Path) -> int:
        try:
            with pymupdf.open(source) as doc:
                return doc.page_count
        except Exception as exc:
            raise PdfOpenError(source) from exc

    def split(
        self,
        source: Path,
        page_ranges: list[PageRange],
        dest_dir: Path,
        progress_cb: ProgressCallback,
        cancel_cb: CancelCallback,
    ) -> list[Path]:
        try:
            with pymupdf.open(source) as source_doc:
                total_pages = source_doc.page_count
                self._validate_ranges(page_ranges, total_pages)
                return self._split_ranges(
                    source_doc, source.stem, page_ranges, dest_dir, total_pages, progress_cb, cancel_cb
                )
        except AppError:
            raise
        except Exception as exc:
            raise PdfOpenError(source) from exc

    def _validate_ranges(self, page_ranges: list[PageRange], total_pages: int) -> None:
        for page_range in page_ranges:
            if page_range.end > total_pages:
                raise PageOutOfRangeError(page_range, total_pages)

    def _split_ranges(
        self,
        source_doc: pymupdf.Document,
        base_name: str,
        page_ranges: list[PageRange],
        dest_dir: Path,
        total_pages: int,
        progress_cb: ProgressCallback,
        cancel_cb: CancelCallback,
    ) -> list[Path]:
        padding = len(str(total_pages))
        generated: list[Path] = []
        outputs: list[Path] = []

        for page_range in page_ranges:
            out_path = _unique_path(dest_dir / _range_filename(base_name, page_range, padding))
            new_doc = pymupdf.open()
            for page_index in range(page_range.start - 1, page_range.end):
                if cancel_cb():
                    self._cleanup(generated, new_doc)
                    raise OperationCancelled(generated)
                new_doc.insert_pdf(source_doc, from_page=page_index, to_page=page_index)
                progress_cb()
            new_doc.save(out_path)
            new_doc.close()
            generated.append(out_path)
            outputs.append(out_path)

        return outputs

    def _cleanup(self, generated: list[Path], open_doc: pymupdf.Document | None) -> None:
        if open_doc is not None:
            open_doc.close()
        for path in generated:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass


def _range_filename(base_name: str, page_range: PageRange, padding: int) -> str:
    start = str(page_range.start).zfill(padding)
    if page_range.start == page_range.end:
        return f"{base_name}_p{start}.pdf"
    end = str(page_range.end).zfill(padding)
    return f"{base_name}_p{start}_p{end}.pdf"


def _unique_path(path: Path) -> Path:
    candidate = path
    counter = 2
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}({counter}){path.suffix}")
        counter += 1
    return candidate