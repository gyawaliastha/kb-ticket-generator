"""Unit 6 evaluation: quantitative metrics for the kbgen pipeline.

Run from the repository root:
    $env:PYTHONPATH="src"; python evaluation/evaluate.py        (Windows PowerShell)
    PYTHONPATH=src python evaluation/evaluate.py                (macOS/Linux)

All data is synthetic and generated with a fixed seed, so results are repeatable.
Metrics:
  M1 validation accuracy  - labelled tickets (valid / missing field / duplicate)
  M2 privacy masking      - recall on sensitive values, false-positive rate on benign tokens
  M3 latency / throughput - wall-clock time of pipeline.run() on 100 / 1,000 / 10,000 tickets
  M4 memory footprint     - peak Python heap allocation (tracemalloc) for the same runs
"""
import contextlib
import csv
import io
import json
import platform
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

from kbgen.ingest import validate_tickets
from kbgen.pipeline import run
from kbgen.privacy import mask_text

HERE = Path(__file__).parent
SEED = 42
FIELDS = ["title", "description", "category", "troubleshooting_notes", "resolution"]
ISSUES = [
    ("VPN authentication failure", "network", "Cannot connect to the VPN gateway",
     "Re-imported the current VPN profile"),
    ("Outlook password prompts", "email", "Outlook asks for credentials repeatedly",
     "Cleared cached credentials and signed in again"),
    ("Shared drive access denied", "access", "Access denied on the team folder",
     "Added the user to the folder security group"),
    ("Printer offline", "hardware", "Floor printer shows offline",
     "Restarted the print spooler and re-added the printer"),
    ("MFA prompt not received", "account", "No MFA push notification on phone",
     "Re-registered the authenticator app"),
]


def make_ticket(i, rng):
    title, cat, desc, res = rng.choice(ISSUES)
    return {"title": f"{title} #{i}", "description": f"{desc} (case {i})", "category": cat,
            "troubleshooting_notes": "Checked account status", "resolution": res}


def labelled_dataset(n_valid=150, n_missing=30, n_dup=20, rng=None):
    """Return (tickets, expected) where expected is 'valid', 'missing' or 'duplicate'."""
    rows = [(make_ticket(i, rng), "valid") for i in range(n_valid)]
    for j in range(n_missing):
        t = make_ticket(10_000 + j, rng)
        t[rng.choice(["title", "description", "category", "resolution"])] = rng.choice(["", "   "])
        rows.append((t, "missing"))
    rng.shuffle(rows)
    # append exact repeats of earlier valid tickets; they come later, so they are the duplicates
    originals = rng.sample([t for t, label in rows if label == "valid"], n_dup)
    rows += [(dict(t), "duplicate") for t in originals]
    return [t for t, _ in rows], [label for _, label in rows]


