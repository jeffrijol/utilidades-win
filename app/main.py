import sys

from PyQt6.QtWidgets import QApplication

from app.modules.pdf.plugin import PDFModulePlugin
from app.modules.pdf.infrastructure.pdf_splitter import PyMuPDFSplitter
from app.modules.pdf.application.pdf_split_service import PDFSplitService
from app.presentation.main_window import MainWindow
from app.shared.navigation import ModuleRegistry
from app.shared.theme import apply_theme


def main() -> int:
    app = QApplication(sys.argv)
    apply_theme(app)

    splitter = PyMuPDFSplitter()
    pdf_service = PDFSplitService(splitter)

    registry = ModuleRegistry()
    registry.register(PDFModulePlugin(pdf_service))

    window = MainWindow(registry)
    window.resize(980, 680)
    window.show()
    return app.exec()