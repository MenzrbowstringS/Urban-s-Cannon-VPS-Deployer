"""Shared allocation rules and short-lived SSH helper. Standard library only."""
import base64
import ipaddress
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

CONF = Path("/etc/wireguard/wg0.conf")
FORWARD = Path("/proc/sys/net/ipv4/ip_forward")
UNIT = "wg-quick@wg0"
LOCK = "/run/urbans-cannon-wg0.lock"


def run(*args, data=None, timeout=20):
    # Never include command input, configuration text or private keys in errors.
    result = subprocess.run(args, input=data, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} {args[1]} failed (exit {result.returncode})")
    return result.stdout.strip()


def next_address(server, peers, requested=""):
    """Find a free host without enumerating even very large routed ranges."""
    iface = ipaddress.IPv4Interface(server)
    net = iface.network
    start, end = int(net.network_address) + 1, int(net.broadcast_address) - 1
    if not start <= int(iface.ip) <= end:
        raise ValueError("Invalid server address or subnet.")
    used = [(int(iface.ip), int(iface.ip))]
    for peer in peers:
        for cidr in peer["routes"]:
            route = ipaddress.ip_network(cidr, strict=False)
            if route.version == 4 and route.overlaps(net):
                used.append((int(route.network_address), int(route.broadcast_address)))
    if requested:
        addr = ipaddress.IPv4Interface(requested)
        if not requested.endswith("/32") or not start <= int(addr.ip) <= end:
            raise ValueError("Choose a host /32 inside the VPN subnet.")
        if any(lo <= int(addr.ip) <= hi for lo, hi in used):
            raise ValueError("This IP is already reserved. Refresh devices or select Auto.")
        return str(addr)
    for lo, hi in sorted(used):
        if lo > start:
            break
        start = max(start, hi + 1)
    return f"{ipaddress.IPv4Address(start)}/32" if start <= end else ""


def validate_name(name, peers):
    if not re.fullmatch(r"[\w-][\w. -]{0,62}", name) or name.endswith((".", " ")):
        raise ValueError("Use 1–63 letters, digits, spaces, dots, hyphens or underscores.")
    if any(p["name"].casefold() == name.casefold() for p in peers):
        raise ValueError("Device name already exists. Choose a unique name.")


def parse_config(text):
    interface = {}
    entries = []
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("#") and current is not None and current is not interface:
            if "publickey" not in current and line[1:].strip():
                current.setdefault("name", line[1:].strip())
            continue
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.lower() == "[interface]" and current is None:
            current = interface
        elif line.lower() == "[peer]" and current is not None:
            current = {}
            entries.append(current)
        elif "=" in line and current is not None:
            key, value = (s.strip() for s in line.split("=", 1))
            key = key.lower()
            if key in ("allowedips", "address"):
                current.setdefault(key, []).extend(x.strip() for x in value.split(",") if x.strip())
            elif key in ("listenport", "publickey", "privatekey", "saveconfig"):
                current[key] = value
        else:
            raise ValueError("Unexpected wg0.conf syntax. Review the file before deploying.")
    addresses = [s for s in interface.get("address", []) if ":" not in s]
    if len(addresses) != 1 or not interface.get("privatekey") or not interface.get("listenport"):
        raise ValueError("Expected one IPv4 Address, ListenPort and PrivateKey in wg0.conf.")
    peers = {}
    for item in entries:
        key = item.get("publickey")
        if not key or key in peers:
            raise ValueError("Missing or duplicate peer public key in wg0.conf.")
        peers[key] = dict(name=item.get("name", ""), routes=item.get("allowedips", []),
                          saved=True, live=False, handshake=0, rx=0, tx=0)
    return interface, addresses[0], peers


