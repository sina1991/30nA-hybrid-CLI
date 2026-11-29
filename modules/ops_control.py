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

SOCKET = "/run/30na-ops-control.sock"
ACTIONS = {"start": "resume", "stop": "stop", "restart": "restart", "delete": "delete"}
LAUNCHER = Path(__file__).resolve().parents[1] / "30na"
MAX_MESSAGE = 1024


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


def create_tunnel(spec):
    result = subprocess.run([str(LAUNCHER), *creation_arguments(spec)], stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=100)
    return "applied" if result.returncode == 0 else "unknown"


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


def send_request(body):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(110)

        connection.connect(SOCKET)
        send_message(connection, body)
        result = read_message(connection)
    if result not in ({"status": "applied"}, {"status": "not_found"}, {"status": "unknown"}):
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
        elif set(body) == {"action", "id"}:
            tunnel_id = body["id"]
            validate(action, tunnel_id)
        else:
            raise ValueError("Invalid request")
    except (OSError, ValueError):
        return
    try:
        if action == "create":
            status = create_tunnel(body["spec"])
        else:
            status = "applied" if tunnel_action(action, tunnel_id) else "not_found"
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        status = "unknown"
    logging.warning("tunnel action=%s id=%s status=%s", action, tunnel_id, status)
    send_message(connection, {"status": status})


if __name__ == "__main__":
    with socket.socket(fileno=os.dup(0)) as peer:
        serve(peer, pwd.getpwnam("30na").pw_uid)
