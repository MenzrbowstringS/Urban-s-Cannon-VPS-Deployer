"""Exercise the Qt workflow offline, with no server credentials."""
import os
import unittest
from unittest.mock import patch, Mock
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from gui import MainWindow
from history import History
from i18n import set_lang


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_add_and_refresh(self):
        set_lang("zh")
        w = MainWindow(History(":memory:"))
        w._did_intro = True
        w.show()
        w.host_input.setText("example.org")
        w.password_input.setText("test")
        info = dict(server="10.8.0.1/24", existing=True, forwarding=True, blocked="",
                    port=51999, peers=[dict(name="laptop", routes=["10.8.0.2/32"])])
        client = Mock()
        with patch("deployer._create_ssh_client", return_value=client), \
                patch("deployer._request", return_value={"info": info}):
            w._on_connect()
            self.assertTrue(w._worker.wait(2500))
            QTest.qWait(500)
            self.assertEqual(w.stack.currentIndex(), 1)
            self.assertEqual(w.client_addr_input.text(), "10.8.0.3/32")
            self.assertTrue(w.wg_port_input.isReadOnly())
            self.assertEqual(w.wg_port_input.text(), "51999")
            w.client_name_input.setText("Laptop")
            self.assertFalse(w.deploy_btn.isEnabled())
            w.client_name_input.setText("tablet")
            self.assertTrue(w.deploy_btn.isEnabled())
            w.auto.setChecked(False)
            w.client_addr_input.setText("10.8.0.2/32")
            w._preview()
            self.assertFalse(w.deploy_btn.isEnabled())
            w.auto.setChecked(True)
            w._toggle_language()
            with patch("gui._reveal_in_file_manager"), patch("gui.deploy_wireguard") as deploy:
                def simulate(config, log_callback):
                    config.client_vpn_address = "10.8.0.3/32"
                    return "test.conf"
                deploy.side_effect = simulate
                w._on_deploy()
                self.assertTrue(w._worker.wait(2500))
                QTest.qWait(500)
                self.assertEqual(w.stack.currentIndex(), 2)
                self.assertEqual(w.client_addr_input.text(), "10.8.0.4/32")
                self.assertFalse(w.deploy_btn.isEnabled())
            w.host_input.setText("another.example.org")
            self.assertEqual(w.stepper._max_enabled, 0)
            self.assertFalse(w.connected)
        w.close()
