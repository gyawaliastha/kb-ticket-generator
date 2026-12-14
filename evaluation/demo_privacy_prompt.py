"""Unit 6 demo: show privacy masking and the grounded prompt for the first sample ticket.

Run from the repository root:  $env:PYTHONPATH="src"; python evaluation/demo_privacy_prompt.py
"""
from kbgen.ingest import load_tickets, validate_tickets
from kbgen.privacy import anonymize_ticket
from kbgen.generate import build_prompt
valid, rejected = validate_tickets(load_tickets("data/sample/tickets.csv"))
clean = anonymize_ticket(valid[0], 1)
print("RAW description   :", valid[0]["description"])
print("MASKED description:", clean["description"])
print("Reference ID      :", clean["reference_id"])
print("--- Prompt sent to model (first ticket) ---")
print(build_prompt(clean))

