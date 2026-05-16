# HackerRank Orchestrate Support Agent

This directory contains a terminal-based support triage agent for the HackerRank Orchestrate challenge.

## What it does

The agent reads `support_tickets/support_tickets.csv`, classifies each ticket, retrieves the best match from the local `data/` corpus, and writes grounded predictions to `support_tickets/output.csv`.

It is designed to:
- classify `request_type` as `product_issue`, `feature_request`, `bug`, or `invalid`
- decide whether to `reply` or `escalate`
- classify `product_area` into evaluator-facing support areas while using shared internal safety signals
- generate a safe, grounded `response`
- provide a concise `justification`

## How to run

From the repository root:

```bash
python3 code/main.py
```

This will:
- read tickets from `support_tickets/support_tickets.csv`
- write predictions to `support_tickets/output.csv`
- use the local corpus under `data/`

## Optional flags

```bash
python3 code/main.py --input support_tickets/support_tickets.csv --output support_tickets/output.csv --corpus data
```

## Notes

- This agent does not call any external APIs.
- It uses only the provided `data/` corpus for grounding.
- Product areas intentionally stay compatible with the sample/evaluator style, such as `screen`, `community`, `privacy`, `conversation_management`, `travel_support`, and `general_support`. The code still uses shared internal signals for risk detection across billing, account access, security, API, education, and merchant/dispute scenarios.
- It is deterministic and compatible with a standard Python 3 runtime.
