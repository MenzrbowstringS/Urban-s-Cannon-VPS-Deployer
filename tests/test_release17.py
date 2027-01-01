"""Offline checks with synthetic host settings and disposable client data."""
import base64
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtTest import QTest
import deployer
from gui import MainWindow, _rounded_logo, APP_VERSION
from history import History
from launch import Launch
from shadowrocket import Transfer, profile, expire_clipboard
import server_agent as agent


class Repair(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = Path(folder.name)
        self.legacy = base / "sysctl.conf"
        self.legacy.write_text("# net.ipv4.ip_forward=0\nnet.ipv4.ip_forward = 0 # old\nvm.swappiness=23\n")
        self.drop = base / "sysctl.d" / "99-zz-urbans-cannon.conf"
        self.drop.parent.mkdir()
        self.forward = base / "forward"
        self.forward.write_text("0")
        env = patch.multiple(agent, SYSCTL=self.legacy, DROPIN=self.drop, FORWARD=self.forward,
                             LOCK=str(base / "lock"))
        env.start()
        self.addCleanup(env.stop)

    def test_restore_and_repeat(self):
        original = self.legacy.read_text()
        with patch.object(agent, "run", side_effect=lambda *a: self.forward.write_text("1")) as cmd:
            backup = agent.persist_forwarding()
            self.assertEqual(Path(backup).read_text(), original)
            self.assertEqual(self.legacy.read_text(), original.replace("0 # old", "1 # old"))
            self.assertEqual(self.drop.read_text(), agent.MANAGED)
            self.assertEqual(agent.persist_forwarding(), "")
            cmd.assert_called_once_with("sysctl", "-q", "-w", "net.ipv4.ip_forward=1")

    def test_failed_repair(self):
        old = self.legacy.read_bytes()
        with patch.object(agent, "run", return_value=""), self.assertRaises(RuntimeError):
            agent.persist_forwarding()
        self.assertFalse(self.drop.exists())
        self.assertEqual(old, self.legacy.read_bytes())

    def test_never_overwrite_another_drop_in(self):
        self.drop.write_text("vm.swappiness=10")
        with self.assertRaises(ValueError):
            agent.persist_forwarding()
        self.assertEqual(self.drop.read_text(), "vm.swappiness=10")

    def test_stale_repair_target(self):
        info = dict(existing=True, server="10.0.0.1/24", port=51820, blocked="")
        with patch.object(agent, "inspect", return_value=info), patch.object(agent, "network_report", side_effect=lambda i:i), \
                patch.object(agent, "persist_forwarding") as fix, self.assertRaises(ValueError):
            agent.repair(dict(server="10.8.0.1/24", port=51820))
        fix.assert_not_called()

    def test_missing_route_blocks(self):
        with patch.object(agent, "system_info", return_value="Debian 12"), \
                patch.object(agent, "run", side_effect=OSError()), patch.object(agent, "conflicts", return_value=[]):
            report = agent.network_report(dict(live=False, blocked=""))
            self.assertIn("egress", report["blocked"])

    def test_distros(self):
        with patch.object(Path, "is_dir", return_value=True):
            for name in ("ubuntu", "debian", "alpine", "centos"):
                with patch.object(Path, "read_text", return_value=f'ID="{name}"\nVERSION_ID="12"'):
                    if name in ("ubuntu", "debian"):
                        self.assertIn(name, agent.system_info().lower())
                    else:
                        with self.assertRaisesRegex(ValueError, "Unsupported OS"):
                            agent.system_info()

    def test_auth_no_retries(self):
        client = Mock()
        client.connect.side_effect = deployer.paramiko.AuthenticationException()
        with patch.object(deployer.paramiko, "SSHClient", return_value=client), self.assertRaises(RuntimeError):
            deployer._create_ssh_client(deployer.DeployConfig("example.org", ssh_username="ubuntu"))
        self.assertEqual(client.connect.call_count, 1)


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name, "example.conf")
        key = base64.b64encode(os.urandom(32)).decode()
        self.src.write_text(deployer._client_config(deployer.DeployConfig("example.org"),
                            dict(address="10.8.0.2/32", public=key), key))
        self.history = History(":memory:")
        self.addCleanup(self.history.db.close)

    def test_import(self):
        endpoint, address, payload = profile(self.src)
        self.assertEqual(endpoint, "example.org:51820")
        self.assertEqual(address, "10.8.0.2/32")
        dialog = Transfer(None, self.src)
        dialog.show()
        self.assertFalse(dialog.picture.isVisible())
        dialog.reveal()
        self.assertTrue(dialog.picture.isVisible())
        self.assertFalse(dialog.picture.pixmap().isNull())
        dialog.deadline = 0
        dialog.countdown()
        self.assertFalse(dialog.isVisible())
        self.assertFalse(dialog.payload)
        self.assertEqual(len(list(self.src.parent.iterdir())), 1)

    def test_unsafe_profile(self):
        original = self.src.read_text()
        for extra in ("[Peer]", "PostUp = bad", "ListenPort = 51820", "Endpoint = other:12"):
            self.src.write_text(original + extra)
            with self.assertRaises(ValueError):
                profile(self.src)

    def test_copy_guard(self):
        clip = Mock()
        clip.text.return_value = "new"
        expire_clipboard(clip, "old")
        clip.clear.assert_not_called()
        expire_clipboard(clip, "new")
        clip.clear.assert_called_once()

    def test_login_presets(self):
        self.history.remember_preset("host:22", "ubuntu")
        self.assertFalse(self.history.preset("host:2022"))
        self.assertEqual(self.history.preset("host:22"), "ubuntu")
        self.history.remember_preset("host:22", "custom")
        self.assertFalse(self.history.preset("host:22"))
        self.history.remember_preset("host:22", "admin")
        self.history.forget("host:22")
        self.assertFalse(self.history.preset("host:22"))

    def test_start_and_deployment_choice(self):
        w = MainWindow(self.history)
        self.addCleanup(w.close)
        splash = Launch(_rounded_logo(68, 16), APP_VERSION)
        splash.present(w)
        self.assertTrue(splash.isVisible())
        splash.finish()
        self.assertTrue(w.isVisible())
        w.host_input.setText("example.org")
        w.username_input.setText("ubuntu")
        w.password_input.setText("test")
        w._worker = SimpleNamespace(config=SimpleNamespace(host_key=None))
        w._refreshing = False
        w._on_connect_finished(dict(existing=True, os="Ubuntu 24.04", egress="eth0",
            forwarding=False, blocked="", port=51820, server="10.8.0.1/24", peers=[]), "")
        w.client_name_input.setText("phone")
        QTest.qWait(15)
        with patch("gui.DeployWorker") as worker, patch.object(QMessageBox, "question", return_value=QMessageBox.No):
            w._on_deploy()
            worker.assert_not_called()
        with patch("gui.deploy_wireguard", side_effect=RuntimeError("offline")) as deploy, \
                patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            w._on_deploy()
            w._worker.wait(1000)
            QTest.qWait(50)
            self.assertTrue(deploy.call_args.args[0].persist)
            self.assertFalse(w.transfer_btn.isEnabled())
