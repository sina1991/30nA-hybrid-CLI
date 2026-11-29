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


def test_control_applies_only_valid_persistent_operations():
    import os
    import socket
    from threading import Thread

    from modules import ops_control

    tunnel_id = "a" * 24
    with patch.object(ops_control.persistent_forward, "operate", return_value=True) as forward, \
            patch.object(ops_control.two_vps, "operate") as reverse:
        for uid, action, expected in [
            (os.getuid() + 1, "start", None),
            (os.getuid(), "shell", None),
            (os.getuid(), "start", {"status": "applied"}),
        ]:
            client, peer = socket.socketpair()
            with client, peer:
                client.settimeout(3)
                ops_control.send_message(client, {"action": action, "id": tunnel_id})
                def run():
                    with peer:
                        ops_control.serve(peer, uid)
                worker = Thread(target=run)
                worker.start()
                try:
                    if expected is None:
                        with pytest.raises((OSError, ValueError)):
                            ops_control.read_message(client)
                    else:
                        assert ops_control.read_message(client) == expected
                finally:
                    worker.join(timeout=3)
            assert not worker.is_alive()
        forward.assert_called_once_with(tunnel_id, "resume")
        reverse.assert_not_called()


def test_creation_accepts_only_typed_tunnel_fields():
    from modules import ops_control

    spec = {"mode": "forward", "remote_id": 2, "local_port": 9500, "remote_port": 443}
    assert ops_control.creation_arguments(spec) == [
        "-tunnel", "-forward", "-remote-id", "2", "-local-port", "9500",
        "-remote-port", "443", "-localhost", "-persistent",
    ]
    for invalid in ({"remote_id": 1}, {"local_port": True}, {"remote_port": 65536},
                    {"bind": "--help"}, {"command": "id"}):
        with pytest.raises(ValueError):
            ops_control.creation_arguments({**spec, **invalid})
    with patch.object(ops_control, "send_request", return_value={"status": "applied"}) as send:
        assert ops_control.request_creation(spec) == {"status": "applied"}
        send.assert_called_once_with({"action": "create", "spec": spec})


def test_host_removal_preserves_tunnel_dependencies_and_service_policy(tmp_path):
    from types import SimpleNamespace
    from modules import ops_control

    policy = tmp_path / "ops-managed-units"
    policy.write_text("ssh.service\nexample.service\n")
    with patch.object(ops_control, "SERVICE_POLICY", policy), \
            patch.object(ops_control.subprocess, "run", return_value=SimpleNamespace(
                stdout='[{"host":"peer.example.com"}]'
            )), patch.object(ops_control, "run_cli", return_value="applied") as command:
        assert ops_control.manage("host-remove", {"address": "Peer.Example.com"}) == "conflict"
        assert ops_control.manage("service-stop", {"unit": "ssh.service"}) == "forbidden"
        command.assert_not_called()
        assert ops_control.manage("service-restart", {"unit": "example.service"}) == "applied"
        command.assert_called_once_with(["-service", "-restart", "-unit", "example.service"])


def test_profile_batch_config_and_dashboard_result_redaction(tmp_path):
    import json
    from types import SimpleNamespace
    from modules import ops_control, ops_profiles

    source = tmp_path / "ids"
    source.write_text("1,3,5")
    assert ops_profiles.profile_ids(source) == "1,3,5"
    source.write_text("1,1")
    with pytest.raises(ValueError):
        ops_profiles.profile_ids(source)
    report = tmp_path / "run"
    report.mkdir()
    (report / "summary.json").write_text(json.dumps([{
        "profile": 3, "status": "OK", "successful_runs": 1,
        "label": "secret", "endpoint": "private.example", "link": "private",
    }]))
    assert ops_profiles.summary_rows(tmp_path) == [
        {"profile": 3, "status": "OK", "successful_runs": 1},
    ]
    with patch.object(ops_profiles, "profile_ids", return_value="3"), \
            patch.object(ops_control.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
        assert ops_control.manage("profile-run", {}) == "queued"
        assert run.call_args.args[0] == ["systemctl", "start", "--no-block", "30na-profile-check.service"]
    with pytest.raises(ValueError):
        ops_control.management_arguments("profile-run", {"profiles": "/etc/shadow"})


def test_telegram_uses_dynamic_backup_after_primary_failure():
    from modules import ops_telegram_routes
    from thirtyna.agents import telegram

    with patch.object(ops_telegram_routes, "routes", return_value=[
        {"host": "backup.example.com", "port": 19443, "priority": 20},
    ]), patch.object(telegram, "request", side_effect=[
        telegram.TelegramError("offline"), KeyboardInterrupt,
    ]) as api:
        with pytest.raises(KeyboardInterrupt):
            telegram.poll("mock", 1, (18443,))
        assert [call.args[0] for call in api.call_args_list] == [18443, 19443]


def test_managed_relay_publishes_only_after_telegram_probe(tmp_path):
    import socket
    from modules import ops_snapshot, ops_telegram_routes
    from thirtyna.agents import telegram

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    spec = {"host": "peer.example.com", "port": port, "priority": 20}
    with patch.object(ops_telegram_routes, "DIRECTORY", tmp_path), \
            patch.object(ops_telegram_routes, "UNITS", tmp_path), \
            patch.object(ops_snapshot, "hosts", return_value=[{"kind": "REMOTE", "name": spec["host"]}]), \
            patch.object(telegram, "enable_unit") as enable, \
            patch.object(telegram, "probe", return_value=port) as probe:
        assert ops_telegram_routes.add(spec) == "applied"
        assert ops_telegram_routes.routes() == [spec]
        probe.assert_called_once_with((port,))
        assert f"127.0.0.1:{port}:api.telegram.org:443" in enable.call_args.args[1]
