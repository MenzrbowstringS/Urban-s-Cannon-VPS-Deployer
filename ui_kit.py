"""Qt-native layout helpers for the desktop workspace."""
from PySide6.QtCore import Qt, QSize, QRectF, QByteArray
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QPen, QPainterPath
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QPushButton, QWidget, QFrame, QHBoxLayout, QVBoxLayout,
                               QBoxLayout, QSizePolicy, QLabel, QScrollArea, QTableWidget,
                               QTableWidgetItem, QAbstractItemView, QComboBox)

STYLE = """
QMainWindow, QDialog, QWidget#workspace, QWidget#page, QScrollArea {background:#f3f6f6;}
QWidget {color:#172f36; font-size:14px;}
QLabel {background:transparent; border:0;}
QLabel#title {font-size:28px; font-weight:700; color:#112e35;}
QLabel#heading {font-size:17px; font-weight:650; color:#17333a;}
QLabel#field {font-size:13px; font-weight:550; color:#344e54;}
QLabel#caption {font-size:13px; color:#536b71;}
QLabel#alert {color:#965210; font-size:13px; font-weight:500;}
QLabel#value {font-size:25px; font-weight:700; color:#00786c;}
QLabel#eyebrow {font-size:11px; letter-spacing:1px; font-weight:650; color:#00796c;}
QFrame#panel {border-radius:16px; background:#ffffff; border:1px solid #dbe5e5;}
QFrame#line {border:0; background:#e0e8e8;}
QFrame#rail {background:#122e35; border:0;}
QFrame#rail QLabel {color:#eaf4f1;}
QFrame#rail QLabel#brand {font-weight:650; font-size:16px;}
QFrame#rail QLabel#meta {font-size:12px; color:#aac2c3;}
QFrame#rail QLabel#version {font-size:11px; color:#91d5c6; letter-spacing:1px;}
QPushButton {background:#fff; border:1px solid #ccdada; border-radius:10px;
    padding:9px 15px; color:#23474d; font-weight:550; min-height:20px;}
QPushButton:hover {background:#edf6f4; border-color:#85b2a9;}
QPushButton:pressed {background:#dbece9;}
QPushButton#primary {background:#00786b; color:white; border:1px solid #00786b; border-radius:18px; padding:10px 22px; font-weight:650;}
QPushButton#primary:hover {background:#00695f;}
QPushButton#primary:pressed {background:#00554e;}
QPushButton:disabled,QPushButton#primary:disabled {background:#e9eeee; color:#728387; border-color:#e1e8e8;}
QPushButton#nav {text-align:left; padding:11px 13px; background:transparent; color:#d5e5e4; border-color:transparent;}
QPushButton#nav:hover {background:#213e45;}
QPushButton#nav:checked {background:#28524f; color:#a4f1da; font-weight:650;}
QPushButton#nav:disabled {color:#94a9ac; background:transparent;}
QPushButton:focus, QPushButton#primary:focus, QPushButton#nav:focus {border:1px solid #4dbba3;}
QLineEdit,QComboBox,QPlainTextEdit,QTextBrowser {
    background:#f9fbfb; border:1px solid #cddadb; border-radius:9px;
    padding:9px 11px; min-height:20px; selection-color:#fff; selection-background-color:#00786b;}
QLineEdit:read-only {background:#eef6f4; color:#106356;}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus {border:1px solid #008774; background:#fff;}
QComboBox {padding-right:31px;}
QComboBox::drop-down {border:0; width:26px; background:transparent;}
QComboBox::down-arrow {image:none; width:0; height:0;}
QScrollBar:vertical {width:10px; background:transparent; margin:2px;}
QScrollBar:horizontal {height:10px; background:transparent; margin:2px;}
QScrollBar::handle {background:#afc5c4; border-radius:3px; min-height:24px; min-width:24px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QScrollBar::add-page,QScrollBar::sub-page {background:transparent;}
QComboBox QAbstractItemView {background:white; padding:5px; selection-background-color:#d7eeea; selection-color:#183e40;}
QPlainTextEdit#console {background:#132f36; color:#daf3ec; font-size:13px; border:0; padding:15px;}
QCheckBox {spacing:8px; color:#205851; padding:6px 0;}
QTableWidget {background:white; alternate-background-color:#f6f9f9; border:0; color:#203a40;
    selection-background-color:#d5ece6; selection-color:#0d4c42; font-size:13px;}
QTableWidget::item {padding:5px 9px;}
QHeaderView::section {padding:9px; background:#edf3f3; color:#485f64; border:0; font-size:12px; font-weight:600;}
QTabWidget::pane {border:0; background:white;}
QTabBar::tab {background:#ffffff; color:#60767b; padding:11px 16px; border-bottom:2px solid #e0e8e8;}
QTabBar::tab:selected {color:#006e60; border-bottom:2px solid #00786b;}
QProgressBar {background:#dce9e6; border:0; border-radius:2px;}
QProgressBar::chunk {background:#008979;}
QToolTip {background:#18383f;color:white; padding:6px; border:0;}
"""

PATHS = {
    "connect": "M6 3h12q2 0 2 2v4q0 2-2 2H6q-2 0-2-2V5q0-2 2-2Zm0 10h12q2 0 2 2v4q0 2-2 2H6q-2 0-2-2v-4q0-2 2-2ZM8 7h1m-1 10h1",
    "devices": "M3 16V5q0-1 1-1h13q1 0 1 1v3M1 18h10m4-8h6v10h-6z",
    "history": "M3 11a9 9 0 1 1 2 7M3 5v6h5m4-4v6l4 2",
    "speed": "M4 19a10 10 0 1 1 16 0ZM12 15l5-6M6 12h1m5-6v1m6 5h1",
    "log": "M3 5h18v14H3zM7 9l3 3-3 3m6 0h4",
    "help": "M12 2a10 10 0 1 0 .001 0ZM9 9a3 3 0 1 1 5 2c-2 1-2 2-2 3m0 3v.2",
    "language": "M12 2a10 10 0 1 0 .001 0ZM2 12h20M12 2c-6 5-6 15 0 20m0-20c6 5 6 15 0 20",
}


