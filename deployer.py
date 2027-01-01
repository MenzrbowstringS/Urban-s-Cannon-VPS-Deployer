"""
deployer.py — Core WireGuard VPS deployment logic.

Handles SSH connection, system detection, WireGuard installation,
key generation, server configuration, and client config generation.
Only the optional speed test contacts a third-party download endpoint.
"""

import os
import base64
import ipaddress
import json
import shlex
import sys
from contextlib import closing
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
import server_agent
from history import default_output
from typing import Callable, Optional

import paramiko

# ---------------------------------------------------------------------------
# Supported platforms
# ---------------------------------------------------------------------------
SUPPORTED_OS = {"ubuntu", "debian"}


# ---------------------------------------------------------------------------
# Deployment configuration
# ---------------------------------------------------------------------------
class DeployConfig:
    """Holds all user-supplied deployment parameters."""

    def __init__(
        self,
        host: str,
        ssh_port: int = 22,
        ssh_username: str = "root",
        auth_method: str = "password",
        password: str = "",
        ssh_key_path: str = "",
        wg_listen_port: int = 51820,
        client_name: str = "macbook",
        vpn_subnet: str = "10.8.0.0/24",
        server_vpn_address: str = "10.8.0.1/24",
        client_vpn_address: str = "",
        dns: str = "1.1.1.1, 8.8.8.8",
        allowed_ips: str = "0.0.0.0/0",
        output_path: str = "",
        mtu: str = "",
        host_key=None,
        expected_existing=None,
    ):
        self.host = host.strip()
        self.ssh_port = ssh_port
        self.ssh_username = ssh_username.strip()
        self.auth_method = auth_method
        self.password = password
        self.ssh_key_path = ssh_key_path.strip()
        self.wg_listen_port = wg_listen_port
        self.client_name = client_name.strip()
        self.vpn_subnet = vpn_subnet.strip()
        self.server_vpn_address = server_vpn_address.strip()
        self.client_vpn_address = client_vpn_address.strip()
        self.dns = dns.strip()
        self.allowed_ips = allowed_ips.strip()
        self.output_path = output_path.strip()

        self.mtu = mtu
        self.host_key = host_key
        self.expected_existing = expected_existing
        self.persist = False
        self.report = None

    def validate(self, connection_only=False):
        try:
            if not self.host or any(c.isspace() for c in self.host) or not self.ssh_username:
                raise ValueError("Enter a host and username.")
            if not 1 <= self.ssh_port <= 65535:
                raise ValueError("Invalid SSH port.")
            if self.auth_method == "password" and not self.password:
                raise ValueError("Enter your SSH password.")
            if self.auth_method == "key" and not Path(self.ssh_key_path).expanduser().is_file():
                raise ValueError("SSH private key file not found.")
            if connection_only:
                return []
            server_agent.validate_name(self.client_name, [])
            if not 1 <= self.wg_listen_port <= 65535:
                raise ValueError("Invalid WireGuard port.")
            if ipaddress.IPv4Interface(self.server_vpn_address).network != ipaddress.IPv4Network(self.vpn_subnet):
                raise ValueError("VPN subnet must match the server address and prefix.")
            if self.mtu not in ("", "1280", "1380", "1420"):
                raise ValueError("Invalid MTU.")
            for value in (self.allowed_ips, self.dns):
                if any(ord(c) < 32 for c in value):
                    raise ValueError("Invalid control character.")
            for route in self.allowed_ips.split(","):
                ipaddress.ip_network(route.strip())
            for address in self.dns.split(","):
                ipaddress.ip_address(address.strip())
            if self.output_path and Path(self.output_path).suffix.lower() != ".conf":
                raise ValueError("Choose a .conf output file.")
        except ValueError as exc:
            return [str(exc)]
        return []


