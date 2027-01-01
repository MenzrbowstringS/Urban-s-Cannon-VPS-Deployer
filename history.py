"""Local inventory snapshots. Only allowlisted device metadata is stored."""
from datetime import datetime
from ipaddress import ip_address
import json
from pathlib import Path
import re
import sqlite3


def endpoint(host, port):
    host = host.strip().rstrip(".").lower()
    try:
        ip = ip_address(host)
        host = f"[{ip}]" if ip.version == 6 else str(ip)
    except ValueError:
        host = host.encode("idna").decode()
    return f"{host}:{int(port)}"


def default_output(host, port, name):
    site = endpoint(host, port)
    # Escape address punctuation, especially IPv6 colons, for Windows paths.
    folder = re.sub(r"[^a-z0-9.\-]", lambda m: "_%02x" % ord(m[0]), site.rsplit(":", 1)[0])
    root = Path.home() / "Desktop" / "Urban-Cannon" / f"{folder}_{port}"
    return root / f"{name or 'client'}-wireguard.conf"


def _now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


class History:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=2)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS servers (
                site TEXT PRIMARY KEY, updated TEXT, address TEXT, port INTEGER, peers TEXT
            );
            CREATE TABLE IF NOT EXISTS logins (site TEXT PRIMARY KEY, preset TEXT);
            CREATE TABLE IF NOT EXISTS samples (
                id INTEGER PRIMARY KEY, site TEXT, recorded TEXT, data TEXT
            );
            CREATE INDEX IF NOT EXISTS by_server ON samples(site, id);
        """)

    def save(self, site, info):
        fields = ("name", "routes", "saved", "live", "handshake", "rx", "tx")
        peers = [{k: peer[k] for k in fields if k in peer} for peer in info["peers"]]
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO servers VALUES (?, ?, ?, ?, ?)",
                            (site, _now(), info["server"], info["port"], json.dumps(peers)))

    def servers(self):
        rows = self.db.execute("SELECT * FROM servers ORDER BY updated DESC, rowid DESC")
        return [dict(site=site, updated=stamp, server=addr, port=port, peers=json.loads(data))
                for site, stamp, addr, port, data in rows]

    def remember_preset(self, site, username):
        # Store only well-known image defaults, never custom user names.
        with self.db:
            self.db.execute("DELETE FROM logins WHERE site=?", (site,))
            if username in ("root", "ubuntu", "debian", "admin"):
                self.db.execute("INSERT INTO logins VALUES (?, ?)", (site, username))

    def preset(self, site):
        row = self.db.execute("SELECT preset FROM logins WHERE site=?", (site,)).fetchone()
        return row[0] if row else ""

    def add_sample(self, site, results):
        # Never persist raw exceptions, credentials or HTTP bodies.
        data = [{k: value[k] for k in ("ip", "colo", "mbps", "first_ms", "parallel", "transfer") if k in value} if value else None
                for value, error in results]
        with self.db:
            self.db.execute("INSERT INTO samples(site,recorded,data) VALUES (?,?,?)",
                            (site, _now(), json.dumps(data)))
            self.db.execute("""DELETE FROM samples WHERE site=? AND id NOT IN
                (SELECT id FROM samples WHERE site=? ORDER BY id DESC LIMIT 30)""", (site, site))

    def samples(self, site):
        rows = self.db.execute("SELECT recorded,data FROM samples WHERE site=? ORDER BY id DESC", (site,))
        return [(stamp, json.loads(data)) for stamp, data in rows]

    def forget(self, site):
        with self.db:
            self.db.execute("DELETE FROM samples WHERE site=?", (site,))
            self.db.execute("DELETE FROM servers WHERE site=?", (site,))
            self.db.execute("DELETE FROM logins WHERE site=?", (site,))
