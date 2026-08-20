from pathlib import Path
from typing import Callable

from app.core.models import SplitJob
from app.modules.pdf.infrastructure.path_validator import validate_dest_dir, validate_source_file
from app.modules.pdf.infrastructure.pdf_splitter import ISplitter


class PDFSplitService:
    def __init__(self, splitter: ISplitter) -> None:
        self._splitter = splitter

    def get_page_count(self, source: Path) -> int:
        validate_source_file(source)
        return self._splitter.get_page_count(source)

    def validate_dest(self, dest_dir: Path) -> None:
        validate_dest_dir(dest_dir)

    def split(
        self,
        job: SplitJob,
        progress_cb: Callable[[int], None],
        cancel_cb: Callable[[], bool],
    ) -> list[Path]:
        validate_source_file(job.source)
        validate_dest_dir(job.dest_dir)

        expected_pages = sum(page_range.page_count for page_range in job.page_ranges)
        processed = 0

        def on_page_done() -> None:
            nonlocal processed
            processed += 1
            progress_cb(int(processed * 100 / expected_pages))

        return self._splitter.split(
            job.source, list(job.page_ranges), job.dest_dir, on_page_done, cancel_cb
        )