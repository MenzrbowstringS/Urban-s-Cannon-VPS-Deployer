"""Qt-native layout helpers for the desktop workspace."""
from math import exp, sin
from PySide6.QtCore import Qt, Signal, QPointF, QSize, QRectF, QByteArray
from PySide6.QtGui import QLinearGradient, QRadialGradient, QColor, QIcon, QPainter, QPixmap, QPen, QPainterPath
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QPushButton, QButtonGroup, QWidget, QFrame, QHBoxLayout, QVBoxLayout,
                               QBoxLayout, QSizePolicy, QLabel, QScrollArea, QTableWidget,
                               QTableWidgetItem, QAbstractItemView, QComboBox)

STYLE = """
QMainWindow, QDialog, QWidget#workspace, QWidget#page, QScrollArea {background:#191a1d;}
QWidget {color:#f0f0f1; font-size:14px;}
QLabel {background:transparent; border:0;}
QLabel#title {font-family:"Avenir Next","PingFang SC","Segoe UI","Microsoft YaHei UI"; font-size:30px; font-weight:600; color:#faf9f7;}
QLabel#heading {font-size:17px; font-weight:600; color:#f4f2ef;}
QLabel#field {font-size:13px; font-weight:500; color:#d6d6da;}
QLabel#caption {font-size:13px; color:#a9abb4;}
QLabel#alert {color:#ffb987; font-size:13px; font-weight:500;}
QLabel#value {font-family:"Avenir Next","Segoe UI"; font-size:27px; font-weight:600; color:#ffbf8a;}
QLabel#eyebrow {font-size:11px; letter-spacing:1.8px; font-weight:600; color:#dcaa81;}
QFrame#panel {border-radius:15px; background:qlineargradient(x1:0,y1:0,x2:0.3,y2:1,stop:0 #26272b,stop:1 #222327);
 border:1px solid #35363b; border-top-color:#414246;}
QFrame#line {border:0; background:#393a40;}
QFrame#rail {background:#131416; border-right:1px solid #2d2e32;}
QLabel#brand {font-family:"Avenir Next","Segoe UI"; font-weight:600; font-size:16px; color:#faf8f6;}
QLabel#meta {font-weight:500; font-size:12px; color:#989aa5;}
QLabel#version {font-size:10px; color:#b1a79c; letter-spacing:1.5px; font-weight:550;}
QLabel#connection {font-size:12px; color:#a6a8af;}
QPushButton {background:#313238; border:1px solid #424348; border-top-color:#4c4d52;
  border-radius:8px; padding:8px 13px; color:#e4e4e8; font-weight:500; min-height:20px;}
QPushButton:hover {background:#3c3e45; border-color:#53545a;}
QPushButton:pressed {background:#28292d;}
QPushButton#primary {background:qlineargradient(x1:0,y1:0,x2:0.1,y2:1,stop:0 #ffd2a7,stop:0.5 #efb581,stop:1 #e7a572);
 color:#291b12; border:1px solid #e2a470; border-top-color:#ffe0be; padding:9px 19px; font-weight:650;}
QPushButton#primary:hover {background:#ffd2a9; border-color:#ffdebd;}
QPushButton#primary:pressed {background:#da9764;}
QPushButton:disabled,QPushButton#primary:disabled {background:#2a2b30; color:#8d8f99; border-color:#35363b;}
QPushButton#nav {text-align:left; padding:8px 12px; background:transparent; color:#b6b7bf; border-color:transparent;}
QPushButton#nav:hover {background:#232427; color:#f6f5f2;}
QPushButton#nav:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #3e3026,stop:1 #2c2520);
 color:#ffca99; border-color:#46372b; font-weight:600;}
QPushButton#nav:disabled {color:#737680; background:transparent;}
QPushButton#segment {border-color:transparent; background:transparent; color:#abaeba; padding:4px 6px; border-radius:6px;}
QPushButton#segment:hover {background:#26272b;}
QPushButton#segment:checked {border-color:#494b51; background:#37383e; color:#faf9f8;}
QPushButton:focus, QPushButton#primary:focus, QPushButton#nav:focus,QPushButton#segment:focus {border:1px solid #e8ae78;}
QFrame#switch {background:#18191c; border:1px solid #393a40; border-radius:9px;}
QLineEdit,QComboBox,QPlainTextEdit,QTextBrowser {
 background:#191a1e; border:1px solid #3d3e44; border-radius:8px;
 padding:10px 12px; min-height:20px; selection-color:#fff; selection-background-color:#785033;}
QLineEdit#numeric, QPlainTextEdit#console {font-family:Menlo,Consolas; font-size:13px;}
QLineEdit:read-only {background:#242528; color:#ebc29f;}
QLineEdit:hover,QComboBox:hover {border-color:#56575e;}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus {border:1px solid #d89963; background:#18191b;}
QComboBox {padding-right:31px;}
QComboBox::drop-down {border:0; width:26px; background:transparent;}
QComboBox::down-arrow {image:none; width:0; height:0;}
QScrollBar:vertical {width:10px; background:transparent; margin:2px;}
QScrollBar:horizontal {height:10px; background:transparent; margin:2px;}
QScrollBar::handle {background:#51535c; border-radius:3px; min-height:24px; min-width:24px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QScrollBar::add-page,QScrollBar::sub-page {background:transparent;}
QComboBox QAbstractItemView {background:#28292e; padding:6px; selection-background-color:#60452e; selection-color:#ffe1bd;}
QPlainTextEdit#console {background:#121315; color:#d8dbe2; font-size:13px; border:1px solid #303137; padding:16px;}
QCheckBox {spacing:8px; color:#e8c39f; padding:6px 0;}
QTableWidget {background:transparent; alternate-background-color:#27282d; border:0; color:#e6e6e8;
 selection-background-color:#53402e; selection-color:#ffe0bc; font-size:13px;}
QTableWidget::item {padding:5px 9px; border-bottom:1px solid #323339;}
QHeaderView {background:#1c1d21;}
QHeaderView::section {padding:9px; background:#1c1d21; color:#adafb7; border:0; font-size:12px; font-weight:550;}
QTabWidget::pane {border:0; background:transparent;}
QTabBar::tab {background:transparent; color:#abadb7; padding:10px 16px; border-bottom:2px solid #393b42;}
QTabBar::tab:selected {color:#f0bb88; border-bottom:2px solid #ebb47d;}
QProgressBar {background:#343539; border:0; border-radius:2px;}
QProgressBar::chunk {background:#ebb47d; border-radius:2px;}
QProgressBar#wait::chunk {background:#9fa3b3;}
QLabel#unit {font-size:12px; color:#adb0bc;}
QLabel#route {font-size:14px; color:#e6e6e8; font-weight:550;}
QToolTip {background:#393a3f;color:#fafafa; padding:6px; border:0;}
"""