def merge_live(peers, allowed, handshakes, transfers):
    for line in allowed.splitlines():
        key, *routes = line.replace(",", " ").split()
        peer = peers.setdefault(key, dict(name="", routes=[], saved=False,
                                          handshake=0, rx=0, tx=0))
        peer["live"] = True
        peer["routes"] = sorted(set(peer["routes"]).union(routes) - {"(none)"})
    for line in handshakes.splitlines():
        key, stamp = line.split()
        if key in peers:
            peers[key]["handshake"] = int(stamp)
    for line in transfers.splitlines():
        key, rx, tx = line.split()
        if key in peers:
            peers[key].update(rx=int(rx), tx=int(tx))


def inspect():
    if CONF.is_symlink():
        raise ValueError("wg0.conf is a symlink. Verify the server configuration manually.")
    live = Path("/sys/class/net/wg0").exists()
    info = dict(existing=CONF.exists(), live=live, forwarding=FORWARD.read_text().strip() == "1",
                peers=[], mtu="", server="", port=0, blocked="")
    if not info["existing"]:
        if live:
            raise ValueError("Live wg0 without wg0.conf. Refusing to replace it.")
        return info
    interface, server, peers = parse_config(CONF.read_text())
    server = str(ipaddress.IPv4Interface(server))
    info.update(server=server, port=int(interface["listenport"]))
    if interface.get("saveconfig", "").lower() == "true":
        info["blocked"] = "SaveConfig=true can erase device names. Review wg0.conf first."
    if live:
        merge_live(peers, *(run("wg", "show", "wg0", field)
                            for field in ("allowed-ips", "latest-handshakes", "transfer")))
        info["mtu"] = Path("/sys/class/net/wg0/mtu").read_text().strip()
        actual = run("wg", "show", "wg0", "public-key")
        configured = run("wg", "pubkey", data=interface["privatekey"] + "\n")
        addresses = run("ip", "-o", "-4", "addr", "show", "dev", "wg0").split()
        if (actual != configured or int(run("wg", "show", "wg0", "listen-port")) != info["port"]
                or server not in addresses):
            info["blocked"] = "Live interface and wg0.conf disagree. Check port, address and keys."
    else:
        info["blocked"] = "wg0 is down. Start wg-quick@wg0 and refresh."
    info["peers"] = list(peers.values())
    next_address(server, info["peers"])  # Validate routes before exposing the inventory.
    return info


def plan(info, request):
    if request.get("expected") is not None and info["existing"] != request["expected"]:
        raise ValueError("Server configuration appeared or disappeared. Reconnect first.")
    if info["blocked"]:
        raise ValueError(info["blocked"])
    if info["existing"] and (info["server"], info["port"]) != (request["server"], request["port"]):
        raise ValueError("Server settings changed. Reconnect before deploying.")
    validate_name(request["name"], info["peers"])
    if not 1 <= int(request["port"]) <= 65535:
        raise ValueError("Invalid listen port.")
    addr = next_address(request["server"], info["peers"], request["address"])
    if not addr:
        raise ValueError("No free IPv4 addresses in this subnet.")
    return addr


def write_private(path, text, metadata=None):
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape") as f:
            if metadata:
                os.fchown(fd, metadata.st_uid, metadata.st_gid)
                os.fchmod(fd, metadata.st_mode & 0o777)
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


SYSCTL = Path("/etc/sysctl.conf")
DROPIN = Path("/etc/sysctl.d/99-zz-urbans-cannon.conf")
MANAGED = "# Urban's Cannon IPv4 forwarding\nnet.ipv4.ip_forward = 1\n"
SETTING = re.compile(r"^([ \t]*-?net[./]ipv4[./](?:ip_forward|conf[./]all[./]forwarding)[ \t]*=[ \t]*)([01])([ \t]*(?:[#;].*)?)$", re.M)


