---
name: lead-quality-gate
description: Use when an AI agent has produced a CSV of sales leads and you need a deterministic check for fresh buying signals, buyer fit, pay evidence, and usable contact details before outreach.
---

# lead-quality-gate

Run `lead-quality-gate leads.csv` after lead research and before a list is handed to a salesperson or another automation. A zero exit code means every row passed; a one means at least one row needs review.

The input CSV should include `business`, `signal`, `trigger_type`, `signal_date`, `pay_evidence`, `phone`, `phone_source_url`, `source_url`, and `exact_quote`. Only rows that pass are written when `--out passed.csv` is supplied.
