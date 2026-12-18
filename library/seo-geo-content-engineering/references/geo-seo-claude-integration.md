# geo-seo-claude Integration Toolkit

## Purpose

These files adapt reusable parts of `zubair-trabzada/geo-seo-claude` into the existing evidence-first `seo-geo-content-engineering` workflow. They are support assets, not a second standalone framework.

## Files

- `scripts/citability_scorer.py` — heuristic passage-level scoring for a fetched page.
- `scripts/brand_scanner.py` — public brand/entity presence checklist and Wikipedia/Wikidata lookups.
- `references/geo-seo-claude-subagents/` — five specialist prompts for parallel analysis.

## Invocation order

1. Establish scope, business type, URL set, date and success metric.
2. Probe live HTML, robots.txt, sitemap, status codes and initial metadata.
3. Run the citability scorer as an advisory diagnostic.
4. Run the specialist analyses in parallel when the required data is available:
   - AI visibility and crawlers
   - platform/context analysis
   - technical SEO
   - content/E-E-A-T
   - schema
5. Run brand/entity checks using public sources only.
6. Synthesize sub-scores with evidence and limitations.
7. Convert findings into a prioritized action plan and re-audit contract.

## Dependencies

The scripts require Python packages `requests` and `beautifulsoup4`; `citability_scorer.py` also parses with `lxml` (`pip install requests beautifulsoup4 lxml`, or `pip install -r requirements.txt` from the skill folder). Install them in an isolated environment only when the user requests script execution. The scripts do not replace live browser/HTTP verification or official platform tools.

## Output contract

Every run should preserve:

- source URL and access date;
- query/model/context where relevant;
- raw or summarized evidence;
- heuristic scores and their components;
- unknowns and tool limitations;
- recommended action, owner, effort and verification metric.

A composite score is a prioritization aid, never a probability of citation, ranking, traffic or revenue.

## Safety

Do not bypass CAPTCHAs, robots/access controls, rate limits or authenticated boundaries. Do not manufacture brand mentions, reviews, Reddit activity, persona accounts, inbox signals or publisher placements. Require approval before publication, outreach, paid placements or changes to a client site.