def system_info():
    release = Path("/etc/os-release").read_text()
    fields = dict(re.findall(r'^([A-Z_]+)=(.*)$', release, re.M))
    distro = fields.get("ID", "").strip("\"'")
    version = fields.get("VERSION_ID", "").strip("\"'")
    if distro not in ("ubuntu", "debian"):
        raise ValueError(f"Unsupported OS ({distro[:32]}). Use Ubuntu or Debian. Changing SSH users will not change the OS.")
    if sys.version_info < (3, 9):
        raise ValueError("Python 3.9+ required on the server.")
    if not Path("/run/systemd/system").is_dir():
        raise ValueError("systemd is required. Check the VM image or container privileges.")
    return distro.capitalize() + " " + version[:16]


def conflicts():
    paths = {}
    for folder in ("/usr/lib/sysctl.d", "/lib/sysctl.d", "/usr/local/lib/sysctl.d",
                   "/run/sysctl.d", str(DROPIN.parent)):
        for path in Path(folder).glob("*.conf"):
            paths[path.name] = path
    sources = []
    for path in [paths[k] for k in sorted(paths)] + [SYSCTL]:
        if not path.is_file():
            continue
        text = path.read_text(errors="replace")
        if any(m[2] == "0" for m in SETTING.finditer(text)):
            sources.append(str(path))
    return sources


def persist_forwarding():
    """Only own our drop-in. Back up the legacy file before fixing explicit zeros."""
    if DROPIN.is_symlink() or (DROPIN.exists() and DROPIN.read_text() != MANAGED):
        raise ValueError("Conflicting sysctl drop-in. Review " + str(DROPIN))
    before = SYSCTL.read_bytes() if SYSCTL.is_file() else b""
    old = before.decode("utf-8", "surrogateescape")
    new = SETTING.sub(lambda m: m[1] + "1" + m[3], old)
    backup = ""
    if new != old:
        if SYSCTL.is_symlink() or SYSCTL.stat().st_nlink != 1 or SYSCTL.stat().st_uid != os.geteuid():
            raise ValueError("Review linked or externally managed /etc/sysctl.conf first.")
        backup = str(SYSCTL) + ".urban-backup-" + str(time.time_ns())
        write_private(Path(backup), old)
    created = not DROPIN.exists()
    if created:
        write_private(DROPIN, MANAGED)
    try:
        if backup:
            if SYSCTL.read_bytes() != before:
                raise RuntimeError("sysctl.conf changed during repair.")
            write_private(SYSCTL, new, metadata=SYSCTL.stat())
        if FORWARD.read_text().strip() != "1":
            run("sysctl", "-q", "-w", "net.ipv4.ip_forward=1")
        if FORWARD.read_text().strip() != "1":
            raise RuntimeError("IPv4 forwarding is still disabled. Check VM permissions.")
    except Exception:
        if backup and SYSCTL.read_text(errors="surrogateescape") == new:
            write_private(SYSCTL, old, metadata=SYSCTL.stat())
        if created and DROPIN.is_file() and DROPIN.read_text() == MANAGED:
            DROPIN.unlink()
        raise
    return backup


def network_report(info):
    info["os"] = system_info()
    info["conflicts"] = conflicts()
    info["managed"] = DROPIN.is_file() and not DROPIN.is_symlink() and DROPIN.read_text() == MANAGED
    info["egress"] = ""
    try:
        route = run("ip", "-4", "route", "get", "1.1.1.1").split()
        iface = route[route.index("dev") + 1]
        if re.fullmatch(r"[\w.:-]+", iface) and iface not in ("lo", "wg0"):
            info["egress"] = iface
    except (ValueError, IndexError, OSError, RuntimeError, subprocess.TimeoutExpired):
        pass
    if not info["egress"]:
        info["blocked"] = info["blocked"] or "No usable IPv4 egress. Check iproute2 and the default route."
    if info["live"]:
        # Only report exact matches. Other policies or nftables may be equally valid.
        def matches(*args):
            try:
                run(*args, timeout=5)
                return True
            except (OSError, RuntimeError, subprocess.TimeoutExpired):
                return False
        info["autostart"] = matches("systemctl", "is-enabled", "--quiet", UNIT)
        info["nat"] = matches("iptables", "-t", "nat", "-C", "POSTROUTING", "-s",
                              str(ipaddress.ip_interface(info["server"]).network),
                              "-o", info["egress"], "-j", "MASQUERADE")
        info["forward_rules"] = all(matches("iptables", "-C", "FORWARD", flag, "wg0",
                                             "-j", "ACCEPT") for flag in ("-i", "-o"))
    return info


