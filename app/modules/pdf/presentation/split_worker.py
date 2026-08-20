from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from app.core.errors import AppError, OperationCancelled
from app.core.models import SplitJob


class SplitWorker(QObject):
    progress_changed = pyqtSignal(int)
    finished = pyqtSignal(list)
    failed = pyqtSignal(str)

    def __init__(self, service: object) -> None:
        super().__init__()
        self._service = service
        self._is_cancelled = False

    def cancel(self) -> None:
        self._is_cancelled = True

    @pyqtSlot(object)
    def run(self, job: SplitJob) -> None:
        try:
            files = self._service.split(job, self.progress_changed.emit, self._should_cancel)
            self.finished.emit([str(path) for path in files])
        except OperationCancelled:
            self.failed.emit("Proceso cancelado por el usuario")
        except AppError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:
            self.failed.emit(f"Error inesperado: {exc}")

    def _should_cancel(self) -> bool:
        return self._is_cancelled