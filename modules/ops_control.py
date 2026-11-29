"""Limited local control channel for persistent tunnel lifecycle actions."""
import ipaddress
import json
import logging
import os
from pathlib import Path
import pwd
import re
import socket
import struct
import subprocess

from thirtyna import persistent_forward, two_vps
from thirtyna.address import host_address
from thirtyna.agents.systemctl import unit_name
from thirtyna.core import UsageError

SOCKET = "/run/30na-ops-control.sock"
ACTIONS = {"start": "resume", "stop": "stop", "restart": "restart", "delete": "delete"}
LAUNCHER = Path(__file__).resolve().parents[1] / "30na"
MAX_MESSAGE = 1024
SERVICE_POLICY = Path("/etc/30na/ops-managed-units")
TELEGRAM_UNITS = frozenset(("30na-telegram.service", "30na-telegram-tunnel.service"))
BLOCKED_SERVICES = frozenset((
    "ssh.service", "sshd.service", "nginx.service", "30na-dashboard.service",
    "30na-worker-manager.service", "30na-worker-runtime.service", "30na-code-manager.service",
))


def validate(action, tunnel_id):
    if not isinstance(action, str) or action not in ACTIONS:
        raise ValueError("Unsupported tunnel action")
    if not isinstance(tunnel_id, str) or not re.fullmatch(r"[0-9a-f]{24}", tunnel_id):
        raise ValueError("Invalid tunnel ID")


def tunnel_action(action, tunnel_id):
    validate(action, tunnel_id)
    operation = ACTIONS[action]
    return persistent_forward.operate(tunnel_id, operation) or two_vps.operate(tunnel_id, operation)


def creation_arguments(spec):
    required = {"mode", "remote_id", "local_port", "remote_port"}
    if not isinstance(spec, dict) or not required <= spec.keys() <= required | {"bind"}:
        raise ValueError("Invalid tunnel fields")
    mode = spec["mode"]
    if mode not in ("forward", "reverse"):
        raise ValueError("Invalid tunnel mode")
    identity, local, remote = (spec[key] for key in ("remote_id", "local_port", "remote_port"))
    if (any(type(value) is not int for value in (identity, local, remote))
            or not 2 <= identity <= 2**31 - 1 or not 1 <= local <= 65535 or not 1 <= remote <= 65535):
        raise ValueError("Invalid host ID or port")
    bind = spec.get("bind")
    if bind is not None and not isinstance(bind, str):
        raise ValueError("Invalid bind address")
    args = ["-tunnel", "-" + mode, "-remote-id", str(identity), "-local-port", str(local),
            "-remote-port", str(remote)]
    args.extend(("-ip", str(ipaddress.IPv4Address(bind))) if bind else ("-localhost",))
    if mode == "forward":
        args.append("-persistent")
    return args


def run_cli(args):
    result = subprocess.run([str(LAUNCHER), *args], stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=100)
    return "applied" if result.returncode == 0 else "unknown"


def create_tunnel(spec):
    return run_cli(creation_arguments(spec))


def management_arguments(action, spec):
    if action == "telegram-route-add":
        from modules.ops_telegram_routes import route_parameters
        return route_parameters(spec)
    if action == "telegram-route-remove":
        if (not isinstance(spec, dict) or set(spec) != {"port"} or type(spec["port"]) is not int
                or not 1024 <= spec["port"] <= 65535):
            raise ValueError("Invalid relay port")
        return spec
    if action == "profile-run" and spec == {}:
        return None
    if not isinstance(spec, dict):
        raise ValueError("Invalid operation fields")
    if action in ("host-add", "host-remove") and set(spec) == {"address"}:
        if not isinstance(spec["address"], str):
            raise ValueError("Invalid host address")
        return ["-host", "-" + action[5:], "-ip", host_address(spec["address"])]
    if action in ("service-start", "service-stop", "service-restart") and set(spec) == {"unit"}:
        if not isinstance(spec["unit"], str):
            raise ValueError("Invalid unit")
        return ["-service", "-" + action[8:], "-unit", unit_name(spec["unit"])]
    raise ValueError("Unsupported management operation")


