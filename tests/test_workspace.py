"""Desktop regressions. No SSH connection, live profiles or external writes."""
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPoint, QRect, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QProgressBar, QTableWidget, QLineEdit, QMessageBox
from deployer import mtu_copy
from history import History
from gui import MainWindow
from i18n import set_lang
from ui_kit import Button
from main import apply_palette
import server_agent


def fixture():
    return dict(server="10.8.0.1/24", existing=True, forwarding=True, blocked="", port=51820,
                peers=[dict(name="device" + str(i) + "-非常长的设备名称" * 4,
                            saved=True, live=True, routes=[f"10.8.0.{i+2}/32"],
                            rx=3500000, tx=4800000, handshake=1700000000) for i in range(35)])


class Workspace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        apply_palette(cls.app)

    def setUp(self):
        set_lang("zh")
        self.h = History(":memory:")
        self.h.save("192.0.2.3:22", fixture())
        self.w = w = MainWindow(self.h)
        w.host_input.setText("203.0.113.120")
        w.password_input.setText("test")
        w._worker = SimpleNamespace(config=SimpleNamespace(host_key=None))
        w._refreshing = False
        w.show()
        w._on_connect_finished(fixture(), "")
        w.client_name_input.setText("Phone")
        self.settle()

    def tearDown(self):
        self.w.close()
        self.w.deleteLater()
        self.h.db.close()
        self.settle()

    def settle(self):
        for _ in range(5):
            self.app.processEvents()

    def assert_buttons(self, window):
        rects = []
        for b in window.findChildren(Button):
            if not b.isVisible() or b.window() != window:
                continue
            rect = QRect(b.mapTo(window, QPoint(0, 0)), b.size())
            self.assertGreaterEqual(b.width(), b.minimumSizeHint().width(), b.text())
            self.assertGreaterEqual(b.height(), b.fontMetrics().height() + 12, b.text())
            self.assertGreaterEqual(rect.left(), 0, b.text())
            self.assertLessEqual(rect.right(), window.width(), b.text())
            for old, name in rects:
                self.assertFalse(old.intersects(rect), (b.text(), name, rect, old))
            rects.append((rect, b.text()))

    def test_all_pages_locales_and_size_changes(self):
        w = self.w
        for _ in range(2):
            for size in [(700, 485), (820, 570), (968, 700), (1280, 850), (716, 500)]:
                w.resize(*size)
                for index in range(5):
                    w._navigate(index)
                    self.settle()
                    with self.subTest(index=index, size=size, locale=w.lang_btn.text()):
                        self.assertEqual(w.stack.currentWidget().horizontalScrollBar().maximum(), 0)
                        self.assert_buttons(w)
            w._toggle_language()

    def test_auth_control_and_session_state(self):
        w = self.w
        w._navigate(0)
        w.auth_combo.group.button(1).click()
        self.settle()
        self.assertTrue(w.key_group.isVisible())
        self.assertFalse(w.connected)
        self.assertFalse(w.speed_btn.isEnabled())
        w._toggle_language()
        self.assertTrue(w.auth_combo.group.button(1).isChecked())
        w.auth_combo.group.button(0).click()
        self.settle()
        self.assertTrue(w.password_group.isVisible())
        self.assert_buttons(w)

    def test_chart_units_and_missing_parallel(self):
        w = self.w
        w._navigate(4)
        local = dict(ip="203.0.113.5", colo="SJC", mbps=25, parallel=None, transfer=40, first_ms=100)
        remote = dict(local, mbps=50, parallel=100, first_ms=20)
        w._sample_site = w._site()
        w._speed_finished([(local, ""), (remote, "")], "")
        self.settle()
        bars = w.results.parentWidget().findChildren(QProgressBar)
        self.assertEqual(sorted(b.value() for b in bars if b.isVisible() and b.objectName()=="wait"),
                         [200, 1000])
        self.assertEqual(sorted(b.value() for b in bars if b.isVisible() and b.objectName()=="throughput"),
                         [0, 250, 400, 400, 500, 1000])
        for size in [(1010, 704), (700, 485)]:
            w.resize(*size)
            self.settle()
            self.assert_buttons(w)
            self.assertEqual(w.stack.currentWidget().horizontalScrollBar().maximum(), 0)

    def test_auth_and_recent_host_credentials(self):
        w = self.w
        w._navigate(0)
        w.auth_combo.setCurrentIndex(1)
        self.settle()
        self.assertTrue(w.key_group.isVisible())
        self.assertFalse(w.password_group.isVisible())
        w.key_input.setText("fixture")
        w.recent.setCurrentText("192.0.2.3:22")
        w._reuse()
        self.assertFalse(w.connected)
        self.assertFalse(w.password_input.text())
        self.assertFalse(w.key_input.text())
        self.assertEqual(w.host_input.text(), "192.0.2.3")

    def test_switch_sites_and_translate(self):
        w = self.w
        w._devices()
        for i in range(12):
            w.chooser.setCurrentIndex(i % 3)
            self.settle()
            w._toggle_language()
            QTest.qWait(8)
            self.assertEqual(w.tabs.count(), 1 if i % 3 == 0 else 2)
        page = w.tabs.widget(0)
        search = page.findChild(QLineEdit)
        table = page.findChild(QTableWidget)
        search.setText("10.8.0.22/")
        self.assertEqual(sum(not table.isRowHidden(j) for j in range(table.rowCount())), 1)

    def test_empty_history_and_offline(self):
        w = self.w
        self.h.forget("192.0.2.3:22")
        self.h.forget(w._site())
        w._navigate(3)
        self.assertEqual(w.chooser.count(), 1)
        self.assertFalse(w.forget_btn.isEnabled())
        w._invalidate()
        w._navigate(1)
        self.assertEqual(w.stack.currentIndex(), 0)
        self.assertFalse(w.speed_btn.isEnabled())

    def test_settings_cancel_and_restore(self):
        w = self.w
        before = w.dns_input.text()
        def reject():
            w.dns_input.setText("9.9.9.9")
            w.mtu_input.setCurrentIndex(2)
            w.options.reject()
        QTimer.singleShot(60, reject)
        w._settings()
        self.assertEqual(w.dns_input.text(), before)
        self.assertEqual(w.mtu_input.currentIndex(), 0)

    def test_speed_partial_failure_and_history(self):
        w = self.w
        w._navigate(4)
        sample = dict(ip="203.0.113.120", colo="SJC", mbps=18.3, parallel=24.8, transfer=20.1, first_ms=731)
        with patch("gui.measure", return_value=[(sample, ""), (None, "test failure")]), \
                patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            w.speed_btn.click()
            self.assertTrue(w._worker.wait(2500))
            QTest.qWait(80)
        self.assertFalse(w.busy)
        self.assertEqual(self.h.samples(w._site())[0][1], [sample, None])
        w._toggle_language()
        self.settle()
        self.assert_buttons(w)

    def test_worker_error_then_retry(self):
        w = self.w
        w._navigate(0)
        with patch("deployer._create_ssh_client", side_effect=RuntimeError("offline")):
            w._on_connect()
            self.assertTrue(w._worker.wait(2500))
            QTest.qWait(50)
        self.assertTrue(w.status_label.isVisible())
        self.assertFalse(w.connected)
        with patch("deployer._create_ssh_client"), patch("deployer._request", return_value={"info": fixture()}):
            w.connect_btn.click()
            self.assertTrue(w._worker.wait(2500))
            QTest.qWait(50)
        self.assertTrue(w.connected)
        self.assertEqual(w.stack.currentIndex(), 1)


