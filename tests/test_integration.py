"""Integration tests: modules working together (ingest -> validate -> anonymize -> prompt)."""
import json

import pytest

from kbgen.generate import build_prompt
from kbgen.ingest import load_tickets, validate_tickets
from kbgen.pipeline import run
from kbgen.privacy import anonymize_ticket

TICKET = {"title": "VPN fails", "description": "User a.b@corp.com cannot connect",
          "category": "network", "troubleshooting_notes": "", "resolution": "Re-imported profile"}


def test_json_list_flows_through_all_modules(tmp_path):
    path = tmp_path / "tickets.json"
    path.write_text(json.dumps([TICKET]), encoding="utf-8")
    valid, rejected = validate_tickets(load_tickets(path))
    clean = anonymize_ticket(valid[0], 1)
    prompt = build_prompt(clean)
    assert not rejected
    assert "[EMAIL]" in prompt and "a.b@corp.com" not in prompt
    assert clean["reference_id"] in prompt


def test_single_json_object_is_accepted(tmp_path):
    path = tmp_path / "one.json"
    path.write_text(json.dumps(TICKET), encoding="utf-8")
    assert len(load_tickets(path)) == 1


def test_unsupported_file_type_is_refused(tmp_path):
    path = tmp_path / "tickets.txt"
    path.write_text("title,description", encoding="utf-8")
    with pytest.raises(ValueError):
        load_tickets(path)


def test_pipeline_counts_valid_missing_and_duplicate(tmp_path):
    path = tmp_path / "mixed.json"
    rows = [TICKET, dict(TICKET), dict(TICKET, title="Printer offline", resolution="")]
    path.write_text(json.dumps(rows), encoding="utf-8")
    results = run(path)
    assert len(results) == 1            # one valid, one duplicate, one missing resolution
    assert results[0]["status"] == "draft"
