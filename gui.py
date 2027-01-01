"""Urban's Cannon · desktop workspace. UI state stays independent of saved credentials."""
import os
import sqlite3
from datetime import datetime
from ipaddress import IPv4Interface
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal, QRectF, QSettings, QStandardPaths, QTimer
from PySide6.QtGui import QColor, QPainter, QPixmap, QPainterPath
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QPlainTextEdit, QStackedWidget, QVBoxLayout, QWidget, QDialog, QTextBrowser, QTabWidget,
    QCheckBox, QMessageBox, QSizePolicy, QProgressBar, QScrollArea, QButtonGroup,
)
from deployer import DeployConfig, server_info, repair_forwarding, measure, deploy_wireguard, mtu_copy
from server_agent import next_address
from history import History, default_output, endpoint
from ui_kit import Combo as QComboBox, Button, WrapRow, PageHeader, AuthSwitch, icon, STYLE, label, layout_box, panel, line, scroll_page, data_table
import i18n
from i18n import tr, set_lang

APP_VERSION = "1.7"


def _reveal_in_file_manager(path: str) -> None:
    """Open the native file manager and select (highlight) the given file.

    Cross-platform: Finder on macOS, Explorer on Windows, xdg-open on Linux.
    """
    import subprocess
    import sys as _reveal_sys
    if _reveal_sys.platform == "darwin":
        subprocess.run(["open", "-R", path], check=False)
    elif _reveal_sys.platform == "win32":
        # /select, tells Explorer to highlight the file rather than open it.
        subprocess.run(["explorer", "/select,", path], check=False)
    else:
        subprocess.run(["xdg-open", os.path.dirname(path)], check=False)


def _resource_path(name: str) -> str:
    """Locate a bundled resource both in dev and inside the frozen .app."""
    import sys
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, "resources", name)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", name)


def _rounded_logo(size: int, radius: int) -> Optional[QPixmap]:
    """Load the app icon, scale it, and clip to a rounded square for the header."""
    src = QPixmap(_resource_path("app_icon.png"))
    if src.isNull():
        return None
    dpr = 2
    src = src.scaled(size * dpr, size * dpr, Qt.KeepAspectRatio,
                     Qt.SmoothTransformation)
    src.setDevicePixelRatio(dpr)          # logical size becomes `size`
    out = QPixmap(size * dpr, size * dpr)
    out.setDevicePixelRatio(dpr)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), radius, radius)   # logical coords
    p.setClipPath(path)
    p.drawPixmap(0, 0, src)
    p.end()
    return out

class QueryWorker(QThread):
    result = Signal(object, str)

    def __init__(self, config, parent, operation=server_info):
        super().__init__(parent)
        self.config = config
        self.operation = operation

    def run(self):
        try:
            self.result.emit(self.operation(self.config), "")
        except Exception as exc:
            self.result.emit(None, str(exc))


class DeployWorker(QThread):
    log_signal = Signal(str)
    finished_signal = Signal(bool, str, str)

    def __init__(self, config: DeployConfig, parent=None):
        super().__init__(parent)
        self.config = config

    def run(self):
        try:
            output_path = deploy_wireguard(self.config, log_callback=self._log)
            self.finished_signal.emit(True, "Deployment successful.", output_path)
        except Exception as e:
            self.finished_signal.emit(False, str(e), "")

    def _log(self, msg: str):
        self.log_signal.emit(msg)

class Navigation(QFrame):
    """Show the most recent SSH check, never the state of the VPN tunnel."""
    def __init__(self, window):
        super().__init__()
        self.setObjectName("rail")
        box = layout_box(self, 15, 5)
        box.addSpacing(12)
        brand = QHBoxLayout()
        brand.setContentsMargins(5, 0, 4, 0)
        brand.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(_rounded_logo(40, 11))
        brand.addWidget(logo)
        wordmark = QVBoxLayout()
        wordmark.setSpacing(3)
        wordmark.addWidget(label("Urban’s Cannon", "brand"))
        wordmark.addWidget(label("WIREGUARD   /   " + APP_VERSION, "version"))
        brand.addLayout(wordmark)
        brand.addStretch()
        box.addLayout(brand)
        box.addSpacing(24)
        self.group = QButtonGroup(self)
        self.buttons = {}
        for index in (0, 1, 3, 4, 2):
            if index == 4:
                box.addSpacing(9)
                box.addWidget(line())
                box.addSpacing(9)
            name = window.pages[index]
            glyph = "devices" if name == "device" else name
            button = window.button("nav_" + name, lambda checked=False, n=index: window._navigate(n),
                                   "nav", glyph)
            button.setCheckable(True)
            self.group.addButton(button, index)
            self.buttons[index] = button
            box.addWidget(button)
        self.buttons[0].setChecked(True)
        box.addStretch(1)
        self.connection = label("", "connection")
        self.connection.setContentsMargins(12, 0, 0, 0)
        box.addWidget(self.connection)
        box.addSpacing(8)
        box.addWidget(line())
        box.addSpacing(4)
        box.addWidget(window.button("guide", window._open_help, "nav", "help"))
        window.lang_btn = Button("", "nav", "language")
        window.lang_btn.clicked.connect(window._toggle_language)
        box.addWidget(window.lang_btn)
        self.setMinimumWidth(211)
        self.set_max_enabled(0)

    def set_max_enabled(self, index):
        self._max_enabled = index
        self.buttons[1].setEnabled(index >= 1)
        self.buttons[1].setToolTip(tr("locked_tip") if index < 1 else "")
        self.connection.setText("●   SSH   /   " + tr("ssh_ready" if index else "footer_disconnected"))
        self.connection.setStyleSheet("color:#a4dabe" if index else "color:#a4a6af")


