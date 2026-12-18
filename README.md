# KB Ticket Generator

Proof-of-concept pipeline that turns resolved IT support tickets into draft knowledge-base (KB) articles using generative AI and Knowledge-Centered Service (KCS) principles. Capstone project, MSIT 5910.

```
tickets (CSV/JSON) -> validate -> anonymize -> extract -> generate draft -> quality checks -> human review -> store/evaluate
```

## Scope
Local Python workflow. Synthetic/anonymized tickets only. No live ticketing integration. Nothing is published without human approval.

## Layout
| Path | Purpose |
|---|---|
| `src/kbgen/` | Pipeline modules |
| `data/sample/` | Synthetic sample tickets |
| `docs/` | Requirements, architecture notes, design diagram |
| `tests/` | Unit, integration, system, and acceptance tests |
| `evaluation/` | Reproducible evaluation script and results |
| `logs/` | Saved test-run logs |
| `outputs/` | Generated drafts and evaluation results |

## Run (Windows PowerShell)
```
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
$env:PYTHONPATH = "src"
python -m kbgen.pipeline data/sample/tickets.csv
```

## Run (macOS/Linux)
```
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m pytest
PYTHONPATH=src python -m kbgen.pipeline data/sample/tickets.csv
```

## Tests
| File | Level | What it checks |
|---|---|---|
| `test_ingest.py`, `test_privacy.py`, `test_generate.py`, `test_pipeline.py` | Unit | Each module on its own |
| `test_integration.py` | Integration | Modules passing data to each other (CSV and JSON) |
| `test_system.py` | System | The command-line application end to end, errors, load, repeatability |
| `test_acceptance.py` | Acceptance | Each functional requirement (FR1-FR7) and known limitations (xfail) |

## Reporting problems
Open a GitHub issue labelled `bug`, `enhancement`, or `security`. Fixes go on a `fix-*` branch with a test that reproduces the problem, and every release is recorded in `CHANGELOG.md`.

## Branching
`main` stable milestones, `development` integration, `feature-*` and `docs-*` branches via pull request. Commit style: `feat:`, `fix:`, `docs:`, `test:` with the requirement ID, e.g. `feat: validate required fields (FR2)`.
