# Athar Digital Passport

The passport is a digital collectible tied to an active visitor account, not an
official travel document or a verified record of physical attendance.

## Rules

- Explorer: zero community stamps; Bronze: 1–2; Silver: 3–5; Golden: all six.
- One self-declared stamp per account/community. Repeated submissions cannot increase progress.
- Any of the six communities can be explored without a festival listing or spending money.
- A validated completed experience earns the receiving provider's community stamp automatically.
  It is derived from the existing impact engine's validated simulated transaction, not merely a
  request, reservation confirmation or a client-submitted completion flag.
- Stamps from manual exploration and completed experiences are unioned, never double counted.
- A completed recovery chain contributes one completed experience to its original visitor owner.
- The displayed dates use UAE time. Self-declared stamp dates record acknowledgment time, not
  real arrival or departure.
- Passport progress belongs to the logged-in account and survives logout or a new browser.

## Achievements

First Step (first recorded exploration or valid account-linked journey), Community Explorer
(three stamps), Local Champion (completed experience), Second Chance Hero (completed recovery),
Journey Master (completed dated experience), Opportunity Creator (consented unmet interest),
Al Dhafra Ambassador (all six stamps). Achievements are read-only derived indicators, not
cash rewards or official certifications. Golden Passport depends on community exploration,
not spending or unlocking every optional achievement.

## Development and validation

Adds one independent database table for exploration stamps; existing tables and accounts
are unchanged. Restart the app to create the table, log in as a visitor, and visit /passport.
The legacy isolated recording mode has no passport. Authentication, CSRF, database ownership,
duplicate stamp handling and achievement integrity are covered in tests/test_accounts.py.
