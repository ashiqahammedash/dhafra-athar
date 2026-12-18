# Phase 21 — itinerary-aware recovery (illustrative pilot)

The QR welcome page identifies the configured originating festival from its database ID; it is not GPS, a verified physical check-in or tracking. The visitor enters their planned arrival, departure from the origin and latest finish time at the destination in UAE local time (UTC+4). The pilot calendar covers **18 December 2026–31 July 2027**, deliberately simulated rather than official event dates. All six festival records have a date range and daily opening hours; all nine seeded experiences have a recurring daily slot. The known origin/destination venue labels are illustrative; the Liwa–Madinat Zayed transfer assumption is 60 minutes plus a 15-minute buffer, not a distance or live navigation result.

The same-day planner rejects sessions before estimated arrival, after the deadline, outside destination hours, or with no known schedule. It explicitly distinguishes time feasibility from offer-wide capacity. New optional itinerary rows store selected session and visit window; the existing unscheduled request lifecycle remains supported. Recovery filters compatible providers by the same stored window, and the visitor must accept the revised proposed time and quote. The business reviews the scheduled request and confirmation rechecks the configured slot and existing capacity. The existing database startup creates the new optional table without data resets or column changes. Back up the local database before applying the patch.

Example: planned Liwa arrival 10:30, departure 13:00, latest finish 17:30, earliest destination arrival 14:15. The original 15:00–16:00 Sadu workshop fits; a 13:30–14:30 same-price alternative cannot be reached. The AED 340 studio's 15:30–16:30 session fits. A 17:30–18:30 alternative finishes too late. These are fictional sessions for the test scenario. The Action Board and Athar Pass display the proposed session.

Limitations: does not verify actual event dates, venue coordinates, traffic, real attendance, travel to a later destination, return transport, multi-stop optimization, concurrent requests across a visitor itinerary, real payment or per-session inventory. Existing capacity remains conservatively offer-wide. Scheduled collaborative splits are not proposed; the existing Lab is an unscheduled hypothetical tool. The demo permits immediate simulated confirmation/completion, not enforcement of physical attendance. Real-world operation requires organizer-maintained venue/calendar/slot inventories and consent-based location or route services.


## Regional demo calendar

| Festival | Demo date range | Hours (UAE time) |
| --- | --- | --- |
| Liwa International Festival | 18 Dec 2026–3 Jan 2027 | 10:00–21:00 |
| Al Dhafra Festival | 18–24 Dec 2026 | 11:00–19:00 |
| Al Sila Marine Festival | 9–11 Apr 2027 | 09:00–19:00 |
| Al Dhafra Maritime Festival | 10–13 Apr 2027 | 10:00–20:00 |
| Historic Dalma Race Festival | 10–13 Apr 2027 | 09:00–18:00 |
| Liwa Dates Festival | 16–24 Jul 2027 | 10:00–19:00 |

These are invented demonstration fixtures, not official listings. A date range and daily hours are shown on festival discovery, QR welcome and regional map pages. Every seeded experience displays its session. The planner evaluates both festival dates: it labels non-overlapping future or ended festivals; it refuses to infer a ferry connection where none is configured. The seed stores festival dates in existing start/end columns; older seeded databases use the same demo catalogue fallback. Catalogue hours and session times remain configured fixtures, not live inventory. Al Sila and Liwa International have no directly linked demo offers; the festival dates are nevertheless visible. Future-date interests are exploratory and do not auto-book a new trip.
