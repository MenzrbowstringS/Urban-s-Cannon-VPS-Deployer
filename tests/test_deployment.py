import base64
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import deployer as app
import server_agent as agent

SAMPLE = """[Interface]
Address = 10.8.0.1/24
ListenPort = 51999
PrivateKey = placeholder
PostUp = echo ok

[Peer]
# Phone
PublicKey = key1
AllowedIPs = 10.8.0.2/32, fd00::2/128
[Peer]
# Offline
PublicKey = key2
AllowedIPs = 10.8.0.4/32
"""
SERVER = "10.8.0.1/24"
PUBLIC = base64.b64encode(bytes(range(32))).decode()


def snapshot():
    return dict(server=SERVER, existing=True, live=True, forwarding=True,
                blocked="", port=51999, peers=list(agent.parse_config(SAMPLE)[2].values()))


class Allocation(unittest.TestCase):
    def test_gap_and_offline(self):
        info = snapshot()
        self.assertEqual(agent.next_address(SERVER, info["peers"]), "10.8.0.3/32")
        for addr in ("0", "1", "2", "4", "255"):
            with self.assertRaises(ValueError):
                agent.next_address(SERVER, info["peers"], "10.8.0." + addr + "/32")

    def test_live_and_saved(self):
        _, _, peers = agent.parse_config(SAMPLE)
        agent.merge_live(peers, "key1\t10.8.0.2/32 10.8.0.3/32\nkey3\t10.8.0.5/32",
                         "key1\t123", "key1\t12\t34")
        self.assertEqual(agent.next_address(SERVER, peers.values()), "10.8.0.6/32")
        self.assertEqual(peers["key1"]["handshake"], 123)
        self.assertEqual(peers["key1"]["tx"], 34)
        self.assertFalse(peers["key2"]["live"])
        self.assertFalse(peers["key3"]["saved"])

    def test_subnet_routes_and_exhaustion(self):
        peers = [{"routes": ["192.168.4.0/25", "192.168.4.128/32"]}]
        self.assertEqual(agent.next_address("192.168.4.129/23", peers), "192.168.4.130/32")
        self.assertEqual(agent.next_address(SERVER, [{"routes": ["0.0.0.0/0"]}]), "")
        self.assertEqual(agent.next_address("10.8.0.1/30", snapshot()["peers"]), "")
        for addr in ("10.8.0.6/24", "10.8.1.8/32", "10.8.0.3"):
            with self.assertRaises(ValueError):
                agent.next_address(SERVER, [], addr)
        self.assertEqual(agent.next_address(SERVER, [], "10.8.0.80/32"), "10.8.0.80/32")

    def test_invalid_names_and_bad_file(self):
        for name in ("phone", "../x", "line\n[Peer]", "abc/"):
            with self.assertRaises(ValueError):
                agent.validate_name(name, snapshot()["peers"])
        agent.validate_name("我的手机", [])
        for text in ("", "[Interface]", SAMPLE.replace("key2", "key1")):
            with self.assertRaises(ValueError):
                agent.parse_config(text)

    def test_changed_server(self):
        for changes in (dict(port=51820), dict(expected=False), dict(name="phone")):
            req = dict(name="New", address="", port=51999, server=SERVER)
            with self.assertRaises(ValueError):
                agent.plan(snapshot(), dict(req, **changes))

    def test_no_private_key_in_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            conf = Path(tmp, "wg0.conf")
            conf.write_text(SAMPLE)
            with patch.object(agent, "CONF", conf), patch.object(agent, "FORWARD", conf), \
                    patch.object(Path, "exists", lambda p: p == conf):
                info = agent.inspect()
            self.assertNotIn("placeholder", json.dumps(info))
            self.assertNotIn("key1", json.dumps(info))
            self.assertTrue(info["blocked"])


