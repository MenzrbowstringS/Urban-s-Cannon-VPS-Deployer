"""Local-only WireGuard profile transfer. Never log the text or write a QR file."""
import base64
import ipaddress
from pathlib import Path
import re
import time

import qrcode
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QDialog, QApplication, QMessageBox
from ui_kit import Button, label, layout_box
from i18n import tr


def profile(path):
    src = Path(path)
    if src.suffix.lower() != ".conf" or not src.is_file() or src.stat().st_size > 65536:
        raise ValueError()
    text = src.read_text(encoding="utf-8-sig")
    sections = {"[Interface]": {"PrivateKey", "Address", "DNS", "MTU"},
                "[Peer]": {"PublicKey", "PresharedKey", "Endpoint", "AllowedIPs", "PersistentKeepalive"}}
    fields, seen, output = {}, [], []
    for raw in text.splitlines():
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        if line in sections:
            seen.append(line)
            output.append(line)
            continue
        name, eq, value = [s.strip() for s in line.partition("=")]
        if (not seen or not eq or not value or name not in sections[seen[-1]] or name in fields
                or any(ord(c) < 32 for c in value)):
            raise ValueError()
        fields[name] = value
        output.append(f"{name} = {value}")
    if seen != list(sections):
        raise ValueError()
    for key in ("PrivateKey", "PublicKey", "PresharedKey"):
        if key == "PresharedKey" and key not in fields:
            continue
        if len(base64.b64decode(fields.get(key, ""), validate=True)) != 32:
            raise ValueError()
    host, _, port = fields.get("Endpoint", "").rpartition(":")
    if host.startswith("[") and host.endswith("]"):
        ipaddress.IPv6Address(host[1:-1])
    elif not re.fullmatch(r"[a-zA-Z0-9._-]+", host):
        raise ValueError()
    if not port.isdigit() or not 1 <= int(port) <= 65535:
        raise ValueError()
    for key, parse in (("Address", ipaddress.ip_interface), ("AllowedIPs", ipaddress.ip_network),
                       ("DNS", ipaddress.ip_address)):
        if key == "DNS" and key not in fields:
            continue
        for part in fields.get(key, "").split(","):
            parse(part.strip())
    if any(not fields[k].isdigit() for k in ("MTU", "PersistentKeepalive") if k in fields):
        raise ValueError()
    return fields["Endpoint"], fields["Address"], "\n".join(output) + "\n"


def qr_image(text):
    code = qrcode.QRCode(border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
    code.add_data(text, optimize=0)
    code.make(fit=True)
    rows = code.get_matrix()
    n = len(rows)
    raw = bytes(0 if v else 255 for row in rows for v in row)
    return QImage(raw, n, n, n, QImage.Format_Grayscale8).copy()


def expire_clipboard(clipboard, value):
    if clipboard.text() == value:
        clipboard.clear()


class Transfer(QDialog):
    def __init__(self, parent, path):
        super().__init__(parent)
        host, addr, self.payload = profile(path)
        self.setWindowTitle("Shadowrocket")
        self.setMinimumWidth(410)
        self.resize(475, 245)
        box = layout_box(self, 22, 12)
        box.addWidget(label("Shadowrocket", "heading"))
        box.addWidget(label(f"{host}   ·   {addr}", "caption", True))
        box.addWidget(label(tr("transfer_warning"), "alert", True))
        self.picture = label("")
        self.picture.setAlignment(Qt.AlignCenter)
        self.picture.hide()
        box.addWidget(self.picture)
        self.show_button = Button(tr("show_qr"))
        self.show_button.clicked.connect(self.reveal)
        box.addWidget(self.show_button)
        self.copy_button = Button(tr("copy_profile"), "primary")
        self.copy_button.clicked.connect(self.copy_profile)
        box.addWidget(self.copy_button)
        self.note = label(tr("sr_steps"), "caption", True)
        box.addWidget(self.note)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.countdown)
        self.finished.connect(self.clear_payload)

    def reveal(self):
        try:
            image = qr_image(self.payload)
        except qrcode.exceptions.DataOverflowError:
            self.note.setText(tr("qr_large"))
            return
        scale = min(5, 300 // image.width())
        self.picture.setPixmap(QPixmap.fromImage(image.scaledToWidth(image.width() * scale, Qt.FastTransformation)))
        self.picture.show()
        self.show_button.hide()
        self.deadline = time.monotonic() + 60
        self.timer.start(500)
        self.countdown()

    def countdown(self):
        remaining = int(self.deadline - time.monotonic())
        if remaining <= 0:
            self.reject()
        else:
            self.note.setText(tr("scan_seconds").format(remaining))

    def copy_profile(self):
        if QMessageBox.question(self, "Shadowrocket", tr("copy_confirm"),
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        clip, value = QApplication.clipboard(), self.payload
        clip.setText(value)
        def cleanup():
            expire_clipboard(clip, value)
            try:
                QApplication.instance().aboutToQuit.disconnect(cleanup)
            except (RuntimeError, TypeError):
                pass
        QApplication.instance().aboutToQuit.connect(cleanup)
        QTimer.singleShot(60000, cleanup)
        self.accept()

    def clear_payload(self, *_):
        self.timer.stop()
        self.picture.clear()
        self.payload = ""
