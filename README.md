# Dhafra Athar

### Every Visit Leaves a Lasting Impact

**Tatweer Hackathon - Edition 2 | 2026**

**Track 2 - Community: From Visitors to Opportunity**

![Milestone](https://img.shields.io/badge/milestone-final_MVP-green)
![Tests](https://img.shields.io/badge/tests-136_passed-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)
![Status](https://img.shields.io/badge/status-working_prototype-green)

---

## Final MVP — 19 December 2026

**Tatweer Community Track · Milestone 3 passed · 136 automated tests passed.**

Dhafra Athar links festival visitors to Madinat Zayed's small businesses,
productive families and traditional artisans, retaining customer demand across
communities instead of losing it when a festival ends or a provider is unavailable.

**Judges: [Start here - MVP evidence and technical review guide](JUDGES.md)**

### Changes since Milestone 3

- **Proactive Action Board:** prioritizes unfulfilled and pending requests and emerging demand from database evidence.
- **Regional calendar and journey planner:** uses illustrative UAE-date/time windows, capacity and transfer allowances to filter feasible sessions and recovery alternatives.
- **Mobile-first navigation:** a guided visitor journey at one fingertip, with separate visitor, business and administrator accounts and provider-scoped access.
- **Athar Today:** account-owned reservations, upcoming sessions, current-status notifications and administrator-published, time-bounded festival announcements.
- **Verified Digital Passport:** six community stamps, obtained through validated demo experience completion or one-time staff-attested check-ins. Exploration clicks alone never unlock Golden status.
- **Golden Circle:** printable Ambassador recognition and three further activity-based impact missions; no promised monetary benefits.

### Final Working MVP Demonstration

[Watch the complete final MVP demonstration](https://youtu.be/ikP5fXsSVxU)

The final 41-scene demonstration validates successful reservations,
schedule-aware opportunity recovery, unresolved group demand, collaborative
fulfillment planning, verified passports, all three Golden Impact Missions,
Reverse Tourism, business intelligence and regional economic impact.

- 136 automated tests passed.
- 3 completed demonstration experiences.
- AED 820 in simulated completed economic value.
- AED 750 in retained unfulfilled demand.
- AED 900 in indicative future buying interest.
- Six verified demonstration community stamps.

All commercial outcomes, schedules and check-ins are simulated.

[Milestone 3 narrated working core (earlier build)](https://youtu.be/HPgyvtB0oYg)

### Reviewer quick start

Install and seed the local demonstration using [Getting Started](#getting-started).
No external AI key is required for the reservation, recovery, Action Board,
calendar, account, passport or impact workflows. Register a fictional visitor at
`/register/visitor`. Create a local administrator, register a fictional provider
at `/register/business`, then approve that business in `/admin` before signing in
at `/login/business`. Use a fresh test database and fictional contact details.

**Prototype boundaries:** schedules, transfer times, business data, check-ins and
economic figures are simulated. No actual payment, independently verified physical
attendance, live GPS, SMS, or government-issued passport is claimed.

Two potential users tried the earlier working core. Their feedback motivated
clearer navigation, explanations of value and regional discovery. The final
build has passed 136 automated tests; further live-pilot validation remains needed.

## Our Vision

One Region. Connected Communities. Lasting Impact.

Dhafra Athar transforms individual festival visits into
continuous economic opportunities for local businesses,
productive families and traditional artisans across Al Dhafra.

## The Community Problem

Al Dhafra attracts significant visitor audiences through
its cultural, agricultural, maritime and heritage festivals.

However, businesses may have limited opportunities to
retain customer demand beyond individual festival visits.

Dhafra Athar addresses four potential challenges:

- Customer demand remaining within individual festivals.
- Business opportunities lost when requests cannot be fulfilled.
- Limited visibility of emerging customer interests.
- Difficulty maintaining customer relationships after festivals.

These challenges and their commercial significance require
continued real-world validation.

## Target Community

Initial pilot: Madinat Zayed, Al Dhafra, UAE.

Primary beneficiaries:

- Small local businesses
- Productive families
- Traditional artisans

Additional stakeholders include festival visitors,
local youth and festival organizers.

## Our Solution

Dhafra Athar is a QR-enabled, AI-assisted regional
economic coordination platform.

Visitors discover experiences, request reservations,
recover unavailable opportunities and remain connected
with Al Dhafra after returning home.

Local businesses gain visibility into customer requests,
unfulfilled demand and potential future opportunities.

## Athar Intelligence

One intelligence layer. Four interconnected capabilities.

| Capability | Function |
|---|---|
| Athar Exchange | Connect customer demand across festivals |
| Athar Recover | Identify alternatives for unfulfilled requests |
| Athar Discover | Identify emerging demand and future customers |
| Athar Impact | Track completed experiences and regional outcomes |

AI-generated business suggestions use aggregated application
data. Commercial decisions remain under human control.

## Working Prototype

| Feature | Implementation |
|---|---|
| Festival discovery | Working |
| Festival-specific welcome pages | Working |
| Festival QR generation | Working |
| Cross-festival demand transfer | Working |
| Athar Pass generation | Working |
| Business reservation confirmation | Working |
| Capacity management | Working |
| Alternative provider matching | Working |
| Recovery transfer | Working |
| Collaborative fulfillment planner | Working simulation |
| Single-use pass redemption | Working |
| Emerging opportunity discovery | Working |
| Reverse Tourism | Working |
| Regional impact tracking | Working |
| Visual business intelligence | Working |
| Live AI business suggestions | Working with API configuration |
| Separate visitor, provider and administrator accounts | Working demo role-based access |
| Guided visitor experience and My Journey | Working |
| Interactive regional map | Working |
| Digital impact receipts | Working |
| Opportunity Lab | Working simulation |
| Athar Action Board | Working, database-driven prioritized actions |
| Regional economic flow visualization | Working |
| Refined dashboard layout and accessibility | Implemented |
| Dated itinerary and schedule-aware recovery | Working with illustrative calendar |
| Athar Today and in-app notifications | Working |
| Administrator announcements | Working |
| Verified Digital Passport and Golden Circle | Working demo checks and rewards |

## Demonstration Scenario

Ahmed visits Liwa International Festival with his family.

1. He scans the festival QR code and opens Athar.
2. He discovers a Sadu weaving workshop in Madinat Zayed.
3. He requests four places worth AED 300.
4. The original provider cannot fulfill the request.
5. Athar identifies suitable alternative providers.
6. Ahmed selects an alternative worth AED 340.
7. The receiving business confirms the reservation.
8. The experience is completed through pass redemption and a digital
   impact receipt records the simulated outcome.
9. Ahmed registers future interest in traditional crafts
   after returning to Dubai.
10. Local businesses discover opportunities through
    the Athar Intelligence dashboard.

All prices, providers and commercial outcomes in this
scenario are demonstration data, not actual transactions.
The completed replacement contributes AED 340 in simulated completed
value; the original AED 300 request is not counted again. Four participants
and one recovered journey are recorded. Future demand remains separate
from completed value.

## System Architecture

```mermaid
flowchart TD
    A[Festival QR Entry] --> B[Visitor Welcome Page]
    B --> C[Athar Exchange]
    B --> D[Athar Discover]
    B --> E[Reverse Tourism]
    C --> F[Athar Pass]
    F --> G[Business Confirmation]
    G -->|Unavailable| H[Athar Recover]
    H --> G
    G -->|Confirmed| I[Experience Redemption]
    I --> J[Athar Impact]
    D --> K[Regional Intelligence]
    E --> K
    J --> K
    K --> L[Visual Business Dashboard]
    K --> M[AI Business Suggestions]
```

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python 3.14, Flask |
| Database | SQLite, SQLAlchemy |
| AI integration | OpenAI API |
| QR generation | Python qrcode, Pillow |
| Testing | pytest |
| Security | CSRF protection and local demo access controls |
| Version control | GitHub |

## Getting Started

### Installation

Clone the repository:

```bash
git clone https://github.com/ashiqahammedash/dhafra-athar.git
cd dhafra-athar
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies and initialize the demonstration data:

```bash
python -m pip install -r requirements.txt
python seed.py
python seed_recovery_demo.py
```

Use a fresh demonstration database for initial seeding.

### Local account setup (default MVP)

Keep the legacy bypass disabled and set a random secret for your local session in
the same PowerShell terminal used to launch the app:

```powershell
Remove-Item Env:ATHAR_LEGACY_DEMO -ErrorAction SilentlyContinue
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
python -m flask --app app:create_app create-admin
```

Use a unique test password when prompted; there are no default administrator
credentials. After launch, use `/register/visitor` to create a visitor account.
Register a business application at `/register/business`, select a seeded provider,
then sign in at `/login/admin` and approve it. Sign out before switching account
roles. The approved provider signs in via `/login/business`.

Visit the visitor's `/today`, `/journey/planner`, `/notifications`, and `/passport`.
For a free community check-in, a visitor requests a temporary QR from their passport
and an authorized provider or administrator validates the reference at
`/business/check-in`. An administrator can publish or withdraw demonstration
announcements at `/admin/announcements`.

This is a loopback demonstration, not production-ready identity verification.
Use fictional data, never real customer passwords or records.

### Optional AI Configuration

The core application and database-driven dashboards work
without an OpenAI API key.

For live AI suggestions, configure an API key securely
through the environment.

```powershell
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "Enter API key" -AsSecureString)).Password
```

Never commit API keys, passwords or private pass tokens
to the repository.

### Start the Application

```bash
python -c "from app import create_app; create_app().run(host='127.0.0.1', port=5000, debug=False)"
```

Open http://127.0.0.1:5000 in your browser.

## Application Interfaces

| Interface | Local URL |
|---|---|
| Homepage | http://127.0.0.1:5000/ |
| Festival Discovery | http://127.0.0.1:5000/festivals |
| Liwa Welcome Page | http://127.0.0.1:5000/welcome/1 |
| Liwa Festival QR | http://127.0.0.1:5000/festival-qr/1 |
| Discover Opportunities | http://127.0.0.1:5000/discover |
| Stay Connected | http://127.0.0.1:5000/reverse-tourism |
| Future Customers | http://127.0.0.1:5000/reverse-tourism/dashboard |
| Business Portal | http://127.0.0.1:5000/business/dashboard |
| Athar Intelligence | http://127.0.0.1:5000/intelligence |
| Regional Impact | http://127.0.0.1:5000/insights |

## Technical Validation

Latest local validation: December 19, 2026, on `phase-26-verified-passport` — **136 passed in 31.13 seconds** (owner-reported terminal result).

- Milestone 3 baseline: 80 automated tests passed in 3.91 seconds; zero failures.
- Phase 20: 88 automated tests passed on the Action Board build.
- Final MVP: 136 tests passed, including account isolation, itinerary-aware recovery, notifications, announcement lifecycle, check-in authorization and replay rejection, Golden unlock and later mission activity.
- Earlier validation on December 13: 11 application pages returned HTTP 200.
- Festival QR PNG generation verified.
- Automatic festival selection verified.
- Invalid festival inputs rejected.
- Reservation and recovery workflows tested.
- AI integration and structured suggestions tested.

Run the automated test suite:

```bash
python -m pytest -q
```

Technical testing does not establish real-world commercial
effectiveness.

## Real-User Validation

Two potential users personally tested the prototype before the Milestone 3 submission.

| Tester | Feedback |
|---|---|
| Potential user 1 (company operating two outlets in Liwa) | Appreciated the concept, but identified the need to communicate the platform’s value and visitor navigation more clearly. |
| Potential user 2 (planning to visit Liwa) | Responded positively and highlighted the potential usefulness of live festival deployment, where additional practical needs may emerge. |

### What we learned and improved

- Make the problem and visitor journey easier to understand from the first screen.
- Reduce navigation friction through guided experiences and regional discovery.
- Provide clearer visibility of reservations, recovered opportunities and completed impact through My Journey and digital impact receipts.
- Improve dashboard presentation and accessibility.

The guided experience, regional map, impact receipts, Opportunity Lab,
mobile-first navigation and the personalized Athar Today companion are included
in the latest build.
The revised experience has passed automated regression testing; further user
retesting and live festival validation remain future steps.

These two exploratory evaluations provide qualitative feedback, not evidence
of market adoption or measured real-world economic impact.

## Demonstration Videos

### Check-in 2 - Earlier Prototype

[Watch the Check-in 2 demonstration](https://youtu.be/XypBzcH0Drc)

This recording demonstrates the earlier v0.3.1 prototype.

### Milestone 3 - Working Core

[Watch the Milestone 3 working core demonstration](https://youtu.be/HPgyvtB0oYg)

The 23-scene walkthrough demonstrates festival entry, regional discovery,
reservation and recovery, digital impact receipts, Opportunity Lab,
reverse tourism and AI-assisted intelligence. The narration is AI-generated.
All commercial examples and economic figures are simulated.

## Privacy and Responsible AI

- AI receives aggregated demonstration business information.
- Private pass tokens and API credentials are excluded
  from the AI intelligence context.
- Interest registration requires consent.
- AI recommendations are advisory.
- Potential spending is not treated as actual revenue.
- Browser sessions are not verified unique individuals.
- Human approval is required for reservation decisions.

## Prototype Limitations

- All commercial providers, offers and transactions are simulated.
- No real payments or commercial bookings are processed.
- Collaborative fulfillment is a planning simulation.
- Festival partnerships have not been established.
- QR codes default to a localhost address.
- Public deployment and production security remain future work.
- Demand signals require commercial validation.
- Real-world economic impact has not been established.

## Pilot feasibility and impact

A practical pilot would start with one festival organizer or community coordinator
operating the administrator role and a small number of participating local
providers. The coordinator would verify provider authorization and operate
designated free check-in points; providers would confirm capacity and completion.
Visitors would access the mobile-friendly web app without an installation.

The prototype uses Flask, SQLite and open-source libraries; AI suggestions are
optional. A live pilot would need hosting, secure production identity and backups,
provider onboarding, confirmed schedules, accessibility and privacy review, and
operator time. Real costs and funding would be assessed with the organizer, not
assumed from this demonstration. Measure accepted requests, recovered journeys,
completed experiences, repeat community visits and opted-in future interests;
compare those against baseline festival activity before claiming economic impact.
No external partnership or real-world sales are claimed.

## Project Documentation

- [Problem Analysis](docs/01-problem-analysis.md)
- [Competitor Analysis](docs/02-competitor-analysis.md)
- [Solution Design](docs/03-solution-design.md)
- [System Architecture](docs/04-system-architecture.md)
- [AI Agent Design](docs/05-ai-agent-design.md)
- [Milestone Development Plan](docs/06-milestone-development-plan.md)
- [Guided Experience](docs/07-guided-experience.md)
- [Regional Map and Impact Receipts](docs/08-regional-map-impact-receipt.md)
- [Opportunity Lab](docs/09-opportunity-lab.md)
- [Athar Action Board](docs/10-action-board.md)
- [Journey Planner](docs/11-journey-planner.md)
- [Visitor Navigation](docs/12-visitor-navigation.md)
- [Accounts and Roles](docs/13-accounts.md)
- [Digital Passport](docs/14-digital-passport.md)
- [Visitor Companion](docs/15-visitor-companion.md)
- [Verified Passport and Golden Circle](docs/16-verified-passport.md)

Design documents describe the project's development
and may include proposed future capabilities.

## Milestone Roadmap

| Milestone | Date | Status |
|---|---|---|
| Community Problem Definition | December 5 | Completed |
| Initial Working Prototype | December 10 | Developed |
| Working Core | December 15 | Implemented and tested (80 tests passed) |
| Real-User Validation | December 15 | Initial testing completed (two potential users) |
| Milestone 3 Submission | December 15 | Passed |
| Final MVP Submission | December 19 | Final tested build prepared |

## License

MIT License.

---

Dhafra Athar is an independent hackathon initiative.

**One Region. Connected Communities. Lasting Impact.**


### Itinerary-aware recovery pilot

An illustrative six-festival calendar from December 2026 to July 2027 evaluates visitor-declared arrival/departure, destination dates, daily hours, nine experience session times and simulated mainland transfer allowances. It retains the selected session on the Athar Pass and filters recovery alternatives by the same visit window. See [journey planner scope and limitations](docs/11-journey-planner.md). The pilot is not a live event calendar or GPS/navigation system.


The visitor experience uses a task-first homepage and persistent mobile navigation. See [visitor navigation](docs/12-visitor-navigation.md).

## Phase 23 — Individual accounts and role-based portals

The default application now uses database-backed visitor, business and administrator accounts.
Visitors can browse as guests and sign in to create and retrieve their own reservations.
Business applicants choose an existing demo provider and require administrator approval.
Administrators can review provider dashboards and regional intelligence, but cannot confirm or
redeem reservations on behalf of a provider. Existing demo records remain intact; old anonymous
passes are not silently claimed by any new account. New account-linked requests remain accessible
following recovery because ownership belongs to the original journey.

Create the first administrator in a trusted local terminal (no default credentials):

```powershell
python -m flask --app app:create_app create-admin
```

Run the app normally and visit `/login/visitor`, `/login/business` or `/login/admin`.
See [account setup and limitations](docs/13-accounts.md). The older recording automation can
still use the explicitly enabled, loopback-only `ATHAR_LEGACY_DEMO=1` mode on an isolated
demonstration database; leave this variable unset for the account-based MVP.

## Phase 24 — Athar Digital Passport

Visitors have an account-linked digital community passport at `/passport`, with
Bronze (1–2), Silver (3–5), and Golden (6/6) verified community stamps (verification added in Phase 26). The six pilot
communities are Liwa, Madinat Zayed, Al Sila, Dalma Island, Al Mirfa and Ghayathi.
Visitors can explicitly mark communities explored online or in person, but after Phase 26 these records do not earn passport credit. A validated demo check-in or completed demonstration experience earns a verified stamp.
No purchase or real GPS check is required. Achievement badges reflect account-owned
reservation, recovery, itinerary and unmet-interest records. See
[Digital Passport design and tests](docs/14-digital-passport.md).

## Phase 25 — Athar Today, notifications and announcements

Visitors land on their personalized `/today` dashboard after sign-in. Their account
has an in-app notification inbox at `/notifications` with persistent read state,
current reservation/recovery status alerts, dated experience reminders, achievement
alerts and relevant demo announcements. Authorized administrators can publish
or withdraw time-bounded regional/festival notices at `/admin/announcements`.
The public feed is at `/announcements`. All dates and times use UAE local time.
See [Visitor Companion design and testing](docs/15-visitor-companion.md).


## Phase 26 — Verified Community Passport and Golden Circle

Exploration clicks no longer advance the Passport tier. Visitors request a private,
five-minute, single-use QR reference for a community. A signed-in approved
provider can verify only its own community; a trusted demonstration administrator
can operate a designated checkpoint in any of the six pilot communities.
The database atomically consumes the code and records an account/community-unique
stamp with operator, provider, and time. Validated completed demo reservations
also qualify without duplicate credit. Golden status unlocks a printable personal
Ambassador certificate and three post-Golden Impact Missions grounded in subsequent
activity. See [Verified Passport and Golden Circle](docs/16-verified-passport.md).