PATHS = {
    "user": "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21v-1a8 6 0 0 1 16 0v1",
    "lock": "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3",
    "shield": "M12 2 3.5 5v6q0 7 8.5 11 8.5-4 8.5-11V5ZM8.5 12l2.5 2.5 5-5",
    "arrow": "M4 12h16m-6-6 6 6-6 6",
    "key": "M13 11a5.5 5.5 0 1 1 3 3l-3 3h-3v3H7v2H3v-5zM17 7h.2",
    "search": "M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM15.5 15.5l5 5",
    "timeline": "M3 11a9 9 0 1 1 2 7M3 5v6h5m4-4v6l4 2",
    "refresh": "M4 10a8 8 0 0 1 14-3l2 2m0-5v5h-5M20 14a8 8 0 0 1-14 3l-2-2m0 5v-5h5",
    "settings": "M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zM13 15h4v4h-4z",
    "folder": "M2 6q0-2 2-2h6l2 3h8q2 0 2 2v9q0 2-2 2H4q-2 0-2-2z",
    "play": "M6 4v16l13-8z",
    "plus": "M12 5v14M5 12h14",
    "connect": "M6 3h12q2 0 2 2v4q0 2-2 2H6q-2 0-2-2V5q0-2 2-2Zm0 10h12q2 0 2 2v4q0 2-2 2H6q-2 0-2-2v-4q0-2 2-2ZM8 7h1m-1 10h1",
    "devices": "M3 16V5q0-1 1-1h13q1 0 1 1v3M1 18h10m4-8h6v10h-6z",
    "history": "M12 2 2 7l10 5 10-5ZM2 12l10 5 10-5M2 17l10 5 10-5",
    "speed": "M4 19a10 10 0 1 1 16 0ZM12 15l5-6M6 12h1m5-6v1m6 5h1",
    "log": "M3 5h18v14H3zM7 9l3 3-3 3m6 0h4",
    "help": "M12 2a10 10 0 1 0 .001 0ZM9 9a3 3 0 1 1 5 2c-2 1-2 2-2 3m0 3v.2",
    "language": "M12 2a10 10 0 1 0 .001 0ZM2 12h20M12 2c-6 5-6 15 0 20m0-20c6 5 6 15 0 20",
}


