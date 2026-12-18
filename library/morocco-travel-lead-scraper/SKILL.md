---
name: morocco-travel-lead-scraper
description: Use when collecting public Morocco Maps leads safely.
---

# Morocco Travel Lead Scraper

Use the local tool at:

```text
~/.hermes/tools/morocco-travel-lead-scraper/morocco_travel_leads.py
```

## Purpose

Collect public business-listing fields for travel agencies and tour operators by Moroccan city. Keep raw listing data separate from later qualification in `local-business-growth-intelligence`.

## Safe operating rules

- Collect only public business-facing listing data.
- Use modest result limits and the built-in delay; do not parallelize city runs.
- Never use proxies to evade CAPTCHAs, blocks, rate limits or access controls.
- If Google Maps presents a security challenge or repeated timeout, stop and report it.
- Do not infer owners, private emails, personal profiles or missing facts.
- Preserve `maps_url`, query, city, source and retrieval timestamp.
- Review Google’s current terms and applicable law before scaling or commercial use.

## Commands

Dry-run planned searches:

```bash
C:/Python313/python.exe <path-to>/morocco-travel-lead-scraper/morocco_travel_leads.py --query "travel agency tour operator" --cities all --dry-run
```

Small transparent test:

```bash
C:/Python313/python.exe <path-to>/morocco-travel-lead-scraper/morocco_travel_leads.py --query "travel agency" --cities Marrakech --total 5 --delay 3 --headed --output C:/path/marrakech.csv --json-output C:/path/marrakech.json
```

Batch collection is explicitly opt-in:

```bash
C:/Python313/python.exe <path-to>/morocco-travel-lead-scraper/morocco_travel_leads.py --query "travel agency tour operator" --cities all --total 10 --delay 3 --output C:/path/morocco-agencies.csv --json-output C:/path/morocco-agencies.json
```

The default browser mode is headless. Use `--headed` for transparent QA and to manually stop if a challenge appears. Output is deduplicated by name/address/phone and is not an assertion that every listing is complete or current.

## Handoff

After collection, inspect the CSV/JSON, remove duplicates or obvious irrelevant businesses, preserve evidence URLs, and only then pass verified public fields to `local-business-growth-intelligence` for qualification and website analysis.
