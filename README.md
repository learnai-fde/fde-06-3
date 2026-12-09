# fde-06-3: Capstone: End-to-End Northwind FDE Solution

Reference implementation for **FDE Module 06.3 (Capstone: End-to-End Northwind FDE Solution)**.

## What This Covers

- **End-to-end capstone readiness (`evaluate_capstone_readiness`):** Verifies discovery, integrations/governance, observability/runbooks, champion rollout readiness, economic viability, and required artifact verification.
- **Stakeholder walkthrough summary (`docs/northwind_capstone_overview.md`):** Summarizes the full Northwind Freight triage architecture and tailored highlights for engineering and ops leaders.

## Setup & Running Tests

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
cp .env.example .env
python -m pytest -v
