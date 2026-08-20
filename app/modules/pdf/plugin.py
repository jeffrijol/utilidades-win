from app.modules.pdf.application.pdf_split_service import PDFSplitService
from app.modules.pdf.presentation.module_view import PdfModuleView
from app.shared.navigation import ModulePlugin


class PDFModulePlugin(ModulePlugin):
    id: str = "pdf"
    name: str = "PDF"
    icon: str = "fa6s.file-pdf"
    is_enabled: bool = True

    def __init__(self, pdf_service: PDFSplitService) -> None:
        self.pdf_service = pdf_service

    def view_class(self) -> PdfModuleView:
        return PdfModuleView()