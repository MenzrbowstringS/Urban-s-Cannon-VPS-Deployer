"""Small non-blocking native startup view."""
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel
from ui_kit import Ridge, label


class Launch(QWidget):
    def __init__(self, mark, version):
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(548, 310)
        self.setStyleSheet("""
        QWidget#cover { background:#151619; border:1px solid #403833; border-radius:23px; }
        QLabel { color:#f6f2ed; background:transparent; font-size:13px; }
        QLabel#name { font-family:"Avenir Next","Segoe UI"; font-size:31px; font-weight:600; }
        QLabel#edition { color:#d6a579; font-size:11px; letter-spacing:2px; font-weight:600; }
        """)
        cover = QWidget(self)
        cover.setObjectName("cover")
        cover.setGeometry(self.rect())
        art = Ridge(0)
        art.setParent(cover)
        art.setGeometry(3, 113, 542, 185)
        row = QHBoxLayout(cover)
        row.setContentsMargins(0, 0, 0, 148)
        row.setSpacing(15)
        row.addStretch()
        icon = QLabel()
        icon.setPixmap(mark)
        row.addWidget(icon)
        name = QVBoxLayout()
        name.addStretch()
        name.addWidget(label("Urban’s Cannon", "name"))
        name.addWidget(label("WIREGUARD    /    V" + version, "edition"))
        name.addStretch()
        row.addLayout(name)
        row.addStretch()
        self.move(self.screen().availableGeometry().center() - self.rect().center())
        self.fade = QPropertyAnimation(self, b"windowOpacity", self)
        self.fade.setDuration(170)
        self.fade.setStartValue(1.)
        self.fade.setEndValue(0.)
        self.fade.setEasingCurve(QEasingCurve.InCubic)
        self.fade.finished.connect(self.finish)

    def present(self, window):
        self.window_to_show = window
        self.show()
        QTimer.singleShot(850, self.fade.start)

    def mousePressEvent(self, event):
        self.finish()

    def keyPressEvent(self, event):
        self.finish()

    def finish(self):
        if not self.isVisible():
            return
        self.window_to_show.show()
        self.hide()
