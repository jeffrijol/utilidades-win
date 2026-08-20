from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QToolButton, QVBoxLayout, QWidget

from app.shared.theme import module_icon


class PdfModuleView(QWidget):
    back_requested = pyqtSignal()
    open_split = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()

    def _build_ui(self) -> None:
        title = QLabel("Módulo PDF")
        title.setObjectName("PageTitle")
        hint = QLabel("Selecciona una opción")
        hint.setObjectName("SectionHint")

        back_button = QPushButton("← Volver al inicio")
        back_button.clicked.connect(self.back_requested.emit)

        top_bar = QHBoxLayout()
        top_bar.addWidget(back_button)
        top_bar.addStretch(1)
        top_bar.addWidget(title)
        top_bar.addStretch(1)

        cards = QGridLayout()
        cards.setSpacing(24)
        cards.addWidget(self._build_card("fa6s.copy", "Duplicar", False), 0, 0)
        cards.addWidget(self._build_card("fa6s.scissors", "Dividir", True, self.open_split.emit), 0, 1)
        cards.addWidget(self._build_card("fa6s.print", "Imprimir", False), 1, 0)
        cards.addWidget(self._build_card("fa6s.compress", "Fusionar", False), 1, 1)
        cards.setRowStretch(0, 1)
        cards.setRowStretch(1, 1)
        cards.setColumnStretch(0, 1)
        cards.setColumnStretch(1, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.addLayout(top_bar)
        layout.addSpacing(24)
        layout.addWidget(hint)
        layout.addSpacing(16)
        layout.addLayout(cards, 1)

    def _build_card(self, icon_key: str, name: str, enabled: bool, on_click=None) -> QToolButton:
        card = QToolButton()
        card.setObjectName("DashboardCard")
        card.setIcon(module_icon(icon_key, enabled))
        card.setIconSize(QSize(48, 48))
        card.setText(name)
        card.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        card.setFixedSize(220, 150)
        card.setEnabled(enabled)
        if not enabled:
            card.setToolTip("Próximamente")
        elif on_click is not None:
            card.clicked.connect(on_click)
        return card