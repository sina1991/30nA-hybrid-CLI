"""Manage loopback SSH relays dedicated to the local Telegram poller."""
import fcntl
import json
from pathlib import Path
import re
import socket
import tempfile
import time

from thirtyna.address import host_address

DIRECTORY = Path("/etc/30na/telegram-routes")
UNITS = Path("/etc/systemd/system")


def route_parameters(spec):
    if not isinstance(spec, dict) or set(spec) != {"host", "port", "priority"}:
        raise ValueError("Expected host, port and priority")
    host, port, priority = spec["host"], spec["port"], spec["priority"]
    if not isinstance(host, str):
        raise ValueError("Invalid SSH host")
    host = host_address(host)
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", host):
        raise ValueError("Use a hostname or IPv4 address")
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("Choose a local port from 1024 to 65535")
    if type(priority) is not int or not 1 <= priority <= 999:
        raise ValueError("Choose a priority from 1 to 999")
    return {"host": host, "port": port, "priority": priority}


def routes():
    records = []
    for path in DIRECTORY.glob("*.json"):
        try:
            row = route_parameters(json.loads(path.read_text(encoding="utf-8")))
            if path.stem == str(row["port"]):
                records.append(row)
        except (OSError, ValueError):
            continue
    return sorted(records, key=lambda row: (row["priority"], row["port"]))


def unit_path(port):
    return UNITS / f"30na-telegram-route-{port}.service"


def unit_definition(host, port):
    return (
        "[Unit]\nDescription=30na additional Telegram relay\nAfter=network-online.target\n"
        "Wants=network-online.target\n\n[Service]\nType=simple\n"
        "ExecStart=/usr/bin/ssh -NT -o BatchMode=yes -o StrictHostKeyChecking=yes "
        "-o ExitOnForwardFailure=yes -o ConnectTimeout=8 -o ServerAliveInterval=15 "
        "-o ServerAliveCountMax=3 -o ControlPath=none "
        f"-L 127.0.0.1:{port}:api.telegram.org:443 root@{host}\n"
        "Restart=on-failure\nRestartSec=5\n\n[Install]\nWantedBy=multi-user.target\n"
    )


def add(spec):
    from modules.ops_snapshot import hosts
    from thirtyna.agents.telegram import enable_unit, probe, remove_unit, TelegramError

    record = route_parameters(spec)
    host, port = record["host"], record["port"]
    if not any(row["kind"] == "REMOTE" and row["name"] == host for row in hosts()):
        raise ValueError("Register and verify the SSH host first")
    DIRECTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = DIRECTORY / f"{port}.json"
    unit = unit_path(port)
    with (DIRECTORY / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if target.exists() or unit.exists():
            return "conflict"
        try:
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", port))
        except OSError:
            return "conflict"
        enable_unit(unit, unit_definition(host, port))
        try:
            for attempt in range(3):
                try:
                    probe((port,))
                    break
                except TelegramError:
                    if attempt == 2:
                        raise
                    time.sleep(1)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=DIRECTORY,
                                             delete=False) as stream:
                temporary = Path(stream.name)
                try:
                    json.dump(record, stream)
                    stream.flush()
                    temporary.replace(target)
                finally:
                    temporary.unlink(missing_ok=True)
        except (OSError, RuntimeError, ValueError):
            remove_unit(unit)
            raise
    return "applied"


def remove(port):
    from thirtyna.agents.telegram import remove_unit

    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("Invalid relay port")
    if not DIRECTORY.is_dir():
        return "not_found"
    with (DIRECTORY / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        record = next((row for row in routes() if row["port"] == port), None)
        if record is None:
            return "not_found"
        unit = unit_path(port)
        if unit.is_symlink() or unit.read_text(encoding="utf-8") != unit_definition(record["host"], port):
            return "conflict"
        remove_unit(unit)
        (DIRECTORY / f"{port}.json").unlink()
    return "applied"