def icon(key):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path d="{PATHS[key]}" fill="none" stroke="#a9e6d7" stroke-width="1.65" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    pm = QPixmap(48, 48)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    QSvgRenderer(QByteArray(svg.encode())).render(p)
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


class Combo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#466568"), 1.6, Qt.SolidLine, Qt.RoundCap))
        x, y = self.width() - 18, self.height() // 2
        p.drawLine(x-4, y-2, x, y+2)
        p.drawLine(x, y+2, x+4, y-2)
        p.end()


class Button(QPushButton):
    """Let layout engines reserve the entire localized label before painting."""
    def __init__(self, text="", style="", glyph=""):
        super().__init__(text)
        self.setObjectName(style)
        self.setCursor(Qt.PointingHandCursor)
        self.setAutoDefault(False)
        if glyph:
            self.setIcon(icon(glyph))
            self.setIconSize(QSize(19, 19))
        self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)

    def minimumSizeHint(self):
        return self.sizeHint()

    def sizeHint(self):
        fm = self.fontMetrics()
        width = fm.horizontalAdvance(self.text()) + (50 if self.objectName() == "primary" else 36)
        if not self.icon().isNull():
            width += self.iconSize().width() + 10
        return super().sizeHint().expandedTo(QSize(width, fm.height() + 22))


class WrapRow(QWidget):
    """Switch to a vertical group before any child's minimum size is violated."""
    def __init__(self, *items, ratios=None, threshold=0):
        super().__init__()
        self.items = items
        self.threshold = threshold
        self.box = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(12)
        for i, item in enumerate(items):
            self.box.addWidget(item, ratios[i] if ratios else 1)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()

    def reflow(self):
        sizes = [max(w.minimumWidth(), w.minimumSizeHint().width()) for w in self.items if not w.isHidden()]
        needed = max(self.threshold, sum(sizes) + max(len(sizes) - 1, 0) * self.box.spacing())
        direction = QBoxLayout.TopToBottom if self.width() < needed else QBoxLayout.LeftToRight
        if self.box.direction() != direction:
            self.box.setDirection(direction)

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        hint.setWidth(0)
        return hint


class Orbit(QWidget):
    """Subtle network globe engraved into the navigation rail."""
    def paintEvent(self, event):
        if self.height() < 75:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = min(self.width() * .49, self.height() * .475)
        p.translate(self.width() * .5, self.height() * .50)
        p.rotate(-24)
        p.setPen(QPen(QColor("#275056"), 1))
        for fraction in (1, .92, .69, .37, .01):
            p.drawEllipse(QRectF(-r*fraction, -r, r*fraction*2, r*2))
        for fraction in (-.8, -.55, -.27, 0, .27, .55, .8):
            w = r * (1 - fraction ** 2) ** .5
            p.drawEllipse(QRectF(-w, r*fraction-w*.12, w*2, w*.24))
        path = QPainterPath()
        path.moveTo(-r*.85, r*.22)
        path.quadTo(r*.05, -r*1.05, r*.85, -r*.11)
        p.setPen(QPen(QColor("#58a496"), 1.6))
        p.drawPath(path)
        p.setBrush(QColor("#9ee0c8"))
        for x, y in ((-.85, .22), (.85, -.11)):
            p.drawEllipse(QRectF(r*x-3, r*y-3, 6, 6))
        p.end()


def label(text="", role="caption", wrap=False):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(role)
    widget.setWordWrap(wrap)
    if wrap:
        widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return widget


def layout_box(parent, margin=0, gap=12, horizontal=False):
    box = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    box.setContentsMargins(margin, margin, margin, margin)
    box.setSpacing(gap)
    return box


def panel(box):
    shell = QFrame()
    shell.setObjectName("panel")
    box.addWidget(shell)
    return layout_box(shell, 22, 16)


def line():
    w = QFrame()
    w.setObjectName("line")
    w.setFixedHeight(1)
    return w


def scroll_page():
    area = QScrollArea()
    area.setFrameShape(QFrame.NoFrame)
    area.setWidgetResizable(True)
    body = QWidget()
    body.setObjectName("page")
    box = layout_box(body, 0, 16)
    box.setContentsMargins(30, 24, 30, 26)
    area.setWidget(body)
    return area, box


def data_table(headers, rows):
    table = QTableWidget(len(rows), len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().hide()
    table.setWordWrap(False)
    table.setShowGrid(False)
    table.setAlternatingRowColors(True)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
    table.setMinimumHeight(185)
    table.verticalHeader().setDefaultSectionSize(max(40, table.fontMetrics().height() + 20))
    header = table.horizontalHeader()
    header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            item = QTableWidgetItem(text)
            item.setToolTip(text)
            table.setItem(i, j, item)
    table.ensurePolished()
    table.resizeColumnsToContents()
    for j in range(len(headers)):
        content = max((table.fontMetrics().horizontalAdvance(row[j]) for row in rows), default=0)
        table.setColumnWidth(j, max(min(340, content + 48), header.fontMetrics().horizontalAdvance(headers[j]) + 48,
                                    min(table.columnWidth(j) + 22, 340)))
    header.setStretchLastSection(True)
    return table