class NetworkTools(unittest.TestCase):
    def test_local_copy_preserves_original_and_existing_mtu(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.conf"
            original = "[Interface]\nPrivateKey = example\n[Peer]\nEndpoint = example.org:51820\n"
            path.write_text(original)
            first = Path(mtu_copy(path, "1380"))
            second = Path(mtu_copy(first, "1420"))
            self.assertEqual(path.read_text(), original)
            self.assertIn("MTU = 1380", first.read_text())
            self.assertEqual(second.read_text(), first.read_text().replace("1380", "1420"))
            self.assertNotEqual(first, Path(mtu_copy(path, "1380")))
            if os.name == "posix":
                self.assertEqual(first.stat().st_mode & 0o777, 0o600)
            path.write_text(original + "PostUp = example\n")
            with self.assertRaises(ValueError):
                mtu_copy(path, "1420")

    def test_parallel_completeness(self):
        def respond(request, timeout):
            if "trace" in request.full_url:
                return io.BytesIO(b"ip=203.0.113.4\ncolo=SJC")
            size = int(request.full_url.split("=")[-1])
            stream = io.BytesIO(bytes(size))
            stream.status = 200
            return stream
        with patch("urllib.request.urlopen", side_effect=respond) as fetch:
            result = server_agent.download_speed(True)
        self.assertEqual(fetch.call_count, 6)
        self.assertGreater(result["parallel"], 0)
        self.assertEqual(result["ip"], "203.0.113.4")

    def test_preserve_single_when_parallel_fails(self):
        body = io.BytesIO(bytes(5000000))
        body.status = 200
        with patch("urllib.request.urlopen", side_effect=[OSError(), body] + [OSError()] * 4):
            result = server_agent.download_speed(True)
        self.assertIsNone(result["parallel"])
        self.assertGreater(result["mbps"], 0)
