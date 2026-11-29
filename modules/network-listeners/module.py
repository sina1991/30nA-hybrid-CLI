"""Expose the CLI network inventory through the Hybrid module contract."""
from thirtyna.agents.port import listener_records, sockets


def run(data):
    if set(data) - {"protocol"}:
        raise ValueError("Unknown listener filter")
    protocol = data.get("protocol")
    if protocol not in (None, "tcp", "udp"):
        raise ValueError("Select tcp or udp")
    try:
        rows = [row for row in sockets() if protocol is None or row.protocol == protocol]
    except RuntimeError as error:
        raise ValueError("Listener inventory unavailable") from error
    return {"listeners": listener_records(rows, correlate=False)}
