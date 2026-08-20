from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from app.core.errors import AppError, InvalidRangeError
from app.core.models import PageRange, SplitJob
from app.modules.pdf.application.range_parser import parse_ranges
from app.modules.pdf.presentation.split_worker import SplitWorker


class SplitView(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, pdf_service: object) -> None:
        super().__init__()
        self._service = pdf_service
        self._source_path: Path | None = None
        self._dest_dir: Path | None = None
        self._page_count: int = 0
        self._thread: QThread | None = None
        self._worker: SplitWorker | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        title = QLabel("Dividir PDF")
        title.setObjectName("PageTitle")
        hint = QLabel("Selecciona un archivo y el método de división")
        hint.setObjectName("SectionHint")

        back_button = QPushButton("← Volver")
        back_button.clicked.connect(self.back_requested.emit)

        top_bar = QHBoxLayout()
        top_bar.addWidget(back_button)
        top_bar.addStretch(1)
        top_bar.addWidget(title)
        top_bar.addStretch(1)

        self._select_button = QPushButton("Seleccionar archivo PDF...")
        self._select_button.clicked.connect(self._select_source)
        self._file_label = QLabel("Ningún archivo seleccionado")
        self._file_label.setObjectName("FilePathLabel")

        source_row = QHBoxLayout()
        source_row.addWidget(self._select_button)
        source_row.addWidget(self._file_label, 1)

        self._radio_all = QRadioButton("Separar todas las páginas (un PDF por página)")
        self._radio_all.setChecked(True)
        self._radio_all.toggled.connect(self._on_method_toggled)
        self._radio_ranges = QRadioButton("Rangos personalizados")
        self._radio_ranges.toggled.connect(self._on_method_toggled)
        self._ranges_input = QLineEdit()
        self._ranges_input.setPlaceholderText("Ej.: 1-3, 4, 5")
        self._ranges_input.setEnabled(False)
        self._ranges_error = QLabel("")
        self._ranges_error.setObjectName("ErrorLabel")

        self._dest_button = QPushButton("Elegir carpeta de destino...")
        self._dest_button.clicked.connect(self._select_dest)
        self._dest_label = QLabel("Se usará la carpeta del archivo origen por defecto")
        self._dest_label.setObjectName("DestPathLabel")

        dest_row = QHBoxLayout()
        dest_row.addWidget(self._dest_button)
        dest_row.addWidget(self._dest_label, 1)

        self._run_button = QPushButton("Ejecutar División")
        self._run_button.setObjectName("AccentButton")
        self._run_button.setEnabled(False)
        self._run_button.clicked.connect(self._start_split)
        self._cancel_button = QPushButton("Cancelar")
        self._cancel_button.setObjectName("CancelButton")
        self._cancel_button.setEnabled(False)
        self._cancel_button.clicked.connect(self._cancel_split)

        actions_row = QHBoxLayout()
        actions_row.addWidget(self._run_button)
        actions_row.addWidget(self._cancel_button)
        actions_row.addStretch(1)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        self._progress.setVisible(False)

        self._status_label = QLabel("")
        self._status_label.setObjectName("SuccessLabel")
        self._status_label.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.addLayout(top_bar)
        layout.addSpacing(24)
        layout.addWidget(hint)
        layout.addSpacing(16)
        layout.addLayout(source_row)
        layout.addSpacing(12)
        layout.addWidget(self._radio_all)
        layout.addWidget(self._radio_ranges)
        layout.addWidget(self._ranges_input)
        layout.addWidget(self._ranges_error)
        layout.addSpacing(12)
        layout.addLayout(dest_row)
        layout.addSpacing(16)
        layout.addLayout(actions_row)
        layout.addSpacing(8)
        layout.addWidget(self._progress)
        layout.addWidget(self._status_label)
        layout.addStretch(1)

    def _on_method_toggled(self) -> None:
        self._ranges_input.setEnabled(self._radio_ranges.isChecked())
        self._ranges_error.setText("")
        self._status_label.setText("")

    def _select_source(self) -> None:
        path_text, _ = QFileDialog.getOpenFileName(self, "Seleccionar PDF", "", "Archivos PDF (*.pdf)")
        if not path_text:
            return
        path = Path(path_text)
        try:
            self._page_count = self._service.get_page_count(path)
        except AppError as exc:
            QMessageBox.critical(self, "Error", str(exc))
            self._file_label.setText("Ningún archivo seleccionado")
            self._source_path = None
            self._run_button.setEnabled(False)
            return
        self._source_path = path
        self._file_label.setText(f"{path.name} — {self._page_count} páginas")
        if self._dest_dir is None:
            self._dest_dir = path.parent
            self._dest_label.setText(str(path.parent))
        self._run_button.setEnabled(True)
        self._status_label.setText("")

    def _select_dest(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Elegir carpeta de destino")
        if not folder:
            return
        self._dest_dir = Path(folder)
        self._dest_label.setText(folder)
        self._status_label.setText("")

    def _build_ranges(self) -> list[PageRange]:
        if self._radio_all.isChecked():
            return [PageRange(i, i) for i in range(1, self._page_count + 1)]
        text = self._ranges_input.text().strip()
        try:
            return parse_ranges(text)
        except InvalidRangeError as exc:
            self._ranges_error.setText(str(exc))
            return []
        except AppError as exc:
            self._ranges_error.setText(str(exc))
            return []

    def _start_split(self) -> None:
        if self._source_path is None:
            return
        try:
            self._service.validate_dest(self._dest_dir)
        except AppError as exc:
            QMessageBox.critical(self, "Error", str(exc))
            return

        ranges = self._build_ranges()
        if not ranges:
            return

        self._set_running(True)
        self._status_label.setText("")
        self._progress.setValue(0)
        self._progress.setVisible(True)

        job = SplitJob(source=self._source_path, dest_dir=self._dest_dir, page_ranges=tuple(ranges))

        self._worker = SplitWorker(self._service)
        self._thread = QThread(self)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(lambda: self._worker.run(job))
        self._worker.progress_changed.connect(self._progress.setValue)
        self._worker.finished.connect(self._on_success)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.start()

    def _cancel_split(self) -> None:
        if self._worker is not None:
            self._worker.cancel()

    def _set_running(self, running: bool) -> None:
        self._run_button.setEnabled(not running)
        self._cancel_button.setEnabled(running)
        self._select_button.setEnabled(not running)
        self._dest_button.setEnabled(not running)
        self._radio_all.setEnabled(not running)
        self._radio_ranges.setEnabled(not running)
        self._ranges_input.setEnabled(not running and self._radio_ranges.isChecked())

    def _on_success(self, files: list[str]) -> None:
        self._progress.setValue(100)
        count = len(files)
        names = ", ".join(Path(f).name for f in files)
        self._status_label.setText(
            f"Listo: se generaron {count} archivo{'s' if count != 1 else ''} en "
            f"{self._dest_dir}:\n{names}"
        )

    def _on_failed(self, message: str) -> None:
        self._progress.setVisible(False)
        if message == "Proceso cancelado por el usuario":
            QMessageBox.warning(self, "Cancelado", message)
        else:
            QMessageBox.critical(self, "Error", message)

    def _on_thread_finished(self) -> None:
        self._set_running(False)
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None
        if self._thread is not None:
            self._thread.deleteLater()
            self._thread = None