"""Publish a restricted view of root-owned infrastructure for the dashboard."""
import json
from pathlib import Path
import subprocess
import tempfile
import time

from modules.ops_control import manageable_units

PATH = Path("/run/30na-ops/inventory.json")
ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ("hosts", "tunnels", "services", "telegram", "profiles")


def command(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=8, check=True).stdout


def hosts():
    rows = []
    for line in command(str(ROOT / "30na"), "-host", "-list", "-ids").splitlines():
        identity, kind, name, *addresses = line.split()
        rows.append({"id": int(identity), "kind": kind, "name": name, "addresses": addresses})
    return rows


def tunnels():
    keys = ("id", "source", "destination", "mode", "state", "persistent")
    return [{key: row[key] for key in keys if key in row}
            for row in json.loads(command(str(ROOT / "30na"), "-tunnel", "-list", "-json"))]


def services():
    rows = []
    allowed = manageable_units()
    for line in command("systemctl", "list-units", "--all", "--type=service", "--plain",
                        "--no-legend", "--no-pager", "--full").splitlines():
        name, load, active, state, *_ = line.split()
        rows.append({"unit": name, "load": load, "active": active, "state": state,
                     "manageable": name in allowed})
    return rows


def telegram():
    rows = []
    allowed = manageable_units()
    for unit in ("30na-telegram.service", "30na-telegram-tunnel.service"):
        output = command("systemctl", "show", "--no-pager", "-p", "Id", "-p", "LoadState",
                         "-p", "ActiveState", "-p", "SubState", unit)
        item = dict(line.split("=", 1) for line in output.splitlines())
        rows.append(dict(item, unit=unit, manageable=unit in allowed and item.get("LoadState") == "loaded"))
    from modules.ops_telegram_routes import routes

    rows.extend(dict(row, kind="relay") for row in routes())
    return rows


def collect(path=PATH):
    from modules.ops_profiles import inventory

    sections = {}
    for name, producer in zip(SECTIONS, (hosts, tunnels, services, telegram, inventory)):
        try:
            sections[name] = {"status": "ok", "rows": producer()}
        except (OSError, ValueError, subprocess.SubprocessError):
            sections[name] = {"status": "unavailable", "rows": []}
    payload = {"collected_at": int(time.time()), "sections": sections}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(payload, stream)
            stream.flush()
            temporary.chmod(0o640)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def read_section(name, data, path=PATH):
    if data:
        raise ValueError("This inventory takes no input")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        section = payload["sections"][name]
        age = int(time.time()) - payload["collected_at"]
        if not 0 <= age <= 150:
            return {"status": "stale", "rows": []}
        return {"collected_at": payload["collected_at"], **section}
    except (OSError, ValueError, KeyError, TypeError):
        return {"status": "unavailable", "rows": []}


if __name__ == "__main__":
    collect()
