"""System tests: the complete application run as a user would run it (command line)."""
import csv
import os
import subprocess
import sys
import time
from pathlib import Path

from kbgen.pipeline import run

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "sample" / "tickets.csv"
FIELDS = ["title", "description", "category", "troubleshooting_notes", "resolution"]


def cli(*args):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    return subprocess.run([sys.executable, "-m", "kbgen.pipeline", *map(str, args)],
                          capture_output=True, text=True, env=env, cwd=ROOT)


def write_csv(path, rows, encoding="utf-8"):
    with open(path, "w", newline="", encoding=encoding) as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def test_cli_processes_sample_file():
    r = cli(SAMPLE)
    assert r.returncode == 0
    assert "REJECTED row 3: missing or empty field: resolution" in r.stdout
    assert r.stdout.count(" draft") == 2


def test_cli_reports_missing_file_without_crashing():
    r = cli("data/sample/does_not_exist.csv")
    assert r.returncode == 1
    assert "Traceback" not in r.stderr
    assert "File not found" in r.stderr


def test_cli_shows_usage_when_no_file_given():
    r = cli()
    assert r.returncode == 2
    assert "Usage" in r.stderr and "Traceback" not in r.stderr


def test_excel_csv_with_byte_order_mark_is_read(tmp_path):
    path = tmp_path / "excel_export.csv"
    write_csv(path, [{"title": "Printer offline", "description": "Floor printer offline",
                      "category": "hardware", "troubleshooting_notes": "",
                      "resolution": "Restarted spooler"}], encoding="utf-8-sig")
    assert len(run(path)) == 1


def test_ten_thousand_tickets_within_two_seconds(tmp_path):
    path = tmp_path / "load.csv"
    write_csv(path, [{"title": f"Ticket {i}", "description": f"Case {i}", "category": "network",
                      "troubleshooting_notes": "Checked", "resolution": "Fixed"} for i in range(10_000)])
    start = time.perf_counter()
    results = run(path)
    assert len(results) == 10_000
    assert time.perf_counter() - start < 2.0


def test_repeated_runs_give_identical_reference_ids():
    first = [r["reference_id"] for r in run(SAMPLE)]
    second = [r["reference_id"] for r in run(SAMPLE)]
    assert first == second
