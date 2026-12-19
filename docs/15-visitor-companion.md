# Athar Today & Visitor Companion

## Visitor flow

Sign in as a visitor. Athar Today becomes the personalized home screen, with
the next confirmed upcoming dated experience, planned arrival/departure/deadline,
request status totals, passport progress and the illustrative regional festival calendar.
The header notification bell shows the number of currently unread alerts. Opening
the inbox does not automatically mark alerts read. Use Mark read or Mark all as read.
Read state persists in the database and belongs to the visitor account.

## Announcement flow

An administrator can create a demonstration announcement from the admin dashboard,
choosing All Al Dhafra or a configured festival and a start/end in UAE time.
Published messages display publicly only during the configured interval; withdrawal
immediately hides the notice from the feed and visitor alerts. A festival-specific
notice enters the visitor inbox if it relates to an owned journey or the currently
selected starting festival. The public feed shows all active notices.
Use only fictional announcements and clearly label the demonstration.

## Integrity and limitations

- Status alerts follow the original account-owned journey and its validated current
  reservation; a status or transfer change creates a new unread alert key.
- A confirmed, dated experience within 24 hours has an in-app planning reminder
  until the scheduled window ends. Reminders use the current UAE clock and stored
  itinerary times. They do not use actual physical location, traffic or ferry data.
- Achievement alerts are derived from existing passport evidence.
- The current-state inbox displays up to 50 alerts. Old state notifications are
  replaced rather than retained as a permanent history. A read key cannot be created
  for another visitor's private notification. No background worker, push notification,
  SMS, email, or scheduled external delivery is implemented.
- Festival schedules remain simulated. All notices are demo administrator posts,
  not verified official announcements.
- New tables are additive; restart to initialize them. Existing accounts, bookings,
  passport stamps and prior automated tests are preserved.

## Tests

The new account-mode tests exercise personalized landing and authorization,
announcement scheduling/expiry/withdrawal, account-level read isolation, changed
reservation status alerts, achievement notifications, and UAE-time reminders.