def icon(key, tint="#aaacb5", gap=0):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path d="{PATHS[key]}" fill="none" stroke="{tint}" stroke-width="1.65" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    pm = QPixmap(48 + abs(gap)*2, 48)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    QSvgRenderer(QByteArray(svg.encode())).render(p, QRectF(max(0, -gap*2), 0, 48, 48))
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


class Combo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#b4b4bf"), 1.6, Qt.SolidLine, Qt.RoundCap))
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
            gap = 10 if style == "nav" else (-6 if glyph == "arrow" else 6)
            self.setIcon(icon(glyph, "#342011" if style == "primary" else "#b1b3be", gap))
            self.setIconSize(QSize(18 + round(abs(gap)*.75), 18))
            if style == "nav":
                self.toggled.connect(lambda on: self.setIcon(icon(glyph, "#ffbf87" if on else "#b1b3be", gap)))
        self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)

    def minimumSizeHint(self):
        return self.sizeHint()

    def sizeHint(self):
        fm = self.fontMetrics()
        spacing = {"segment": 18, "primary": 42, "nav": 32}.get(self.objectName(), 32)
        width = fm.horizontalAdvance(self.text()) + spacing
        if not self.icon().isNull():
            width += self.iconSize().width() + 10
        return super().sizeHint().expandedTo(QSize(width, fm.height() + (12 if self.objectName() == "segment" else 20)))


class AuthSwitch(QFrame):
    """Two mutually exclusive choices with keyboard navigation and an index signal."""
    currentIndexChanged = Signal(int)

    def __init__(self):
        super().__init__()
        self.setObjectName("switch")
        row = layout_box(self, 3, 3, True)
        self.group = QButtonGroup(self)
        for i in range(2):
            option = Button("", "segment")
            option.setCheckable(True)
            self.group.addButton(option, i)
            row.addWidget(option, 1)
        self.setCurrentIndex(0)
        self.group.idToggled.connect(self._toggled)

    def _toggled(self, index, checked):
        if checked:
            self.setFocusProxy(self.group.button(index))
            self.currentIndexChanged.emit(index)

    def currentIndex(self):
        return self.group.checkedId()

    def setCurrentIndex(self, index):
        self.group.button(index).setChecked(True)
        self.setFocusProxy(self.group.button(index))

    def setItemText(self, index, text):
        self.group.button(index).setText(text)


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