def manageable_units():
    try:
        policy = set(SERVICE_POLICY.read_text(encoding="utf-8").split())
    except FileNotFoundError:
        policy = set()
    return {unit for unit in TELEGRAM_UNITS | policy if unit not in BLOCKED_SERVICES
            and not unit.startswith(("30na-ops-", "30na-tunnel-"))}


def manage(action, spec):
    args = management_arguments(action, spec)
    if action in ("telegram-route-add", "telegram-route-remove"):
        from modules import ops_telegram_routes
        if action == "telegram-route-add":
            return ops_telegram_routes.add(spec)
        return ops_telegram_routes.remove(spec["port"])
    if action == "profile-run":
        from modules.ops_profiles import profile_ids
        try:
            profile_ids()
        except (OSError, ValueError):
            return "unconfigured"
        result = subprocess.run(["systemctl", "start", "--no-block", "30na-profile-check.service"],
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=8)
        return "queued" if result.returncode == 0 else "unknown"
    if action == "host-remove":
        result = subprocess.run([str(LAUNCHER), "-tunnel", "-list", "-json"],
                                stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                timeout=12, check=True)
        from modules.ops_telegram_routes import routes
        if any(row.get("host") == args[-1] for row in [*json.loads(result.stdout), *routes()]):
            return "conflict"
    if action.startswith("service-") and args[-1] not in manageable_units():
        return "forbidden"
    return run_cli(args)


def read_message(connection):
    with connection.makefile("rb") as stream:
        line = stream.readline(MAX_MESSAGE + 1)
    if not line.endswith(b"\n") or len(line) > MAX_MESSAGE:
        raise ValueError("Invalid message")
    return json.loads(line)


def send_message(connection, payload):
    connection.sendall(json.dumps(payload, separators=(",", ":")).encode() + b"\n")


def request(action, tunnel_id):
    validate(action, tunnel_id)
    return send_request({"action": action, "id": tunnel_id})


def request_creation(spec):
    creation_arguments(spec)
    return send_request({"action": "create", "spec": spec})


def request_management(action, spec):
    management_arguments(action, spec)
    return send_request({"action": action, "spec": spec})


def send_request(body):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(110)
        connection.connect(SOCKET)
        send_message(connection, body)
        result = read_message(connection)
    if result not in ({"status": "applied"}, {"status": "not_found"}, {"status": "unknown"},
                      {"status": "conflict"}, {"status": "forbidden"},
                      {"status": "queued"}, {"status": "unconfigured"}):
        raise RuntimeError("Unexpected control response")
    return result


def serve(connection, dashboard_uid):
    credentials = connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    _, uid, _ = struct.unpack("3i", credentials)
    if uid != dashboard_uid:
        return
    connection.settimeout(5)
    try:
        body = read_message(connection)
        if not isinstance(body, dict):
            raise ValueError("Invalid request")
        action = body.get("action")
        if action == "create" and set(body) == {"action", "spec"}:
            creation_arguments(body["spec"])
            tunnel_id = None
        elif set(body) == {"action", "spec"}:
            management_arguments(action, body["spec"])
            tunnel_id = None
        elif set(body) == {"action", "id"}:
            tunnel_id = body["id"]
            validate(action, tunnel_id)
        else:
            raise ValueError("Invalid request")
    except (OSError, ValueError, UsageError):
        return
    try:
        if action == "create":
            status = create_tunnel(body["spec"])
        elif "spec" in body:
            status = manage(action, body["spec"])
        else:
            status = "applied" if tunnel_action(action, tunnel_id) else "not_found"
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        status = "unknown"
    logging.warning("operations action=%s id=%s status=%s", action, tunnel_id, status)
    send_message(connection, {"status": status})


if __name__ == "__main__":
    with socket.socket(fileno=os.dup(0)) as peer:
        serve(peer, pwd.getpwnam("30na").pw_uid)
