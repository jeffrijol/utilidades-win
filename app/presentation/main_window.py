from PyQt6.QtWidgets import QMainWindow, QStackedWidget, QWidget

from app.modules.pdf.presentation.module_view import PdfModuleView
from app.modules.pdf.presentation.split_view import SplitView
from app.presentation.dashboard_view import DashboardView
from app.shared.navigation import ModulePlugin, ModuleRegistry


class MainWindow(QMainWindow):
    def __init__(self, registry: ModuleRegistry) -> None:
        super().__init__()
        self._registry = registry
        self._stack = QStackedWidget(self)
        self._module_pages: dict[str, QWidget] = {}
        self._split_pages: dict[str, QWidget] = {}

        self.setWindowTitle("Utilidades Windows")
        self.setCentralWidget(self._stack)
        self._build_dashboard()

    def _build_dashboard(self) -> None:
        dashboard = DashboardView(self._registry)
        dashboard.module_selected.connect(self._open_module)
        self._stack.addWidget(dashboard)

    def _open_module(self, module_id: str) -> None:
        plugin = self._find_plugin(module_id)
        if plugin is None or not plugin.is_enabled:
            return

        view = self._module_pages.get(module_id)
        if view is None:
            view = plugin.view_class()
            view.back_requested.connect(self._show_dashboard)
            self._module_pages[module_id] = view
            self._stack.addWidget(view)
            if hasattr(view, "open_split"):
                view.open_split.connect(lambda: self._open_split(plugin))

        self._stack.setCurrentWidget(view)

    def _open_split(self, plugin: ModulePlugin) -> None:
        if not hasattr(plugin, "pdf_service"):
            return
        view = self._split_pages.get(plugin.id)
        if view is None:
            view = SplitView(plugin.pdf_service)
            view.back_requested.connect(lambda: self._open_module(plugin.id))
            self._split_pages[plugin.id] = view
            self._stack.addWidget(view)
        self._stack.setCurrentWidget(view)

    def _show_dashboard(self) -> None:
        self._stack.setCurrentIndex(0)

    def _find_plugin(self, module_id: str) -> ModulePlugin | None:
        for plugin in self._registry.plugins():
            if plugin.id == module_id:
                return plugin
        return None