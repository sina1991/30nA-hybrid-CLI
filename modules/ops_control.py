"""Limited local control channel for persistent tunnel lifecycle actions."""
import json
import logging
import os
import pwd
import re
import socket
import struct

from thirtyna import persistent_forward, two_vps

SOCKET = "/run/30na-ops-control.sock"
ACTIONS = {"start": "resume", "stop": "stop", "restart": "restart"}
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
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(25)
        connection.connect(SOCKET)
        send_message(connection, {"action": action, "id": tunnel_id})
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
        if not isinstance(body, dict) or set(body) != {"action", "id"}:
            raise ValueError("Invalid request")
        action, tunnel_id = body["action"], body["id"]
        validate(action, tunnel_id)
    except (OSError, ValueError):
        return
    try:
        status = "applied" if tunnel_action(action, tunnel_id) else "not_found"
    except (OSError, RuntimeError, ValueError):
        status = "unknown"
    logging.warning("tunnel action=%s id=%s status=%s", action, tunnel_id, status)
    send_message(connection, {"status": status})


if __name__ == "__main__":
    with socket.socket(fileno=os.dup(0)) as peer:
        serve(peer, pwd.getpwnam("30na").pw_uid)
