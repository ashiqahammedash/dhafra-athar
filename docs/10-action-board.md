# Phase 20 — Athar Action Board

## Purpose

Convert existing visitor requests and interest records into a practical,
prioritized list of next steps for the Al Dhafra demonstration. The Action
Board appears at the top of Athar Intelligence and works without an API key.
The optional AI suggestions remain available separately.

## Evidence and prioritization

- Work with consented demonstration requests that have a usable Athar Pass.
  Use only the current tail of each valid journey from the regional impact
  service; never surface transferred or completed requests again as open.
- Recommend existing compatible full-group alternatives using the recovery
  engine. Recalculate on each visit, with real demo inventory and stored
  request quotes. No capacity is allocated or held.
- Prefer feasible recovery and pending business decisions, then unmatched
  recovery requests, then future interest. Within recovery, rank full matches
  before unmatched cases and use existing quoted value as a tie-breaker.
- Show at most three recovery cases, two pending decisions and one leading
  cluster per discovery and reverse tourism category. Sort interest by
  recorded count first, indicative budget second.
- Existing requests link to the business dashboard or to a read-only,
  prefilled Opportunity Lab. The Lab uses current prices; a group is not
  split automatically.
- Future demand links to existing interest views. All suggestions require
  human review; the board sends no messages and makes no reservations.

## Boundaries

All records are simulated. Interest is neither a confirmed booking nor
verified unique customers. Quoted and indicative values are not revenue.
Each alternative is matched independently, so repeated capacity across
different requests must not be added or interpreted as concurrent
availability. The board does not reveal private pass tokens or visitor keys.
Existing reservation authorization, customer consent and transfer checks
remain in force.

## Validation

Run `python -m pytest -q`. Tests cover empty data, API-independent rendering,
live capacity and price changes, linked read-only simulations, deduplication
after transfer and completion, eligibility and privacy, bounded ranking,
and interest classification.
