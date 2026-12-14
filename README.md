# lead-quality-gate

[![tests](https://github.com/Ravishankerchaturvedi/lead-quality-gate/actions/workflows/tests.yml/badge.svg)](https://github.com/Ravishankerchaturvedi/lead-quality-gate/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

**Reject weak or non-buying leads before they reach outreach.** lead-quality-gate is a deterministic, dependency-free CSV check for fresh buying signals, buyer fit, pay evidence, and usable phone numbers.

## Problem

A lead list can look researched while containing stale signals, directory phone numbers, non-buyers, or businesses with no evidence they can pay. This gate makes those failure modes visible before an AI agent or salesperson spends time on the list.

## Install

```bash
pip install -e .[test]
```

## Quickstart

Run the worked example. It contains one synthetic lead that passes and one synthetic lead that fails, so the command exits `1` as designed.

```bash
lead-quality-gate examples/leads.csv --today 2026-12-14
```

Output from a real run on 2026-12-14:

```
PASS Northstar Studio                             
FAIL Harbor Goods                                  signal is only reviews/rating/no-website; no pay evidence

SUMMARY: 1/2 rows pass the lead-quality gate
```

Write only passing rows for the next stage:

```bash
lead-quality-gate examples/leads.csv --today 2026-12-14 --out /tmp/passed.csv
```

## How it works

The command reads a CSV with `business`, `signal`, `trigger_type`, `signal_date`, `pay_evidence`, `phone`, and optional source fields. A row fails when it has no real trigger, an old or missing signal date, a government or other non-buyer identity, no pay evidence, no phone, a directory-sourced phone, or a phone shared by different businesses. `--live` additionally loads non-Maps source pages and checks that words from `exact_quote` appear on the page.

Dates are evaluated against today; `--today YYYY-MM-DD` makes audits and tests reproducible. The tool never calls a model and never sends data anywhere during an offline run.

## Use it with AI agents

Put the gate after lead research and before outreach or CRM import:

```bash
lead-quality-gate leads.csv --out passed.csv && send_to_crm passed.csv
```

- Exit code `0` means every row passed.
- Exit code `1` means at least one row failed; inspect the printed reasons.
- Exit code `2` means the input could not be read or is malformed.

An agent can repair or remove failed rows, rerun the gate, and only continue when the command returns `0`.

## Limits

- Rules are deliberately conservative and English-oriented; they do not prove that a lead will buy.
- CSV is the supported input format; JSON conversion is outside this small gate.
- Offline checks trust the supplied signal and quote. `--live` uses public pages as they respond at run time, skips Maps pages, and does not render JavaScript.
- A phone number is treated as shared when its normalized last ten digits occur for different business names in the same file.
- Keep source URLs and quotes reviewable; the tool does not store a separate audit file.

## About

Built by Ravi Shanker Chaturvedi at RAD Media, Mumbai. This comes from practical lead-list quality checks distilled into a small open-source gate; we build AI systems for growing businesses. Questions, bugs or a custom build: open an issue.