def _create_ssh_client(config):
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    if config.host_key is None:
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    else:
        name = config.host if config.ssh_port == 22 else f"[{config.host}]:{config.ssh_port}"
        client.get_host_keys().add(name, config.host_key.get_name(), config.host_key)
    credentials = ({"password": config.password} if config.auth_method == "password"
                   else {"key_filename": os.path.expanduser(config.ssh_key_path)})
    try:
        client.connect(config.host, port=config.ssh_port, username=config.ssh_username,
                       timeout=15, banner_timeout=15, auth_timeout=20,
                       look_for_keys=False, allow_agent=False, **credentials)
        config.host_key = client.get_transport().get_remote_server_key()
        return client
    except paramiko.AuthenticationException as exc:
        client.close()
        from i18n import tr
        raise RuntimeError(tr("auth_failed")) from exc
    except Exception:
        client.close()
        raise


def _source():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS, "helpers", "server_agent.py").read_text(encoding="utf-8")
    return Path(server_agent.__file__).read_text(encoding="utf-8")


def _request(client, request, log=None, prepare=None):
    # Fixed helper only on the command line. User fields travel as JSON over stdin.
    command = ('command -v python3 >/dev/null || { echo URBAN_PYTHON >&2; exit 1; }; '
               'if [ "$(id -u)" = 0 ]; then set -- python3; else set -- sudo -n python3; fi; '
               'exec "$@" -I -c ' + shlex.quote(_source()))
    stdin, stdout, stderr = client.exec_command(command, timeout=360)
    stdin.write(json.dumps(request) + "\n")
    stdin.flush()
    while True:
        line = stdout.readline()
        if not line:
            detail = stderr.read(512).decode(errors="replace").strip()
            from i18n import tr
            if "URBAN_PYTHON" in detail:
                raise RuntimeError(tr("python_missing"))
            if "sudo" in detail.lower():
                raise RuntimeError(tr("sudo_missing"))
            raise RuntimeError(detail or "SSH ended unexpectedly. Refresh the device list before retrying.")
        result = json.loads(line)
        if "error" in result:
            from i18n import tr
            detail = result["error"] or "Remote operation failed."
            if detail.startswith(("Unsupported OS", "Python 3.9", "systemd is required")):
                detail = tr("os_hint") + " " + detail
            raise RuntimeError(detail)
        if result.get("ready"):
            prepare(result)
            stdin.write("commit\n")
            stdin.flush()
        elif "progress" in result:
            if log:
                log(result["progress"])
        else:
            return result


def server_info(config):
    with closing(_create_ssh_client(config)) as client:
        return _request(client, {"action": "inspect"})["info"]


def repair_forwarding(config):
    with closing(_create_ssh_client(config)) as client:
        result = _request(client, dict(action="repair", server=config.server_vpn_address,
                                       port=config.wg_listen_port))
        info = result["info"]
        info["sysctl_backup"] = result.get("backup", "")
        return info


def measure(config, detailed=False):
    """Run independent samples. The computer may already be using a VPN."""
    def remote():
        with closing(_create_ssh_client(config)) as client:
            return _request(client, {"action": "speed", "detailed": detailed})["speed"]

    # Sequential samples avoid competing for the same VPS when the VPN is active.
    values = []
    local = lambda: server_agent.download_speed(detailed)
    for job in ([local, remote] if config else [local]):
        try:
            values.append((job(), ""))
        except Exception as exc:
            values.append((None, str(exc)))
    return values


def _reserve_output(config):
    default = default_output(config.host, config.ssh_port, config.client_name)
    path = Path(config.output_path).expanduser() if config.output_path else default
    if path == default:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    for index in range(10000):
        candidate = path if not index else path.with_name(f"{path.stem}-{index}{path.suffix}")
        try:
            return candidate, os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            continue
    raise FileExistsError("Choose another output file.")


def _client_config(config, ready, private):
    mtu = f"MTU = {config.mtu}\n" if config.mtu else ""
    host = f"[{config.host}]" if ":" in config.host else config.host
    return (f"[Interface]\nPrivateKey = {private}\nAddress = {ready['address']}\n"
            f"{mtu}DNS = {config.dns}\n\n[Peer]\nPublicKey = {ready['public']}\n"
            f"Endpoint = {host}:{config.wg_listen_port}\nAllowedIPs = {config.allowed_ips}\n"
            "PersistentKeepalive = 25\n")


