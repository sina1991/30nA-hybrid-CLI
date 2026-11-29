"""Run a root-curated profile batch and publish a redacted result."""
import json
from pathlib import Path
import re
import subprocess
import tempfile

from modules.ops_snapshot import command

CONFIG = Path("/etc/30na/profile-check-ids")
STATE = Path("/var/lib/30na-profile-check")
ROOT = Path(__file__).resolve().parents[1]
NUMERIC_FIELDS = ("successful_runs", "requested_runs", "median_download_Mbps", "median_ttfb_ms")


def profile_ids(path=CONFIG):
    value = path.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[1-9][0-9]{0,5}(,[1-9][0-9]{0,5}){0,4}", value):
        raise ValueError("Set one to five profile IDs")
    numbers = value.split(",")
    if len(numbers) != len(set(numbers)):
        raise ValueError("Duplicate profile IDs")
    return value


def summary_rows(folder):
    reports = list(folder.glob("*/summary.json"))
    if len(reports) != 1:
        return []
    result = []
    for row in json.loads(reports[0].read_text(encoding="utf-8"))[:5]:
        item = {key: row[key] for key in NUMERIC_FIELDS
                if type(row.get(key)) in (int, float) or row.get(key) is None and key in row}
        if type(row.get("profile")) is int:
            item["profile"] = row["profile"]
        if row.get("status") in ("OK", "FAIL", "PARTIAL", "CONFIG_ERROR"):
            item["status"] = row["status"]
        result.append(item)
    return result


def run_batch():
    ids = profile_ids()
    target = STATE / "last-result.json"
    with tempfile.TemporaryDirectory(dir=STATE) as scratch:
        directory = Path(scratch)
        result = subprocess.run(
            [str(ROOT / "30na"), "-test", "-ids", ids, "-count", "1", "-bytes", "1000000",
             "-timeout", "20", "-connect-timeout", "8", "-output", scratch],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=150,
        )
        staged = directory / "result.json"
        staged.write_text(json.dumps(summary_rows(directory)), encoding="utf-8")
        staged.replace(target)
    return result.returncode


def inventory():
    # Local import in the collector avoids an import cycle.
    unit = dict(line.split("=", 1) for line in command(
        "systemctl", "show", "--no-pager", "-p", "ActiveState", "-p", "Result",
        "30na-profile-check.service").splitlines())
    try:
        rows = json.loads((STATE / "last-result.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        rows = []
    return [dict(unit, results=rows, configured=CONFIG.is_file())]


if __name__ == "__main__":
    import sys

    sys.exit(run_batch())
