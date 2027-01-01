import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from history import History, default_output, endpoint
from server_agent import download_speed
from deployer import measure


class SiteHistory(unittest.TestCase):
    def setUp(self):
        self.h = History(":memory:")
        self.addCleanup(self.h.db.close)
        self.a = endpoint("203.0.113.1", 22)
        self.b = endpoint("203.0.113.2", 22)
        self.info = dict(server="10.8.0.1/24", port=51820,
                         peers=[dict(name="phone", routes=["10.8.0.2/32"], private="test-secret")])
        self.sample = dict(mbps=42, first_ms=88, ip="203.0.113.1", colo="SJC")

    def test_separate_servers_and_ports(self):
        for site in (self.a, self.b, endpoint("203.0.113.1", 2222)):
            self.h.save(site, self.info)
        self.info["peers"][0]["name"] = "tablet"
        self.h.save(self.a, self.info)
        sites = {s["site"]: s["peers"][0]["name"] for s in self.h.servers()}
        self.assertEqual(len(sites), 3)
        self.assertEqual(sites[self.a], "tablet")
        self.assertEqual(sites[self.b], "phone")
        self.assertNotIn("test-secret", repr(self.h.servers()))

    def test_history_limit_and_local_only_deletion(self):
        for site in (self.a, self.b):
            self.h.save(site, self.info)
            for i in range(33):
                self.h.add_sample(site, [(self.sample, ""), (None, "secret-error")])
            self.assertEqual(len(self.h.samples(site)), 30)
        self.h.add_sample("", [(self.sample, "")])
        self.h.forget(self.a)
        self.assertFalse(self.h.samples(self.a))
        self.assertEqual(len(self.h.servers()), 1)
        self.assertEqual(len(self.h.samples("")), 1)
        self.assertNotIn("secret-error", repr(self.h.samples(self.b)))

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "test.sqlite"
            h = History(db)
            h.save(self.a, self.info)
            h.db.close()
            h = History(db)
            self.assertEqual(h.servers()[0]["site"], self.a)
            h.db.close()

    def test_output_is_scoped(self):
        self.assertNotEqual(default_output("203.0.113.1", 22, "phone"),
                            default_output("203.0.113.2", 22, "phone"))
        self.assertNotEqual(default_output("203.0.113.1", 22, "phone"),
                            default_output("203.0.113.1", 2222, "phone"))
        self.assertEqual(endpoint("EXAMPLE.com.", 22), endpoint("example.com", 22))
        self.assertEqual(endpoint("2001:db8::1", 22), "[2001:db8::1]:22")

    def test_local_sample_does_not_open_ssh(self):
        with patch("deployer._create_ssh_client") as ssh, \
                patch("server_agent.download_speed", return_value=self.sample):
            self.assertEqual(measure(None)[0][0], self.sample)
            ssh.assert_not_called()

    def test_speed_and_missing_trace(self):
        body = io.BytesIO(bytes(5000000))
        body.status = 200
        with patch("urllib.request.urlopen", side_effect=[OSError(), body]):
            sample = download_speed()
        self.assertEqual(sample["ip"], "")
        self.assertGreater(sample["mbps"], 0)

    def test_reject_truncated_speed_sample(self):
        body = io.BytesIO(b"truncated")
        body.status = 200
        with patch("urllib.request.urlopen", side_effect=[io.BytesIO(b"ip=203.0.113.1"), body]):
            with self.assertRaises(ValueError):
                download_speed()