def deploy_wireguard(config: DeployConfig, log_callback: Optional[Callable[[str], None]] = None):
    log = log_callback or (lambda _: None)
    errors = config.validate()
    if errors:
        raise ValueError(errors[0])
    # Only the public key goes to the server. Never ask for its private key.
    key = X25519PrivateKey.generate()
    private = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                serialization.NoEncryption())
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    request = dict(action="deploy", expected=config.expected_existing, preflight=True, persist=config.persist,
                   server=config.server_vpn_address, port=config.wg_listen_port,
                   address=config.client_vpn_address, name=config.client_name,
                   public=base64.b64encode(public).decode("ascii"))
    path, fd = _reserve_output(config)
    saved = False
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            def prepare(ready):
                nonlocal saved
                if len(base64.b64decode(ready["public"], validate=True)) != 32:
                    raise ValueError("Invalid server key.")
                addr = server_agent.next_address(config.server_vpn_address, [], ready["address"])
                if config.client_vpn_address and addr != config.client_vpn_address:
                    raise ValueError("Client address changed.")
                f.write(_client_config(config, ready, base64.b64encode(private).decode("ascii")))
                f.flush()
                os.fsync(f.fileno())
                saved = True
                config.client_vpn_address = addr
                log(f"{config.client_name} · {addr} · {path}")

            log("Checking device names and reserved routes under a server lock…")
            with closing(_create_ssh_client(config)) as client:
                result = _request(client, request, log, prepare)
                if not saved or not result.get("done"):
                    raise RuntimeError("Deployment not confirmed. Refresh devices.")
                config.report = result.get("report")
                if result.get("sysctl_backup"):
                    log("sysctl backup: " + result["sysctl_backup"])
                if result.get("backup"):
                    log(f"Backup: {result['backup']}")
                if result.get("forwarding_restored"):
                    log("Restored IPv4 forwarding. Check system settings if it changes again.")
    except Exception:
        if not saved:
            path.unlink(missing_ok=True)
        else:
            log(f"Deployment unconfirmed. Keep {path} and refresh devices before retrying.")
        raise
    log(f"Saved {path}. Allow UDP {config.wg_listen_port} in your cloud firewall.")
    return str(path)


def mtu_copy(source, mtu):
    """Create a separate local A/B profile for the same device. Never alter keys."""
    import re
    src = Path(source)
    if str(mtu) not in ("1280", "1380", "1420") or src.suffix.lower() != ".conf":
        raise ValueError("Choose a WireGuard .conf and a supported MTU.")
    if src.stat().st_size > 1_000_000:
        raise ValueError("Unexpected profile size.")
    text = src.read_text(encoding="utf-8-sig")
    parts = re.split(r"(?im)^\s*\[peer\]\s*$", text)
    if (len(parts) != 2 or not re.search(r"(?im)^\s*\[interface\]\s*$", parts[0])
            or not re.search(r"(?im)^\s*PrivateKey\s*=", parts[0])
            or not re.search(r"(?im)^\s*Endpoint\s*=", parts[1])
            or re.search(r"(?im)^\s*(PreUp|PostUp|PreDown|PostDown|SaveConfig)\s*=", text)):
        raise ValueError("Expected a single-peer client profile without scripts.")
    field = f"MTU = {mtu}"
    if re.search(r"(?im)^[ \t]*MTU[ \t]*=", parts[0]):
        text = re.sub(r"(?im)^[ \t]*MTU[ \t]*=.*$", field, text)
    else:
        text = re.sub(r"(?im)^(\s*\[interface\])", lambda m: m[1] + "\n" + field, text, count=1)
    config = DeployConfig("local", output_path=str(src.with_name(f"wg-mtu{mtu}.conf")))
    path, fd = _reserve_output(config)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return str(path)