def m1_validation(rng):
    tickets, expected = labelled_dataset(rng=rng)
    valid, rejected = validate_tickets(tickets)
    predicted = ["valid"] * len(tickets)
    for r in rejected:
        predicted[r["row"] - 1] = "duplicate" if r["errors"] == ["duplicate ticket"] else "missing"
    correct = sum(p == e for p, e in zip(predicted, expected))
    counts = {c: expected.count(c) for c in ("valid", "missing", "duplicate")}
    with (HERE / "eval_tickets.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS + ["expected"])
        w.writeheader()
        for t, e in zip(tickets, expected):
            w.writerow({**t, "expected": e})
    return {"records": len(tickets), "expected_counts": counts,
            "accepted": len(valid), "rejected": len(rejected), "correct": correct,
            "accuracy_pct": round(100 * correct / len(tickets), 1)}


# Each case: (text, sensitive values that must disappear, benign tokens that must survive)
PII_CASES = [
    ("User jane.doe@example.com cannot log in", ["jane.doe@example.com"], ["cannot", "log"]),
    ("Contact a.smith+it@corp.co.uk for access", ["a.smith+it@corp.co.uk"], ["Contact", "access"]),
    ("Gateway 10.20.30.40 refused the connection", ["10.20.30.40"], ["Gateway", "refused"]),
    ("Ping 192.168.1.15 timed out", ["192.168.1.15"], ["Ping", "timed"]),
    ("Call back on +1 (555) 123-4567 after lunch", ["555", "123-4567"], ["after", "lunch"]),
    ("Mobile 555-987-6543 is the best number", ["555-987-6543"], ["Mobile", "best"]),
    ("password: Winter2026! was shared in chat", ["Winter2026!"], ["shared", "chat"]),
    ("api_key=sk-test-123abc found in script", ["sk-test-123abc"], ["found", "script"]),
    ("token: eyJhbGciOiJIUzI1NiJ9 expired", ["eyJhbGciOiJIUzI1NiJ9"], ["expired"]),
    ("Secret=Pa55w0rd reused on two systems", ["Pa55w0rd"], ["reused", "systems"]),
    # values the current regular expressions are NOT designed to catch (known limitations)
    ("User John Smith reported the issue", ["John Smith"], ["reported", "issue"]),
    ("Laptop LT-HQ-0423 belongs to employee E104877", ["LT-HQ-0423", "E104877"], ["Laptop", "belongs"]),
    ("Passphrase is blue-horse-staple", ["blue-horse-staple"], ["Passphrase"]),
    # benign technical text that should be preserved
    ("Upgraded client to version 10.0.19045.1234", [], ["10.0.19045.1234", "Upgraded"]),
    ("Issue started on 2026-12-14 at 09:30", [], ["2026-12-14", "09:30", "started"]),
    ("Ticket INC0012345 linked to change CHG0045678", [], ["INC0012345", "CHG0045678"]),
    ("Error code 0x80070005 when saving", [], ["0x80070005", "saving"]),
    ("Disk is 512 GB with 120 GB free", [], ["512", "120", "free"]),
]


def m2_privacy():
    found = missed = kept = altered = 0
    details = []
    for text, sensitive, benign in PII_CASES:
        out = mask_text(text)
        s_hit = [s for s in sensitive if s not in out]
        b_lost = [b for b in benign if b not in out]
        found += len(s_hit)
        missed += len(sensitive) - len(s_hit)
        altered += len(b_lost)
        kept += len(benign) - len(b_lost)
        details.append({"input": text, "output": out,
                        "missed": [s for s in sensitive if s in out], "benign_altered": b_lost})
    total_s, total_b = found + missed, kept + altered
    return {"sensitive_values": total_s, "masked": found, "recall_pct": round(100 * found / total_s, 1),
            "benign_tokens": total_b, "benign_altered": altered,
            "false_positive_pct": round(100 * altered / total_b, 1), "cases": details}


def write_csv(path, n, rng):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for i in range(n):
            t = make_ticket(i, rng)
            t["description"] += f" user{i}@example.com from 10.0.{i % 250}.{i % 200}"
            w.writerow(t)


def m3_m4_performance(rng, sizes=(100, 1_000, 10_000), repeats=5):
    out = []
    for n in sizes:
        path = HERE / f"_perf_{n}.csv"
        write_csv(path, n, rng)
        times = []
        for _ in range(repeats):
            with contextlib.redirect_stdout(io.StringIO()):
                t0 = time.perf_counter()
                results = run(path)
                times.append(time.perf_counter() - t0)
        assert len(results) == n
        tracemalloc.start()
        with contextlib.redirect_stdout(io.StringIO()):
            run(path)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        path.unlink()
        med = statistics.median(times)
        out.append({"tickets": n, "median_s": round(med, 4), "min_s": round(min(times), 4),
                    "max_s": round(max(times), 4), "ms_per_ticket": round(1000 * med / n, 3),
                    "tickets_per_s": round(n / med), "peak_mem_mb": round(peak / 1_048_576, 2)})
    return out


def main():
    rng = random.Random(SEED)
    results = {"environment": {"python": platform.python_version(), "os": platform.platform(),
                               "processor": platform.processor()},
               "M1_validation": m1_validation(rng), "M2_privacy": m2_privacy(),
               "M3_M4_performance": m3_m4_performance(rng)}
    (HERE / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    env = results["environment"]
    print(f"Environment: Python {env['python']} on {env['os']}")
    v = results["M1_validation"]
    print(f"\nM1 Validation accuracy: {v['correct']}/{v['records']} = {v['accuracy_pct']}%"
          f"  (expected {v['expected_counts']}; accepted {v['accepted']}, rejected {v['rejected']})")
    p = results["M2_privacy"]
    print(f"M2 Masking recall: {p['masked']}/{p['sensitive_values']} = {p['recall_pct']}%"
          f"   false positives: {p['benign_altered']}/{p['benign_tokens']} = {p['false_positive_pct']}%")
    for c in p["cases"]:
        if c["missed"] or c["benign_altered"]:
            print(f"   - '{c['input']}' -> missed {c['missed']} altered {c['benign_altered']}")
    print("\nM3/M4 Performance (median of 5 runs)")
    print(f"{'tickets':>8} {'median s':>9} {'ms/ticket':>10} {'tickets/s':>10} {'peak MB':>8}")
    for r in results["M3_M4_performance"]:
        print(f"{r['tickets']:>8} {r['median_s']:>9} {r['ms_per_ticket']:>10} "
              f"{r['tickets_per_s']:>10} {r['peak_mem_mb']:>8}")


if __name__ == "__main__":
    sys.exit(main())
