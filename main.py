"""Urban's Cannon desktop entry point."""
import sys
from PySide6.QtCore import QLocale, QSettings
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor


def apply_palette(app):
    palette = QPalette()
    for role, value in (
        (QPalette.Window, "#f3f6f6"), (QPalette.WindowText, "#172f36"),
        (QPalette.Base, "#ffffff"), (QPalette.AlternateBase, "#f1f5f5"),
        (QPalette.Text, "#172f36"), (QPalette.PlaceholderText, "#667d82"),
        (QPalette.Button, "#ffffff"), (QPalette.ButtonText, "#16373b"),
        (QPalette.Highlight, "#00786b"), (QPalette.HighlightedText, "#ffffff"),
        (QPalette.ToolTipBase, "#16373b"), (QPalette.ToolTipText, "#ffffff"),
    ):
        palette.setColor(role, QColor(value))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor("#697c80"))
    app.setPalette(palette)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Urban's Cannon")
    app.setOrganizationName("Urban's Cannon")
    app.setStyle("Fusion")
    apply_palette(app)
    from gui import MainWindow
    from i18n import set_lang
    default = "zh" if QLocale.system().name().startswith("zh") else "en"
    set_lang(QSettings().value("preferences/language", default))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