def repair(req):
    import fcntl
    with open(LOCK, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = network_report(inspect())
        if (not info["existing"] or info["blocked"] or info["server"] != req["server"]
                or info["port"] != req["port"]):
            raise ValueError("Server changed or unavailable. Refresh first.")
        backup = persist_forwarding()
        emit(info=network_report(inspect()), backup=backup)


def first_config(request):
    route = run("ip", "-4", "route", "get", "1.1.1.1").split()
    iface = route[route.index("dev") + 1]
    if not re.fullmatch(r"[\w.:-]+", iface):
        raise ValueError("Unexpected network interface.")
    private = run("wg", "genkey")
    server = str(ipaddress.IPv4Interface(request["server"]))
    config = (f"[Interface]\nAddress = {server}\nListenPort = {int(request['port'])}\n"
              f"PrivateKey = {private}\nPostUp = sysctl -q -w net.ipv4.ip_forward=1\n")
    for hook, op in (("PostUp", "-A"), ("PostDown", "-D")):
        config += (f"{hook} = iptables {op} FORWARD -i wg0 -j ACCEPT; "
                   f"iptables {op} FORWARD -o wg0 -j ACCEPT; "
                   f"iptables -t nat {op} POSTROUTING -s {ipaddress.ip_interface(server).network} "
                   f"-o {iface} -j MASQUERADE\n")
    return config, run("wg", "pubkey", data=private + "\n")


def emit(**fields):
    print(json.dumps(fields), flush=True)


def deploy(req):
    import fcntl
    import select
    with open(LOCK, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = inspect()
        if req.get("preflight"):
            network_report(info)
        addr = plan(info, req)
        pub = req["public"]
        if len(base64.b64decode(pub, validate=True)) != 32:
            raise ValueError("Invalid client public key.")
        existing = info["existing"]
        if existing:
            old = CONF.read_text()
            server_pub = run("wg", "show", "wg0", "public-key")
            base = old
        else:
            emit(progress="Installing WireGuard on new server…")
            run("apt-get", "update", "-qq", timeout=240)
            run("env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y", "-qq",
                "wireguard", "iptables", timeout=300)
            CONF.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            base, server_pub = first_config(req)
        peer = f"\n[Peer]\n# {req['name']}\nPublicKey = {pub}\nAllowedIPs = {addr}\n"
        # Reserve and durably write the client file before changing the server.
        emit(ready=True, public=server_pub, address=addr)
        if not select.select([sys.stdin], [], [], 30)[0] or sys.stdin.readline().strip() != "commit":
            return
        latest = inspect()
        if req.get("preflight"):
            network_report(latest)
            if latest["egress"] != info["egress"]:
                raise RuntimeError("Egress changed. Refresh before deploying.")
        if (latest["existing"] != existing or plan(latest, req) != addr
                or (existing and CONF.read_text() != old)):
            raise ValueError("Configuration changed during deployment. Refresh and retry.")
        backup = ""
        if existing:
            backup = str(CONF) + ".backup-" + str(time.time_ns())
            write_private(Path(backup), old)
        sysctl_backup = ""
        if req.get("persist"):
            sysctl_backup = persist_forwarding()
        elif not latest["forwarding"]:
            run("sysctl", "-q", "-w", "net.ipv4.ip_forward=1")
        if FORWARD.read_text().strip() != "1":
            raise RuntimeError("IPv4 forwarding is disabled.")
        write_private(CONF, base.rstrip() + "\n" + peer)
        try:
            if existing:
                run("wg", "set", "wg0", "peer", pub, "allowed-ips", addr)
            else:
                run("systemctl", "enable", "--now", UNIT, timeout=90)
        except Exception:
            if existing:
                write_private(CONF, old)
            else:
                # Keep failed startup material for diagnosis outside wg0.conf.
                CONF.rename(str(CONF) + ".failed-" + str(time.time_ns()))
            raise
        report = None
        if req.get("preflight"):
            report = network_report(inspect())
            active = run("wg", "show", "wg0", "allowed-ips").splitlines()
            if (report["blocked"] or not report["forwarding"] or not any(
                    row.split() == [pub, addr] for row in active)):
                raise RuntimeError("Post-check failed. Keep the profile and refresh the device list before retrying.")
        emit(done=True, backup=backup, forwarding_restored=not latest["forwarding"],
             sysctl_backup=sysctl_backup, report=report)


def main():
    os.umask(0o077)
    os.environ["PATH"] = "/usr/sbin:/usr/bin:/sbin:/bin"
    if os.geteuid() != 0:
        raise PermissionError("Root or passwordless sudo required.")
    system_info()
    request = json.loads(sys.stdin.readline())
    if request["action"] == "inspect":
        emit(info=network_report(inspect()))
    elif request["action"] == "repair":
        repair(request)
    elif request["action"] == "deploy":
        deploy(request)
    elif request["action"] == "speed":
        emit(speed=download_speed(bool(request.get("detailed"))))
    else:
        raise ValueError("Unknown operation.")


def download_speed(detailed=False):
    """Opt-in, fixed-size HTTPS sample. Never send SSH data or server config."""
    import urllib.request
    headers = {"User-Agent": "UrbanCannon/1.7", "Cache-Control": "no-cache"}
    base = "https://speed.cloudflare.com/"
    ip = colo = ""
    try:
        trace = urllib.request.Request(base + "cdn-cgi/trace", headers=headers)
        with urllib.request.urlopen(trace, timeout=6) as response:
            fields = dict(line.split("=", 1) for line in response.read(4096).decode().splitlines()
                          if "=" in line)
            ip = str(ipaddress.ip_address(fields.get("ip", "")))
            if re.fullmatch("[A-Z]{3}", fields.get("colo", "")):
                colo = fields["colo"]
    except (ValueError, OSError):
        pass  # A missing trace must not invalidate a complete speed sample.
    size = 5_000_000

    def receive(amount):
        request = urllib.request.Request(base + f"__down?bytes={amount}", headers=headers)
        start = time.monotonic()
        with urllib.request.urlopen(request, timeout=15) as response:
            chunk = response.read(1)
            first = time.monotonic()
            if response.status != 200 or not chunk or len(response.read(amount)) != amount - 1:
                raise ValueError("Incomplete speed sample.")
            end = time.monotonic()
        return first - start, end - start

    wait, elapsed = receive(size)
    result = dict(ip=ip, colo=colo, first_ms=round(wait * 1000),
                  mbps=round(8 * size / max(elapsed, 1e-6) / 1e6, 1))
    if detailed:
        # Same byte budget for both modes. Count wall time, never add per-flow rates.
        from concurrent.futures import ThreadPoolExecutor
        result["transfer"] = round(8 * (size - 1) / max(elapsed - wait, 1e-6) / 1e6, 1)
        result["parallel"] = None
        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                start = time.monotonic()
                list(pool.map(receive, [size // 4] * 4))
                took = time.monotonic() - start
            result["parallel"] = round(8 * size / max(took, 1e-6) / 1e6, 1)
        except (OSError, ValueError):
            pass  # Preserve the single-connection result when a parallel transfer fails.
    return result


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        emit(error=str(exc))
        sys.exit(1)