class Ridge(QWidget):
    """A cached copper contour engraving, separate from page text and network data."""
    def __init__(self, variation):
        super().__init__()
        self.variation = variation
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.cache = None

    def paintEvent(self, event):
        dpr = self.devicePixelRatioF()
        if not self.cache or self.cache.devicePixelRatio() != max(2., dpr):
            self.cache = self._engrave(max(2., dpr))
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(self.rect(), self.cache)
        p.end()

    def _engrave(self, dpr):
        image = QPixmap(round(460 * dpr), round(150 * dpr))
        image.setDevicePixelRatio(dpr)
        image.fill(Qt.transparent)
        p = QPainter(image)
        p.setRenderHint(QPainter.Antialiasing)
        glow = QRadialGradient(295, 94, 147)
        glow.setColorAt(0, QColor(214, 132, 65, 38))
        glow.setColorAt(1, QColor(214, 132, 65, 0))
        p.fillRect(0, 0, 460, 150, glow)
        p.setPen(QPen(QColor(237, 204, 164, 52), 1))
        for x in range(5, 460, 15):
            for y in range(3, 150, 15):
                p.drawPoint(x, y)
        offset = self.variation * 0.7
        def ridge(x, t):
            peak = exp(-((x - 303 + 74*t - 20*sin(offset)) / (53 + t*23)) ** 2)
            spur = exp(-((x - 165 - 40*t) / 45) ** 2)
            return (96 + 49*t - (71-50*t)*peak - (19+7*t)*spur
                    + 9*sin(x / 39 + t * 4 + offset) + 5*sin(x / 19 - t*6)
                    + 4*sin(x / 14 + t + offset)*peak)
        for row in range(44):
            t = row / 43
            path = QPainterPath()
            for x in range(0, 463, 3):
                y = ridge(x, t)
                if not x:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            color = QColor(245, 166, 99, int(148*(1-t)+35))
            if row % 8 == 0:
                color = QColor(255, 205, 154, int(225-126*t))
            p.setPen(QPen(color, 0.95 if row % 8 == 0 else .66))
            p.drawPath(path)
        for x, t in ((162, 16/43), (302, 0), (387, 8/43)):
            y = ridge(x, t)
            p.setPen(QPen(QColor(253, 199, 143, 117), .7, Qt.DotLine))
            p.drawLine(QPointF(x, y), QPointF(x, 143))
            halo = QRadialGradient(x, y, 15)
            halo.setColorAt(0, QColor(255, 165, 70, 184))
            halo.setColorAt(1, QColor(255, 165, 70, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(x, y), 15, 15)
            p.setBrush(QColor("#ffdfb9"))
            p.drawEllipse(QPointF(x, y), 2.6, 2.6)
        p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        for grad, stops in ((QLinearGradient(0, 0, 460, 0), (0, .33, .80, 1)),
                            (QLinearGradient(0, 0, 0, 150), (0, .14, .62, 1))):
            for pos, alpha in zip(stops, (0, 255, 255, 0)):
                grad.setColorAt(pos, QColor(0, 0, 0, alpha))
            p.fillRect(0, 0, 460, 150, grad)
        p.end()
        return image


class PageHeader(QWidget):
    def __init__(self, title, caption, variation):
        super().__init__()
        self.art = Ridge(variation)
        self.art.setParent(self)
        col = layout_box(self, 0, 9)
        col.setContentsMargins(0, 14, 0, 16)
        col.addStretch()
        col.addWidget(title)
        col.addWidget(caption)
        col.addStretch()
        self.setMinimumHeight(127)
        self.col = col

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = self.width()
        art = min(510, round(width * .58)) if width >= 560 else 0
        self.art.setVisible(bool(art))
        self.art.setGeometry(width-art+1, 0, art, self.height())
        self.col.setContentsMargins(0, 14, int(.73*art), 16)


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
    return layout_box(shell, 24, 18)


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
    box.setContentsMargins(36, 10, 36, 28)
    area.setWidget(body)
    return area, box


def data_table(headers, rows, devices=False):
    table = QTableWidget(len(rows), len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().hide()
    table.setWordWrap(False)
    table.setShowGrid(False)
    table.setAlternatingRowColors(False)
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
            if devices and j == 0:
                item.setIcon(icon("devices", "#dca878"))
            if devices and j == 1:
                item.setForeground(QColor("#efbe91"))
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