class MainWindow(QMainWindow):
    STEP_CONNECT, STEP_CONFIGURE, STEP_DEPLOY, STEP_HISTORY, STEP_SPEED = range(5)
    pages = ("connect", "device", "log", "history", "speed")

    def __init__(self, history=None):
        super().__init__()
        self.persist_preferences = history is None
        if history is None:
            folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
            try:
                folder.mkdir(parents=True, exist_ok=True, mode=0o700)
                history = History(folder / "devices.sqlite3")
            except (OSError, sqlite3.Error):
                history = History(":memory:")
                QMessageBox.warning(self, tr("storage_error"), tr("memory_only"))
        self.history = history
        self._worker: Optional[QThread] = None
        self._last_output_path: str = ""
        self.info = dict(existing=False, peers=[], blocked="", forwarding=True)
        self.connected = self.busy = False
        self.host_key = None
        self._init_ui()

    def closeEvent(self, event):
        if self.busy or any(worker.isRunning() for worker in self.findChildren(QThread)):
            event.ignore()
            self.setWindowTitle(tr("wait"))
            return
        event.accept()

    def bind(self, widget, key, method="setText"):
        setter = getattr(widget, method)
        self.bindings.append((setter, key))
        setter(tr(key))
        return widget

    def button(self, key, callback, style="", glyph=""):
        w = Button("", style, glyph)
        w.clicked.connect(callback)
        return self.bind(w, key)

    def text(self, key, role="caption"):
        return self.bind(label("", role, True), key)

    def field(self, key, widget, extra=None):
        container = QWidget()
        col = layout_box(container, 0, 6)
        caption = self.bind(label("", "field"), key)
        caption.setBuddy(widget)
        col.addWidget(caption)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(widget, 1)
        if extra is not None:
            row.addWidget(extra)
        col.addLayout(row)
        return container

    def _init_ui(self):
        self.bindings = []
        self.result = []
        self.last_test = ""
        self.setWindowTitle("Urban’s Cannon  ·  " + APP_VERSION)
        self.setStyleSheet(STYLE)
        self.setMinimumSize(700, 485)
        self.resize(1010, 704)
        root = QWidget()
        root.setObjectName("workspace")
        self.setCentralWidget(root)
        split = layout_box(root, 0, 0, True)
        self.stepper = Navigation(self)
        split.addWidget(self.stepper)
        self.stack = QStackedWidget()
        split.addWidget(self.stack, 1)
        self.sections = []
        for name in self.pages:
            area, box = scroll_page()
            box.addWidget(PageHeader(self.text("nav_" + name, "title"),
                                     self.text("intro_" + name), len(self.sections)))
            self.stack.addWidget(area)
            self.sections.append(box)
        self._build_connection_page()
        self._build_vpn_page()
        self._build_log_page()
        self._build_history()
        self._build_speed()
        for box in self.sections:
            box.addStretch(1)
        self.status = QProgressBar()
        self.status.setRange(0, 0)
        self.status.setTextVisible(False)
        self.status.setFixedHeight(4)
        self.status.hide()
        self.sections[0].insertWidget(1, self.status)
        self._retranslate()
        for field in (self.host_input, self.username_input, self.port_input, self.key_input, self.password_input):
            field.textChanged.connect(self._invalidate)
        self.auth_combo.currentIndexChanged.connect(self._invalidate)
        self.host_input.setFocus()

    def _build_connection_page(self):
        box = self.sections[0]
        card = panel(box)
        header = QHBoxLayout()
        badge = QLabel()
        badge.setPixmap(icon("shield", "#efb682").pixmap(21, 21))
        header.addWidget(badge)
        header.setSpacing(9)
        header.addWidget(self.text("access", "heading"), 1)
        card.addLayout(header)
        self.host_input = self.bind(QLineEdit(), "placeholder_host", "setPlaceholderText")
        self.port_input = QLineEdit("22")
        self.account = QComboBox()
        self.account.setEditable(True)
        self.account.setInsertPolicy(QComboBox.NoInsert)
        self.account.addItems(["root", "ubuntu", "debian", "admin"])
        self.username_input = self.account.lineEdit()
        self.bind(self.account, "account_tip", "setToolTip")
        self.auth_combo = AuthSwitch()
        self.bind(self.auth_combo, "method", "setAccessibleName")
        self.host_input.setObjectName("numeric")
        self.port_input.setObjectName("numeric")
        for widget, glyph in ((self.host_input, "language"), (self.username_input, "user")):
            widget.addAction(icon(glyph), QLineEdit.LeadingPosition)
        card.addWidget(WrapRow(self.field("host", self.host_input), self.field("ssh_port_short", self.port_input),
                               ratios=[3, 1], threshold=380))
        card.addWidget(WrapRow(self.field("login_user", self.account),
                               self.field("method", self.auth_combo), threshold=400))
        self.password_input = self.bind(QLineEdit(), "placeholder_password", "setPlaceholderText")
        self.password_input.addAction(icon("lock"), QLineEdit.LeadingPosition)
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.returnPressed.connect(self._on_connect)
        self.password_group = self.field("password_short", self.password_input)
        self.key_input = self.bind(QLineEdit(), "placeholder_key", "setPlaceholderText")
        self.key_input.addAction(icon("key"), QLineEdit.LeadingPosition)
        self.key_browse_btn = self.button("browse", self._browse_key)
        self.key_group = self.field("ssh_key", self.key_input, self.key_browse_btn)
        self.key_group.hide()
        card.addWidget(self.password_group)
        card.addWidget(self.key_group)
        self.auth_combo.currentIndexChanged.connect(self._on_auth_changed)
        card.addWidget(line())
        self.connect_btn = self.button("connect_action", self._on_connect, "primary", "arrow")
        self.connect_btn.setLayoutDirection(Qt.RightToLeft)
        card.addWidget(WrapRow(self.text("privacy"), self.connect_btn, ratios=[1, 0], threshold=430))
        self.status_label = label("", "alert", True)
        box.addWidget(self.status_label)
        self.status_label.hide()
        self.recent_panel = QWidget()
        recent = layout_box(self.recent_panel, 0, 8)
        recent.addWidget(self.text("recent", "heading"))
        self.recent = QComboBox()
        self.recent.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.bind(self.recent, "recent", "setAccessibleName")
        recent.addWidget(WrapRow(self.recent, self.button("reuse", self._reuse), ratios=[1, 0], threshold=400))
        box.addWidget(self.recent_panel)
        self._recent_servers()
        box.addWidget(WrapRow(self.text("sr_help"), self.button("sr_open", self._choose_transfer),
                              ratios=[1, 0], threshold=480))

    def _choose_transfer(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("sr_file"), str(Path.home() / "Desktop"), tr("dlg_wg_conf"))
        if path:
            self._transfer(path)

    def _transfer(self, path):
        from shadowrocket import Transfer
        try:
            dialog = Transfer(self, path)
        except (ValueError, OSError):
            QMessageBox.warning(self, "Shadowrocket", tr("sr_invalid"))
            return
        dialog.exec()
        dialog.deleteLater()

    def _recent_servers(self):
        self.recent.clear()
        try:
            for info in self.history.servers():
                self.recent.addItem(info["site"])
        except (sqlite3.Error, ValueError):
            self._log(tr("storage_error"))
        self.recent_panel.setVisible(self.recent.count() > 0)

    def _reuse(self):
        host, _, port = self.recent.currentText().rpartition(":")
        if host and port.isdigit():
            self.password_input.clear()
            self.key_input.clear()
            self.host_input.setText(host.strip("[]"))
            self.port_input.setText(port)
            try:
                self.username_input.setText(self.history.preset(self._site()) or "root")
            except sqlite3.Error:
                self._log(tr("storage_error"))
            self._invalidate()
            (self.key_input if self.auth_combo.currentIndex() else self.password_input).setFocus()

    def _build_vpn_page(self):
        box = self.sections[1]
        self.node = label("", "heading", True)
        self.refresh_btn = self.button("refresh", self._refresh, glyph="refresh")
        self.devices_btn = self.button("devices", self._devices, glyph="devices")
        actions = WrapRow(self.devices_btn, self.refresh_btn)
        box.addWidget(WrapRow(self.node, actions, ratios=[1, 0], threshold=460))
        self.health = label("", "alert", True)
        self.repair_btn = self.button("fix_forward", self._repair, glyph="settings")
        box.addWidget(WrapRow(self.health, self.repair_btn, ratios=[1, 0], threshold=430))
        self.diagnostics = label("", "caption", True)
        box.addWidget(self.diagnostics)
        card = panel(box)
        card.addWidget(self.text("new_profile", "heading"))
        self.client_name_input = self.bind(QLineEdit(), "name_hint", "setPlaceholderText")
        self.client_name_input.setMaxLength(63)
        self.client_addr_input = QLineEdit()
        self.client_addr_input.setObjectName("numeric")
        self.auto = self.bind(QCheckBox(), "automatic")
        self.auto.setChecked(True)
        card.addWidget(WrapRow(self.field("device_name", self.client_name_input),
                               self.field("assigned", self.client_addr_input, self.auto),
                               ratios=[4, 5], threshold=500))
        self.output_path_input = QLineEdit()
        self.out_browse_btn = self.button("browse", self._browse_output, glyph="folder")
        card.addWidget(self.field("storage", self.output_path_input, self.out_browse_btn))
        self.hint = label("", "alert", True)
        card.addWidget(self.hint)
        self.persist = self.bind(QCheckBox(), "persist")
        self.persist.setChecked(True)
        self.bind(self.persist, "fix_confirm", "setToolTip")
        card.addWidget(self.persist)
        card.addWidget(line())
        self.deploy_btn = Button("", "primary", "plus")
        self.deploy_btn.clicked.connect(self._on_deploy)
        self.settings_btn = self.button("open_settings", self._settings, glyph="settings")
        card.addWidget(WrapRow(self.settings_btn, self.deploy_btn))
        self._build_options()
        self.client_name_input.textChanged.connect(self._update_output_path)
        self.client_name_input.textChanged.connect(self._preview)
        self.client_addr_input.textEdited.connect(self._preview)
        self.output_path_input.textChanged.connect(self._preview)
        self.auto.toggled.connect(self._preview)

    def _build_options(self):
        self.options = QDialog(self)
        self.options.resize(540, 600)
        layout = layout_box(self.options, 0, 0)
        area, box = scroll_page()
        layout.addWidget(area)
        self.options_hint = label("", "caption", True)
        box.addWidget(self.options_hint)
        self.wg_port_input = QLineEdit("51820")
        self.wg_port_input.editingFinished.connect(self._device_labels)
        self.server_addr_input = QLineEdit("10.8.0.1/24")
        self.subnet_input = QLineEdit("10.8.0.0/24")
        self.dns_input = QLineEdit("1.1.1.1, 8.8.8.8")
        self.allowed_ips_input = QLineEdit("0.0.0.0/0")
        self.mtu_input = QComboBox()
        self.mtu_input.addItems(["", "1420", "1380", "1280"])
        box.addWidget(WrapRow(self.field("listen_port", self.wg_port_input),
                              self.field("vpn_subnet", self.subnet_input), threshold=375))
        box.addWidget(self.field("server_addr", self.server_addr_input))
        box.addWidget(self.field("dns", self.dns_input))
        box.addWidget(self.field("allowed_ips", self.allowed_ips_input))
        box.addWidget(self.field("MTU", self.mtu_input))
        box.addWidget(self.text("mtu_tip"))
        box.addWidget(WrapRow(self.button("cancel", self.options.reject),
                              self.button("apply", self.options.accept, "primary")))

    def _build_log_page(self):
        box = self.sections[2]
        self.log_summary = label("", "heading", True)
        self.log_summary.hide()
        box.addWidget(self.log_summary)
        self.log_view = self.bind(QPlainTextEdit(), "log_empty", "setPlaceholderText")
        self.log_view.setObjectName("console")
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(290)
        self.log_view.setMaximumBlockCount(2000)
        box.addWidget(self.log_view)
        self.open_finder_btn = self.button("show_finder", self._on_open_finder)
        self.open_finder_btn.setEnabled(False)
        self.transfer_btn = self.button("sr_open", lambda: self._transfer(self._last_output_path), "primary")
        self.transfer_btn.setEnabled(False)
        box.addWidget(self.transfer_btn)
        box.addWidget(WrapRow(self.button("clear_log", self._on_clear_log), self.open_finder_btn))

    def _settings(self):
        self.options.setWindowTitle(tr("details"))
        edits = [self.wg_port_input, self.subnet_input, self.server_addr_input,
                 self.dns_input, self.allowed_ips_input]
        values = [w.text() for w in edits]
        mtu = self.mtu_input.currentIndex()
        if not self.options.exec():
            for w, text in zip(edits, values):
                w.setText(text)
            self.mtu_input.setCurrentIndex(mtu)
        self._preview()

    def _preview(self):
        self.client_addr_input.setReadOnly(self.auto.isChecked())
        issue = ""
        try:
            if self.auto.isChecked():
                addr = next_address(self.server_addr_input.text(), self.info["peers"])
                self.client_addr_input.setText(addr)
                if not addr:
                    issue = tr("full")
            else:
                addr = self.client_addr_input.text().strip()
                if not addr:
                    raise ValueError()
                next_address(self.server_addr_input.text(), self.info["peers"], addr)
        except ValueError:
            issue = tr("invalid_ip")
        name = self.client_name_input.text().strip().casefold()
        if name and any(p["name"].casefold() == name for p in self.info["peers"]):
            issue = tr("duplicate")
        self.issue = issue
        exists = os.path.lexists(os.path.expanduser(self.output_path_input.text()))
        self.hint.setText(issue or (tr("path_hint") if exists else ""))
        self.hint.setVisible(bool(self.hint.text()))
        self.deploy_btn.setEnabled(bool(name and self.connected and not self.busy
                                        and not issue and not self.info["blocked"]))

    def _site(self):
        return endpoint(self.host_input.text(), self.port_input.text() or 22)

    def _remember(self):
        try:
            self.history.save(self._site(), self.info)
        except (sqlite3.Error, ValueError) as exc:
            self._log(f"{tr('storage_error')} · {exc}")

    def _build_history(self):
        box = self.sections[3]
        card = panel(box)
        self.chooser = QComboBox()
        self.chooser.setMinimumContentsLength(12)
        self.chooser.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.chooser.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.chooser.currentIndexChanged.connect(self._reload_site)
        self.forget_btn = self.button("clear_snapshot", self._forget)
        self.bind(self.chooser, "choose_site", "setAccessibleName")
        card.addWidget(WrapRow(self.chooser, self.forget_btn, ratios=[1, 0], threshold=440))
        self.snapshot = label("", "caption", True)
        card.addWidget(self.snapshot)
        self.tabs = QTabWidget()
        self.tabs.setMinimumHeight(310)
        card.addWidget(self.tabs)
        box.addWidget(self.text("snap_note"))

    def _show_history(self, selected=None, speeds=False):
        try:
            entries = self.history.servers()
        except (sqlite3.Error, ValueError) as exc:
            QMessageBox.warning(self, tr("storage_error"), str(exc))
            return
        self.records = {s["site"]: s for s in entries}
        self.chooser.blockSignals(True)
        self.chooser.clear()
        self.chooser.addItem(tr("this_device"), "")
        for site, data in self.records.items():
            self.chooser.addItem(f"{site}   ·   {tr('devices')}  {len(data['peers'])}", site)
        index = self.chooser.findData(selected) if selected is not None else min(1, len(entries))
        self.chooser.setCurrentIndex(max(0, index))
        self.chooser.blockSignals(False)
        self._reload_site()
        if speeds:
            self.tabs.setCurrentIndex(self.tabs.count() - 1)

    def _reload_site(self):
        site = self.chooser.currentData() or ""
        while self.tabs.count():
            page = self.tabs.widget(0)
            self.tabs.removeTab(0)
            page.deleteLater()
        if site:
            info = self.records[site]
            stamp = info["updated"][:19].replace("T", " ")
            self.snapshot.setText(f"{tr('snap_time')}   {stamp}    ·    {info['server'] or tr('first')}")
            self.tabs.addTab(self._peer_table(info["peers"]), tr("devices"))
        else:
            self.snapshot.setText(tr("history_hint" if not self.records else "this_device"))
        try:
            samples = self.history.samples(site)
        except (sqlite3.Error, ValueError) as exc:
            self.snapshot.setText(f"{tr('storage_error')} · {exc}")
            samples = []
        self.forget_btn.setEnabled(bool(site or samples))
        self.tabs.addTab(self._sample_table(samples), tr("speed_history"))

    def _peer_table(self, peers):
        if not peers:
            return self.text_once("empty_devices")
        page = QWidget()
        col = layout_box(page, 0, 10)
        col.setContentsMargins(0, 10, 0, 0)
        search = QLineEdit()
        search.addAction(icon("search"), QLineEdit.LeadingPosition)
        search.setPlaceholderText(tr("search"))
        search.setAccessibleName(tr("search"))
        col.addWidget(search)
        rows = []
        for peer in peers:
            stamp = peer.get("handshake", 0)
            try:
                seen = datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M") if stamp else tr("never")
            except (ValueError, OverflowError, OSError):
                seen = tr("never")
            live = peer.get("live")
            source = "both" if live and peer.get("saved") else "live" if live else "saved"
            traffic = (f"{peer.get('rx',0)/1048576:.1f} / {peer.get('tx',0)/1048576:.1f} MiB"
                       if live else "—")
            rows.append((peer["name"] or tr("unnamed"), ", ".join(peer["routes"]), seen, traffic, tr(source)))
        table = data_table([tr(k) for k in ("device", "address", "seen", "traffic", "state")], rows, devices=True)
        table.setSortingEnabled(True)
        table.sortItems(0, Qt.AscendingOrder)

        def filter_rows(value):
            for i in range(table.rowCount()):
                table.setRowHidden(i, not any(value.casefold() in table.item(i, j).text().casefold()
                                               for j in (0, 1)))
        search.textChanged.connect(filter_rows)
        table.horizontalHeader().sortIndicatorChanged.connect(lambda *_: filter_rows(search.text()))
        col.addWidget(table)
        col.addWidget(label(tr("inventory_hint"), "caption", True))
        return page

    def _sample_table(self, samples):
        if not samples:
            return self.text_once("no_samples")
        rows = []
        for stamp, data in samples:
            for i, sample in enumerate(data):
                kind = tr("scope_vps" if i else "scope_local")
                rows.append((stamp[:19].replace("T", " "), kind, *self._metrics(sample)))
        page = QWidget()
        box = layout_box(page, 0, 8)
        box.setContentsMargins(0, 10, 0, 0)
        box.addWidget(data_table([tr(k) for k in ("time", "route_test_label", "route", "single",
                                                  "parallel", "transfer", "first_ms")], rows))
        box.addWidget(self.text_once("test_unit"))
        return page

    @staticmethod
    def _metrics(sample):
        if not sample:
            return (tr("failed_sample"), "—", "—", "—", "—")
        return (sample["ip"] or "—", *(str(sample[k]) if sample.get(k) is not None else "—"
                  for k in ("mbps", "parallel", "transfer", "first_ms")))

    def _forget(self):
        if QMessageBox.question(self, tr("forget"), tr("forget_q")) == QMessageBox.Yes:
            try:
                self.history.forget(self.chooser.currentData())
                self._show_history()
            except sqlite3.Error as exc:
                QMessageBox.warning(self, tr("storage_error"), str(exc))

    def _devices(self):
        self._navigate(self.STEP_HISTORY, self._site())

    def _build_speed(self):
        box = self.sections[4]
        card = panel(box)
        self.mode = QComboBox()
        self.mode.addItems(["", ""])
        self.mode.setCurrentIndex(1)
        self.bind(self.mode, "test_mode", "setAccessibleName")
        card.setSpacing(11)
        self.local_test = self.button("route_test", lambda: self._speed(True), "primary", "play")
        self.speed_btn = self.button("pair_test", lambda: self._speed(False))
        card.addWidget(WrapRow(self.mode, self.local_test, self.speed_btn, ratios=[1, 0, 0]))
        card.addWidget(self.text("speed_tip"))
        self.speed_status = label("", "caption", True)
        card.addWidget(self.speed_status)
        self.results = panel(box)
        self.results.setSpacing(12)
        tools = panel(box)
        tools.addWidget(self.text("mtu_note"))
        self.copy_mtu = QComboBox()
        self.copy_mtu.addItems(["1380", "1280", "1420"])
        self.copy_mtu.setAccessibleName("MTU")
        tools.addWidget(WrapRow(self.copy_mtu, self.button("choose_copy", self._copy_profile),
                                ratios=[1, 2]))

    def _copy_profile(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("choose_profile"),
                                              str(Path.home() / "Desktop"), tr("dlg_wg_conf"))
        if not path:
            return
        try:
            new_path = mtu_copy(path, self.copy_mtu.currentText())
            QMessageBox.information(self, tr("copy_saved"), f"{new_path}\n\n{tr('mtu_note')}")
            _reveal_in_file_manager(new_path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr("error"), str(exc))

    def _speed(self, local_only=False):
        if self.busy or (not local_only and not self.connected):
            return
        detailed = self.mode.currentIndex() == 1
        question = tr("local_prompt" if local_only else "speed_prompt").replace("5 MB", "10 MB" if detailed else "5 MB")
        if QMessageBox.question(self, tr("speed"), question) != QMessageBox.Yes:
            return
        self._sample_site = "" if local_only else self._site()
        config = None if local_only else self._gather_config(True)
        self._set_buttons_enabled(False)
        self.speed_status.setText(tr("running_local" if local_only else "speed_running"))
        self._worker = QueryWorker(config, self, lambda cfg: measure(cfg, detailed))
        self._worker.result.connect(self._speed_finished)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _speed_finished(self, result, error):
        self._set_buttons_enabled(True)
        self.speed_status.setText(error or tr("speed_done"))
        if error:
            return
        self.result = result
        self.last_test = self._sample_site
        if any(value for value, _ in result):
            try:
                if self.last_test and not any(s["site"] == self.last_test for s in self.history.servers()):
                    self._remember()
                self.history.add_sample(self.last_test, result)
            except (ValueError, sqlite3.Error):
                self.speed_status.setText(tr("storage_error"))
        self._render_speed()

    def _render_speed(self):
        while self.results.count():
            w = self.results.takeAt(0).widget()
            w.hide()
            w.deleteLater()
        add = self.results.addWidget
        if self.result:
            def maximum(keys):
                return max([.001] + [row.get(k) or 0 for row, _ in self.result if row for k in keys])
            max_speed = maximum(("mbps", "parallel", "transfer"))
            max_time = maximum(("first_ms",))
            if self.last_test:
                add(label(self.last_test, "heading", True))
            for i, (sample, error) in enumerate(self.result):
                kind = tr("scope_vps" if i else "scope_local")
                if not sample:
                    add(label(f"{kind} · {tr('failed_sample')} · {error}", "alert", True))
                    continue
                ip, single, parallel, transfer, wait = self._metrics(sample)
                if i:
                    add(line())
                add(label(f"{kind}   ·   {ip}   {sample['colo']}", "route", True))
                values = [("single", single), ("first_ms", wait)]
                if "parallel" in sample:
                    values[1:1] = [("parallel", parallel), ("transfer", transfer)]
                tiles = []
                for key, number in values:
                    tile = QWidget()
                    box = layout_box(tile, 0, 3)
                    is_time = key == "first_ms"
                    unit = "ms" if is_time else "Mbps"
                    box.addWidget(label(f"{tr(key)}  /  {unit}", "unit", True))
                    box.addWidget(label(number, "value", True))
                    bar = QProgressBar()
                    bar.setObjectName("wait" if is_time else "throughput")
                    bar.setRange(0, 1000)
                    bar.setFixedHeight(4)
                    bar.setTextVisible(False)
                    bar.setAccessibleName(f"{tr(key)} {number} {unit}")
                    scale = max_time if is_time else max_speed
                    bar.setValue(round(1000 * float(number) / scale) if number != "—" else 0)
                    box.addWidget(bar)
                    tiles.append(tile)
                add(WrapRow(*tiles, threshold=110 * len(tiles)))
            add(self.text_once("relative"))
            local = self.result[0][0]
            remote = self.result[1][0] if len(self.result) > 1 else None
            if local and remote:
                if local["ip"] and remote["ip"]:
                    add(self.text_once("same_exit" if local["ip"] == remote["ip"] else "diff_exit"))
                a, b = local["mbps"], remote["mbps"]
                if max(a, b) > min(a, b) * 1.35:
                    add(self.text_once("slow_path" if a < b else "slow_vps"))
            if local and (local.get("parallel") or 0) > local["mbps"] * 1.25:
                add(self.text_once("parallel_hint"))
            add(self.text_once("compare_hint"))
        else:
            add(self.text_once("empty_speed"))
        view = Button(tr("speed_history"))
        add(view)
        view.clicked.connect(
            lambda: self._navigate(self.STEP_HISTORY, self.last_test, True))


    def _log(self, text: str):
        self.log_view.appendPlainText(text)
        sb = self.log_view.verticalScrollBar()
        if sb:
            sb.setValue(sb.maximum())

    def _gather_config(self, connection_only=False) -> DeployConfig:
        auth_method = "password" if self.auth_combo.currentIndex() == 0 else "key"
        return DeployConfig(
            host=self.host_input.text(),
            ssh_port=int(self.port_input.text() or "22"),
            ssh_username=self.username_input.text(),
            auth_method=auth_method,
            password=self.password_input.text(),
            ssh_key_path=self.key_input.text(),
            wg_listen_port=51820 if connection_only else int(self.wg_port_input.text() or "51820"),
            client_name=self.client_name_input.text(),
            vpn_subnet=self.subnet_input.text(),
            server_vpn_address=self.server_addr_input.text(),
            client_vpn_address="" if self.auto.isChecked() else self.client_addr_input.text(),
            host_key=self.host_key,
            expected_existing=self.info["existing"],
            mtu=self.mtu_input.currentText() if self.mtu_input.currentIndex() else "",
            dns=self.dns_input.text(),
            allowed_ips=self.allowed_ips_input.text(),
            output_path=self.output_path_input.text(),
        )

    def _validate_inputs(self, connection_only=False) -> Optional[str]:
        try:
            config = self._gather_config(connection_only)
        except ValueError as e:
            return str(e)
        errors = config.validate(connection_only)
        return errors[0] if errors else None

    def _browse_key(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("dlg_select_key"), os.path.expanduser("~/.ssh"), tr("dlg_all_files"))
        if path:
            self.key_input.setText(path)

    def _browse_output(self):
        path, _ = QFileDialog.getSaveFileName(
            self, tr("dlg_save_config"),
            os.path.join(os.path.expanduser("~"), "Desktop",
                         f"{self.client_name_input.text() or 'client'}-wireguard.conf"),
            tr("dlg_wg_conf"))
        if path:
            self.output_path_input.setText(path)

    def _update_output_path(self, name: str):
        path = default_output(self.host_input.text().strip(), int(self.port_input.text() or "22"), name.strip())
        self.output_path_input.setText(str(path))
        self.output_path_input.setToolTip(str(path))

    def _navigate(self, index, selected=None, speeds=False):
        if index == self.STEP_CONFIGURE and not self.connected:
            index = self.STEP_CONNECT
        if index == self.STEP_CONNECT:
            self._recent_servers()
        if index == self.STEP_HISTORY:
            if selected is None and self.connected:
                selected = self._site()
            self._show_history(selected, speeds)
        self.stack.setCurrentIndex(index)
        self.stepper.buttons[index].setChecked(True)
        self.stack.currentWidget().verticalScrollBar().setValue(0)

    def _toggle_language(self):
        set_lang("zh" if i18n.LANG == "en" else "en")
        if self.persist_preferences:
            QSettings().setValue("preferences/language", i18n.LANG)
        self._retranslate()

    def _retranslate(self):
        for setter, key in self.bindings:
            setter(tr(key))
        self.lang_btn.setText("English" if i18n.LANG == "zh" else "简体中文")
        for i, key in enumerate(("auth_password", "auth_key")):
            self.auth_combo.setItemText(i, tr(key))
        for i, key in enumerate(("quick", "detailed")):
            self.mode.setItemText(i, tr(key))
        self.mtu_input.setItemText(0, tr("default_mtu"))
        self.speed_status.setText(self._site() if self.connected else tr("locked_tip_speed"))
        self.speed_btn.setEnabled(self.connected and not self.busy)
        self._device_labels()
        self._render_speed()
        if self.stack.currentIndex() == self.STEP_HISTORY:
            self._show_history(self.chooser.currentData(), self.tabs.currentIndex() == 1)
        self.stepper.set_max_enabled(self.stepper._max_enabled)
        for row in self.findChildren(WrapRow):
            row.reflow()

    def _device_labels(self):
        existing = self.info["existing"]
        self.node.setText(self.host_input.text().strip() + "   ·   " + (self.info.get("server") or tr("first")))
        self.devices_btn.setText(f"{tr('devices')}  {len(self.info['peers'])}")
        self.deploy_btn.setText(tr("new_device" if existing else "deploy_vpn"))
        self.options_hint.setText(tr("read_only" if existing else "network_edit"))
        warning = self.info["blocked"] or ("" if self.info["forwarding"] else tr("forward_off"))
        notes = []
        if self.info.get("os"):
            notes.append(tr("network_status").format(self.info["os"], self.info["egress"] or "—",
                                                      tr("on_state" if self.info["forwarding"] else "off_state")))
        notes.append(tr("port_note").format(self.wg_port_input.text()))
        if self.info.get("conflicts"):
            notes.append(tr("conflict_note") + " · " + ", ".join(self.info["conflicts"]))
        if self.info.get("nat") is False or self.info.get("forward_rules") is False:
            notes.append(tr("rules_note"))
        if self.info.get("autostart") is False:
            notes.append(tr("start_note"))
        self.health.setText(warning or tr("health_title"))
        self.health.setObjectName("alert" if warning else "heading")
        self.health.style().unpolish(self.health)
        self.health.style().polish(self.health)
        self.diagnostics.setText("\n".join(notes))
        self.repair_btn.setVisible(existing and not self.info["blocked"])
        self.repair_btn.setEnabled(self.connected and not self.busy)
        self.persist.setVisible(not self.info.get("managed", False) or bool(self.info.get("conflicts")))
        self._preview()

    def _open_help(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("help_title"))
        dialog.resize(590, 525)
        col = layout_box(dialog, 22, 16)
        col.addWidget(self.text_once("help_title", "title"))
        browser = QTextBrowser()
        browser.setPlainText("\n\n".join(tr(k) for k in
            ("guide_connect", "guide_add", "guide_snap", "speed_tip", "mtu_note", "guide_key")))
        col.addWidget(browser)
        done = Button(tr("help_got_it"), "primary")
        done.clicked.connect(dialog.accept)
        col.addWidget(done)
        dialog.exec()
        dialog.deleteLater()

    @staticmethod
    def text_once(key, role="caption"):
        return label(tr(key), role, True)

    def _on_auth_changed(self, index):
        self.password_group.setVisible(index == 0)
        self.key_group.setVisible(index == 1)

    def _set_buttons_enabled(self, enabled):
        self.busy = not enabled
        if enabled:
            self.setWindowTitle("Urban’s Cannon  ·  " + APP_VERSION)
        self.recent_panel.setEnabled(enabled)
        self.stepper.setEnabled(enabled)
        self.status.setVisible(not enabled and self.stack.currentIndex() == self.STEP_CONNECT)
        for field in (self.host_input, self.port_input, self.account, self.auth_combo,
                      self.key_input, self.password_input, self.key_browse_btn, self.connect_btn,
                      self.client_addr_input, self.client_name_input, self.auto, self.out_browse_btn,
                      self.output_path_input, self.settings_btn, self.refresh_btn, self.devices_btn,
                      self.mode, self.local_test, self.repair_btn, self.persist):
            field.setEnabled(enabled)
        self.speed_btn.setEnabled(enabled and self.connected)
        self._preview()

    def _invalidate(self):
        self.connected = False
        self.host_key = None
        self.stepper.set_max_enabled(self.STEP_CONNECT)
        self.speed_btn.setEnabled(False)
        self.speed_status.setText(tr("locked_tip_speed"))
        self.status_label.hide()
        self._preview()

    def _on_connect(self):
        self._query(False)

    def _refresh(self):
        self._query(True)

    def _repair(self):
        if self.busy or not self.connected:
            return
        if QMessageBox.question(self, tr("fix_forward"), tr("fix_confirm"),
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        config = self._gather_config(True)
        config.server_vpn_address = self.info["server"]
        config.wg_listen_port = self.info["port"]
        self._set_buttons_enabled(False)
        self._worker = QueryWorker(config, self, repair_forwarding)
        self._worker.result.connect(self._repaired)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _repaired(self, info, error):
        self._set_buttons_enabled(True)
        if error or not info or not info.get("forwarding"):
            QMessageBox.warning(self, tr("error"), error or tr("forward_off"))
            return
        self.info = info
        self._device_labels()
        self._remember()
        self._log(tr("fix_ok"))
        if info.get("sysctl_backup"):
            self._log("sysctl backup · " + info["sysctl_backup"])
        QMessageBox.information(self, tr("fix_forward"), tr("fix_ok"))

    def _query(self, refresh):
        if self.busy:
            return
        error = self._validate_inputs(True)
        if error:
            self.status_label.setText(error)
            self.status_label.show()
            return
        try:
            self._site()
        except (UnicodeError, ValueError) as exc:
            self.status_label.setText(str(exc))
            self.status_label.show()
            return
        self._set_buttons_enabled(False)
        self.connect_btn.setText(tr("connecting"))
        self.status_label.hide()
        self.refresh_btn.setText(tr("working"))
        self._refreshing = refresh
        self._worker = QueryWorker(self._gather_config(True), self)
        self._worker.result.connect(self._on_connect_finished)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_connect_finished(self, info, error):
        self.connected = not error
        self._set_buttons_enabled(True)
        self.connect_btn.setText(tr("connect_action"))
        self.refresh_btn.setText(tr("refresh"))
        if error:
            self._invalidate()
            self._navigate(self.STEP_CONNECT)
            self.status_label.setText(error)
            self.status_label.show()
            return
        self.speed_status.setText(self._site())
        if self.last_test and self.last_test != self._site():
            self.result = []
            self.last_test = ""
            self._render_speed()
        self.host_key = self._worker.config.host_key
        if not self._refreshing:
            self.transfer_btn.setEnabled(False)
            self.open_finder_btn.setEnabled(False)
            self._last_output_path = ""
        self.info = info
        self.persist.setChecked(True)
        self._remember()
        try:
            self.history.remember_preset(self._site(), self.username_input.text().strip())
        except sqlite3.Error:
            self._log(tr("storage_error"))
        self._log(f"{self._site()} · {tr('devices')} {len(info['peers'])} · {info['server'] or tr('first')}")
        if info["existing"] or not self._refreshing:
            addr = info["server"] or "10.8.0.1/24"
            self.server_addr_input.setText(addr)
            self.subnet_input.setText(str(IPv4Interface(addr).network))
            self.wg_port_input.setText(str(info["port"] or 51820))
        for w in (self.server_addr_input, self.subnet_input, self.wg_port_input):
            w.setReadOnly(info["existing"])
        if not self._refreshing:
            self.auto.setChecked(True)
            self.client_name_input.clear()
            self._update_output_path("")
        self._device_labels()
        self.stepper.set_max_enabled(self.STEP_CONFIGURE)
        self._navigate(self.STEP_CONFIGURE)

    def _on_deploy(self):
        if not self.connected or self.busy:
            return
        self._preview()
        error = self.issue or self.info["blocked"] or self._validate_inputs()
        if error:
            QMessageBox.warning(self, tr("error"), error)
            self._log(f"{tr('log_error_prefix')}{error}")
            self.log_summary.show()
            self.log_summary.setText(tr("status_validation_failed"))
            return
        persist = self.persist.isChecked() and not self.persist.isHidden() and bool(self.info.get("os"))
        if persist and QMessageBox.question(self, tr("persist"), tr("fix_confirm"),
                                             QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        self._log(tr("log_separator"))
        self._log(f"{self._site()} · {tr('log_deploy_start')}")
        self._log(tr("log_separator"))
        self._set_buttons_enabled(False)
        self.open_finder_btn.setEnabled(False)
        self.log_summary.show()
        self.log_summary.setText(tr("status_deploying"))
        self.stepper.set_max_enabled(self.STEP_DEPLOY)
        self._navigate(self.STEP_DEPLOY)
        config = self._gather_config()
        self.transfer_btn.setEnabled(False)
        config.persist = persist
        self._worker = DeployWorker(config, self)
        self._worker.log_signal.connect(self._log)
        self._worker.finished_signal.connect(self._on_deploy_finished)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_deploy_finished(self, success: bool, message: str, output_path: str):
        self._set_buttons_enabled(True)
        if success:
            self._last_output_path = output_path
            cfg = self._worker.config
            self.info.update(existing=True, server=cfg.server_vpn_address, port=cfg.wg_listen_port,
                             forwarding=True)
            self.info["peers"].append(dict(name=cfg.client_name, routes=[cfg.client_vpn_address],
                                           saved=True, live=True, handshake=0, rx=0, tx=0))
            if cfg.report:
                self.info = cfg.report
                self._log(tr("verified_peer"))
                self._log(tr("port_note").format(cfg.wg_listen_port))
                if cfg.report.get("nat") is False or cfg.report.get("forward_rules") is False:
                    self._log(tr("rules_note"))
                if cfg.report.get("autostart") is False:
                    self._log(tr("start_note"))
            self.transfer_btn.setEnabled(True)
            for w in (self.server_addr_input, self.subnet_input, self.wg_port_input):
                w.setReadOnly(True)
            self.client_name_input.clear()
            self.auto.setChecked(True)
            self._device_labels()
            self._remember()
            self.open_finder_btn.setEnabled(True)
            _reveal_in_file_manager(output_path)
            self.log_summary.setText(tr("status_deploy_ok"))
        else:
            self._log(f"{tr('log_error_prefix')}{message}")
            self._log("")
            self._log(tr("log_troubleshooting"))
            self.log_summary.setText(tr("status_deploy_fail"))

    def _on_open_finder(self):
        if self._last_output_path and os.path.exists(self._last_output_path):
            _reveal_in_file_manager(self._last_output_path)
        else:
            self._log(tr("log_file_missing"))

    def _on_clear_log(self):
        self.log_view.clear()
        self.log_summary.clear()
        self.log_summary.hide()
