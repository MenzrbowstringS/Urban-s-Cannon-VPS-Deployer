"""Urban's Cannon desktop entry point."""
import sys
from PySide6.QtCore import QLocale, QSettings
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor


def apply_palette(app):
    palette = QPalette()
    for role, value in (
        (QPalette.Window, "#191a1d"), (QPalette.WindowText, "#eaeaf0"),
        (QPalette.Base, "#202125"), (QPalette.AlternateBase, "#28292d"),
        (QPalette.Text, "#eaeaf0"), (QPalette.PlaceholderText, "#90929c"),
        (QPalette.Button, "#35363b"), (QPalette.ButtonText, "#eaeaf0"),
        (QPalette.Highlight, "#dda36f"), (QPalette.HighlightedText, "#171718"),
        (QPalette.ToolTipBase, "#eaeaf0"), (QPalette.ToolTipText, "#202125"),
    ):
        palette.setColor(role, QColor(value))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor("#90929c"))
    app.setPalette(palette)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Urban's Cannon")
    app.setOrganizationName("Urban's Cannon")
    app.setStyle("Fusion")
    apply_palette(app)
    from gui import MainWindow, _rounded_logo, APP_VERSION
    from launch import Launch
    from i18n import set_lang
    default = "zh" if QLocale.system().name().startswith("zh") else "en"
    set_lang(QSettings().value("preferences/language", default))
    window = MainWindow()
    splash = Launch(_rounded_logo(68, 16), APP_VERSION)
    splash.present(window)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
