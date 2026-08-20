import qtawesome
from PyQt6.QtGui import QColor, QIcon, QPalette
from PyQt6.QtWidgets import QApplication

from app.shared.paths import resource_path

CARD_BG = QColor("#2C2C2C")
CARD_BORDER = QColor("#404040")
TEXT_PRIMARY = QColor("#FFFFFF")
TEXT_SECONDARY = QColor("#A0A0A0")
DISABLED_ICON = QColor("#5A5A5A")


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    app.setPalette(_build_palette())

    qss_path = resource_path("app/shared/theme.qss")
    app.setStyleSheet(qss_path.read_text(encoding="utf-8"))


def _build_palette() -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#1C1C1C"))
    palette.setColor(QPalette.ColorRole.WindowText, TEXT_PRIMARY)
    palette.setColor(QPalette.ColorRole.Base, QColor("#232323"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#2C2C2C"))
    palette.setColor(QPalette.ColorRole.Text, TEXT_PRIMARY)
    palette.setColor(QPalette.ColorRole.Button, CARD_BG)
    palette.setColor(QPalette.ColorRole.ButtonText, TEXT_PRIMARY)
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#0078D4"))
    palette.setColor(QPalette.ColorRole.HighlightedText, TEXT_PRIMARY)
    palette.setColor(QPalette.ColorRole.PlaceholderText, TEXT_SECONDARY)
    palette.setColor(QPalette.ColorRole.ToolTipBase, CARD_BG)
    palette.setColor(QPalette.ColorRole.ToolTipText, TEXT_PRIMARY)
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#707070"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#707070"))
    return palette


def module_icon(icon_key: str, enabled: bool = True) -> QIcon:
    color = TEXT_PRIMARY if enabled else DISABLED_ICON
    return qtawesome.icon(icon_key, color=color)