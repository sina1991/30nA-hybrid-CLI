"""Compatibility and native Registry coverage for integrated operations."""
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest

from modules.execution import HOST_MONITORS, run_module
from modules.registry import get_module
from modules.slots import _authorize_host_monitor
from thirtyna.agents.port import Endpoint

ROOT = Path(__file__).resolve().parents[1]


def test_cli_dispatch_in_same_executable():
    result = subprocess.run([sys.executable, ROOT / "30na", "-calc", "-add", "10", "20"],
                            capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "30"


def test_native_listeners_registered_and_protected():
    assert get_module("network-listeners")["type"] == "host-monitor"
    assert "network-listeners" in HOST_MONITORS
    with patch.dict("os.environ", {"THIRTYNA_MONITOR_OWNERS": "owner"}):
        _authorize_host_monitor("owner", "network-listeners")
        with pytest.raises(ValueError):
            _authorize_host_monitor("other", "network-listeners")
    with patch("thirtyna.agents.port.sockets", return_value=[
        Endpoint("tcp", "LISTEN", "127.0.0.1", 9443, "?", "?"),
        Endpoint("udp", "UNCONN", "127.0.0.1", 53, "?", "?"),
    ]):
        assert [row["port"] for row in run_module("network-listeners", {"protocol": "tcp"})["listeners"]] == [9443]


def test_snapshot_sections_are_independent_and_stale_data_is_hidden(tmp_path):
    from modules import ops_snapshot

    path = tmp_path / "inventory.json"
    with patch.object(ops_snapshot, "hosts", return_value=[{"id": 1}]), \
            patch.object(ops_snapshot, "tunnels", side_effect=TimeoutError), \
            patch.object(ops_snapshot, "services", return_value=[]), \
            patch.object(ops_snapshot, "telegram", return_value=[]):
        ops_snapshot.collect(path)
    assert ops_snapshot.read_section("hosts", {}, path)["rows"] == [{"id": 1}]
    assert ops_snapshot.read_section("tunnels", {}, path)["status"] == "unavailable"
    with patch.object(ops_snapshot.time, "time", return_value=10_000_000_000):
        assert ops_snapshot.read_section("hosts", {}, path)["status"] == "stale"
    for name in ops_snapshot.SECTIONS:
        assert get_module("ops-" + name)["type"] == "host-monitor"
        assert "ops-" + name in HOST_MONITORS
