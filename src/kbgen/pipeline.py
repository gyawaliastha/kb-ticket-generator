"""Runs ingest -> validate -> anonymize -> prompt. Drafts stay 'draft' until human approval (FR7)."""
import sys
from .ingest import load_tickets, validate_tickets
from .privacy import anonymize_ticket
from .generate import build_prompt


def run(path):
    valid, rejected = validate_tickets(load_tickets(path))
    for r in rejected:
        print(f"REJECTED row {r['row']}: {'; '.join(r['errors'])}")
    results = []
    for i, ticket in enumerate(valid, start=1):
        clean = anonymize_ticket(ticket, i)
        results.append({"reference_id": clean["reference_id"], "status": "draft",
                        "prompt": build_prompt(clean)})
    return results


def main(argv=None):
    """Command-line entry point with clear messages instead of tracebacks (B2, B3)."""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("Usage: python -m kbgen.pipeline <tickets.csv|tickets.json>", file=sys.stderr)
        return 2
    try:
        results = run(argv[0])
    except FileNotFoundError:
        print(f"Error: File not found: {argv[0]}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    for item in results:
        print(item["reference_id"], item["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