class Output(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name, "phone.conf")
        self.cfg = app.DeployConfig("example.org", password="fixture", client_name="Phone2",
                                    output_path=str(self.file), mtu="1380")

    def test_output_is_exclusive(self):
        self.file.write_text("keep")
        log = []
        def remote(client, req, callback, prepare):
            self.assertNotIn("private", req)
            prepare({"address": "10.8.0.8/32", "public": PUBLIC})
            return dict(done=True)
        with patch.object(app, "_create_ssh_client"), patch.object(app, "_request", remote):
            path = Path(app.deploy_wireguard(self.cfg, log.append))
        self.assertEqual(self.file.read_text(), "keep")
        self.assertEqual(path.name, "phone-1.conf")
        if os.name == "posix":
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertIn("Address = 10.8.0.8/32", path.read_text())
        self.assertIn("MTU = 1380", path.read_text())
        self.assertNotIn("PrivateKey", str(log))

    def test_preflight_failure(self):
        with patch.object(app, "_create_ssh_client", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                app.deploy_wireguard(self.cfg)
        self.assertFalse(self.file.exists())

    def test_protocol(self):
        client = Mock()
        response = io.BytesIO(b'{"ready":true}\n{"done":true}\n')
        dest = io.StringIO()
        client.exec_command.return_value = dest, response, None
        app._request(client, {"name": "abc"}, prepare=lambda data: self.assertTrue(data["ready"]))
        self.assertEqual(dest.getvalue(), '{"name": "abc"}\ncommit\n')

    def test_default_mtu_and_validation(self):
        self.cfg.mtu = ""
        self.assertNotIn("MTU", app._client_config(self.cfg, dict(address="10.8.0.2/32",
                                                                   public=PUBLIC), "private"))
        self.cfg.dns = "1.1.1.1\nPostUp = bad"
        self.assertTrue(self.cfg.validate())


@unittest.skipUnless(os.name == "posix", "server-side flock")
class Transaction(unittest.TestCase):
    def setUp(self):
        from contextlib import ExitStack
        ctx = ExitStack()
        self.addCleanup(ctx.close)
        tmp = Path(ctx.enter_context(tempfile.TemporaryDirectory()))
        self.conf = tmp / "wg0.conf"
        self.conf.write_text(SAMPLE)
        forward = tmp / "forward"
        forward.write_text("1")
        self.req = dict(address="", server=SERVER, name="tablet", port=51999, public=PUBLIC)
        self.inspect = Mock(return_value=snapshot())
        self.emit = Mock()
        self.run = Mock(return_value=PUBLIC)
        ctx.enter_context(patch.multiple(agent, CONF=self.conf, FORWARD=forward, LOCK=tmp / "lock",
                                         inspect=self.inspect, emit=self.emit, run=self.run))
        ctx.enter_context(patch("select.select", return_value=([True], [], [])))
        self.input = ctx.enter_context(patch("sys.stdin", io.StringIO("commit\n")))

    def test_append_and_backup(self):
        agent.deploy(self.req)
        self.assertTrue(self.conf.read_text().startswith(SAMPLE))
        self.assertIn("10.8.0.3/32", self.conf.read_text())
        self.assertEqual(next(self.conf.parent.glob("*.backup-*")).read_text(), SAMPLE)
        self.run.assert_called_with("wg", "set", "wg0", "peer", PUBLIC, "allowed-ips", "10.8.0.3/32")
        self.assertNotIn("--system", str(self.run.mock_calls))
        self.assertNotIn("restart", str(self.run.mock_calls))

    def test_failed_live_add_rolls_back(self):
        self.run.side_effect = [PUBLIC, RuntimeError("simulated failure")]
        with self.assertRaises(RuntimeError):
            agent.deploy(self.req)
        self.assertEqual(self.conf.read_text(), SAMPLE)

    def test_missing_commit(self):
        self.input.read()
        agent.deploy(self.req)
        self.assertEqual(self.conf.read_text(), SAMPLE)

    def test_concurrent_change(self):
        other = snapshot()
        other["peers"].append(dict(name="other", routes=["10.8.0.3/32"]))
        self.inspect.side_effect = [snapshot(), other]
        with self.assertRaises(ValueError):
            agent.deploy(self.req)
        self.assertEqual(self.conf.read_text(), SAMPLE)

    def test_first_deploy(self):
        self.conf.unlink()
        self.inspect.return_value = dict(existing=False, blocked="", peers=[], forwarding=True)
        self.run.side_effect = ["", "", "1.1.1.1 dev eth0", "private", PUBLIC, ""]
        agent.deploy(self.req)
        self.assertIn("-s 10.8.0.0/24 -o eth0", self.conf.read_text())
        self.assertIn("net.ipv4.ip_forward=1", self.conf.read_text())
        self.run.assert_called_with("systemctl", "enable", "--now", agent.UNIT, timeout=90)


if __name__ == "__main__":
    unittest.main()
