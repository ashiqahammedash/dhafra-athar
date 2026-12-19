# Verified Passport and Golden Circle

## Why verification matters

The Phase 24 collectible originally counted self-declared exploration toward
Golden status. Phase 26 corrects that: marking all six communities explored
can no longer unlock Golden or its certificate. Previously recorded exploration
rows remain available as personal discovery history, but are not promoted to
verified evidence. The new tier is recalculated from verified sources.

## Demonstration procedure

1. Sign in as a visitor; open /passport and request a check-in QR at a configured
   community. The code expires in five minutes. Display the QR or copy its reference.
2. In another browser session sign in as an approved business assigned to that
   community, or as a trusted administrator operating a designated demo checkpoint.
   At /business/check-in choose the relevant community and enter the QR reference
   (a keyboard-compatible QR scanner can enter the same text). Confirm presence
   at the fictional checkpoint.
3. Refresh the visitor passport. The verified stamp and notification appear, and
   the operator sees a record in the check-in audit history.
4. Attempt the same reference again, a replaced/expired code, or a different
   community: the request is rejected. One verified stamp per visitor/community.
5. Repeat through all six configured communities. Administrators can operate a
   designated demo checkpoint for communities without a registered business.
6. Golden status unlocks /golden-circle and /golden-circle/certificate. Print
   the certificate or save it as PDF using the browser print dialog.
7. Three optional missions rely on new account-linked activity after reaching
   Golden: complete a subsequent local experience, register new unmet experience
   interest, and register new reverse-tourism interest. Athar Legacy recognizes
   completion of all three. No partner rewards are promised.

## Integrity

- Raw high-entropy code appears only on the visitor-generated check-in page,
  not in a URL, the database or operator history. Database stores its SHA-256 hash.
- Issuing a fresh unused code for the same account/community revokes previous ones.
- Validation checks active authenticated representative role, community assignment,
  active visitor, expiry, one-time state and prior verified participation.
- Conditional code consumption and unique audit stamp insertion commit atomically.
  Audit records include visitor, community, issuing challenge, validating account,
  business (where applicable), and UTC timestamp shown in UAE time.
- An existing verified completed demonstration experience also earns its destination
  stamp; it is unioned with check-ins so it cannot earn twice.
- Authorization checks and CSRF apply to all changes. Staff history is scoped to
  the assigned validating business; administrators have regional demo oversight.

## Limitations

This is an authorized staff attestation of a **simulated** check-in, not independently
verified physical attendance. A live pilot requires real operator onboarding, trusted
venue checkpoints, anti-fraud policies, supervision, audit review and revocation
procedures. Public festival QR, visitor clicks or GPS alone cannot confer verified
credit. A malicious or colluding authorized representative could still make a false
attestation; the audit record supports oversight but cannot prove physical presence.
No purchase is required. No financial rewards, official certification, partner
privileges or actual measured economic gains are claimed.
