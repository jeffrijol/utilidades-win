from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QGridLayout,
    QLabel,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.shared.navigation import ModuleRegistry
from app.shared.theme import module_icon


class DashboardView(QWidget):
    module_selected = pyqtSignal(str)

    def __init__(self, registry: ModuleRegistry) -> None:
        super().__init__()
        self._registry = registry
        self._build_ui()

    def _build_ui(self) -> None:
        title = QLabel("Utilidades Windows")
        title.setObjectName("PageTitle")
        hint = QLabel("Selecciona una herramienta")
        hint.setObjectName("SectionHint")

        cards = QGridLayout()
        cards.setSpacing(24)
        for index, plugin in enumerate(self._registry.plugins()):
            card = self._build_card(plugin.name, plugin.icon, plugin.is_enabled, plugin.id)
            cards.addWidget(card, index // 3, index % 3)
            cards.setColumnStretch(index % 3, 1)
            cards.setRowStretch(index // 3, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addSpacing(16)
        layout.addLayout(cards, 1)

    def _build_card(self, name: str, icon_key: str, enabled: bool, module_id: str) -> QToolButton:
        card = QToolButton()
        card.setObjectName("DashboardCard")
        card.setIcon(module_icon(icon_key, enabled))
        card.setIconSize(QSize(48, 48))
        card.setText(name)
        card.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        card.setFixedSize(240, 160)
        card.setEnabled(enabled)
        if not enabled:
            card.setToolTip("Próximamente")
        else:
            card.clicked.connect(lambda: self.module_selected.emit(module_id))

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 120))
        card.setGraphicsEffect(shadow)
        return card