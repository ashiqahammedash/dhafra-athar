# Dhafra Athar | Judges' Review Guide

**Tatweer Hackathon Edition 2 | Track 2: Community**

**Final MVP - 19 December 2026**

## 1. Start here

- [Watch the final working MVP demonstration](https://youtu.be/ikP5fXsSVxU)
- [Installation and project overview](README.md)
- [Full technical documentation](docs/)
- [Automated test suite](tests/)

Milestone 3: Passed.

Final validation on main: 136 automated tests passed in 29.26 seconds.

The submission is a working, database-backed software prototype.
Commercial data, festival schedules and physical check-in scenarios are simulated.

## 2. The problem and our solution

Al Dhafra's seasonal festivals create opportunities for local businesses,
productive families and traditional artisans. However, customer demand may
remain confined to individual festivals or disappear when a provider cannot
fulfill a request.

Dhafra Athar connects festival attendance with subsequent economic opportunities
across communities.

The initial beneficiary community is Madinat Zayed, with a regional pilot
covering six Al Dhafra communities.

Visitors discover experiences, plan journeys, make reservations and stay
connected after leaving the region. Businesses receive requests, manage
capacity, discover unmet demand and explore future opportunities.

The platform goes beyond festival discovery by preserving unfulfilled demand
and connecting it with alternative local providers.

## 3. Working MVP evidence

The final narrated demonstration contains 41 scenes and runs approximately
9 minutes and 50 seconds.

| Demonstration scenes | What to review |
|---|---|
| 1-6 | Regional coordination, festival entry, personal accounts and discovery |
| 7-10 | Successful booking, provider confirmation, redemption and impact receipt |
| 11-22 | Dated journey planning, unavailable provider, proactive recommendation and successful recovery |
| 23-26 | Unfulfilled group request, business analytics and collaborative fulfillment planning |
| 27-31 | Verified community stamps, staff check-in, Golden Circle and impact missions |
| 32-36 | Unmet demand, Reverse Tourism and business-specific opportunities |
| 37-40 | Regional economic impact, AI-assisted recommendations and mobile navigation |
| 41 | Project conclusion |

### Validated demonstration outcomes

| Outcome | Result |
|---|---:|
| Completed experiences | 3 |
| Simulated completed economic value | AED 820 |
| Successfully recovered journey | 1 |
| Unresolved group quote | AED 750 |
| Recorded future customer interests | 4 |
| Indicative future buying interest | AED 900 |
| Verified demo community stamps | 6 of 6 |
| Golden Impact Missions | 3 of 3 |

These outcomes were checked by the automated demonstration workflow.
They are simulated outcomes, not actual revenue, confirmed future sales
or independently verified physical attendance.

The final video uses AI-generated narration.

## 4. System architecture

The application uses Python, Flask, SQLAlchemy, SQLite, HTML, CSS and JavaScript.
QR generation and optional OpenAI integration support the visitor and
business workflows.

```mermaid
flowchart TD
    V["Visitor / Festival QR"] --> WEB["Mobile-friendly Flask application"]
    B["Local business"] --> WEB
    A["Regional administrator"] --> WEB

    WEB --> AUTH["Accounts, authorization and CSRF"]
    AUTH --> EX["Exchange: requests and reservations"]
    AUTH --> REC["Recover: alternative matching"]
    AUTH --> DIS["Discover: interests and opportunities"]
    AUTH --> IMP["Impact: receipts and achievements"]
    AUTH --> COM["Visitor companion and announcements"]

    EX --> DB[("SQLite / SQLAlchemy")]
    REC --> DB
    DIS --> DB
    IMP --> DB
    COM --> DB

    DB --> INT["Athar Intelligence and Action Board"]
    INT --> DASH["Business and regional dashboards"]
    INT --> AI["Optional aggregated AI suggestions"]
```

The core business workflows do not depend on an external AI API.
The optional AI layer provides advisory suggestions; it does not independently
approve reservations or execute commercial decisions.

## 5. Reservation and recovery data flow

```mermaid
flowchart TD
    Q["Festival entry"] --> D["Discover another community"]
    D --> P["Select experience and optional itinerary"]
    P --> R["Account-owned reservation request"]
    R --> C{"Provider can fulfill?"}

    C -->|Yes| F["Provider confirms"]
    C -->|No| M["Match compatible providers"]

    M --> S["Check capacity and schedule feasibility"]
    S --> E{"Eligible alternative?"}
    E -->|Yes| U["Visitor accepts revised time and quote"]
    U --> F
    E -->|No| O["Retain unmet demand"]
    O --> L["Explore collaborative fulfillment proposal"]

    F --> X["Authorized single-use redemption"]
    X --> Y["Completed experience and impact receipt"]
    Y --> Z["Regional impact and passport evidence"]
```

The original customer journey remains associated with its owner through
recovery. Completed economic value is attributed to the resulting completed
experience rather than counting both original and replacement quotes.

Collaborative fulfillment is a planning simulation, not an automatically
confirmed split booking.

## 6. Conceptual data structure

The following diagram summarizes the principal relationships.
The exact implemented schema is available in
[app/models.py](app/models.py).

```mermaid
flowchart LR
    C["Community"] --> F["Festival"]
    C --> B["Business"]
    B --> O["Experience offer"]

    U["Visitor account"] --> R["Reservation journey"]
    O --> R
    F --> R

    R --> T["Optional itinerary"]
    R --> P["Athar Pass"]
    R --> X["Recovery relationship"]
    R --> I["Completed impact"]

    U --> H["Future customer interests"]
    U --> K["Verified community stamps"]
    U --> N["Notification read state"]

    K --> G["Golden Circle achievements"]
```

The persistent database also supports provider approval, demo announcements,
check-in challenges and audit records.

See the [system architecture documentation](docs/04-system-architecture.md)
and [accounts design](docs/13-accounts.md).

## 7. How to run the MVP

Use a fresh clone and a new local demonstration database.

```bash
git clone https://github.com/ashiqahammedash/dhafra-athar.git
cd dhafra-athar
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies and initialize the sample data:

```bash
python -m pip install -r requirements.txt
python seed.py
python seed_recovery_demo.py
```

Use Python 3.14, the documented development version.

### Create an administrator

For Windows PowerShell:

```powershell
Remove-Item Env:ATHAR_LEGACY_DEMO -ErrorAction SilentlyContinue
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
python -m flask --app app:create_app create-admin
```

For Linux or macOS:

```bash
unset ATHAR_LEGACY_DEMO
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python -m flask --app app:create_app create-admin
```

Create unique fictional administrator credentials when prompted.

There are no default administrator credentials.

### Start the application

```bash
python -c "from app import create_app; create_app().run(host='127.0.0.1', port=5000, debug=False)"
```

Open http://127.0.0.1:5000 in a browser.

The core MVP does not require an OpenAI API key.
If desired, configure OPENAI_API_KEY securely in the environment to
enable live AI suggestions.

Use fictional accounts and demonstration data only.

## 8. Hands-on reviewer walkthrough

### Visitor

1. Register at /register/visitor.
2. Sign in and explore /today.
3. Open /festivals and select a festival.
4. Explore local offers through /discover.
5. Use /journey/planner to evaluate dated experiences.
6. Request an experience and review the generated Athar Pass.
7. Review /notifications and /passport.

### Business and administrator

1. Register a business application at /register/business.
2. Select a seeded demonstration provider.
3. Sign in at /login/admin and approve the application.
4. Sign out and sign in at /login/business.
5. Review and respond to the visitor's request through /business/dashboard.
6. Confirm a feasible request, or demonstrate recovery where unavailable.
7. Complete a confirmed experience through the authorized redemption workflow.

Review the Opportunity Lab through /business/opportunity-lab.

Administrators can review the regional intelligence at /intelligence
and regional impact at /insights.

### Verified passport

1. Sign in as a visitor and request a community check-in QR at /passport.
2. Use another browser session to sign in as an authorized provider
   or demonstration administrator.
3. Validate the reference through /business/check-in.
4. Refresh the visitor passport and verify that a stamp appears.
5. Reusing the reference must not generate another stamp.
6. Six verified communities unlock Golden Circle and its printable certificate.

Online exploration alone does not earn verified passport credit.

See [the complete verification procedure](docs/16-verified-passport.md).

## 9. Technical implementation and innovation

The innovation is the integration of regional demand retention,
feasible recovery, evidence-based business recommendations and
verified visitor participation into one connected lifecycle.

| Capability | What makes it useful | Implementation |
|---|---|---|
| Cross-festival Exchange | Transfers customer demand between communities | [Demand service](app/services/demand_service.py), [Reservation service](app/services/reservation_service.py) |
| Smart Recovery | Retains unavailable requests and matches alternatives | [Recovery service](app/services/recovery_service.py), [Transfer service](app/services/recovery_transfer_service.py) |
| Itinerary-aware matching | Avoids offering sessions incompatible with the visitor's declared visit window | [Itinerary service](app/services/itinerary_service.py) |
| Proactive Action Board | Prioritizes requests and demand signals from database evidence | [Action Board service](app/services/action_board_service.py) |
| Opportunity Lab | Explores potential collaboration when individual capacity is insufficient | [Collaboration service](app/services/collaboration_service.py), [Opportunity Lab](app/services/opportunity_lab_service.py) |
| Reverse Tourism | Captures opted-in future buying interest outside the region | [Reverse Tourism service](app/services/reverse_tourism_service.py) |
| Regional economic impact | Separates completed value from potential demand | [Impact service](app/services/impact_service.py), [Impact receipts](app/services/impact_receipt_service.py) |
| Verified Passport | Uses authorized, expiring, single-use challenges instead of self-awarded stamps | [Check-in service](app/services/checkin_service.py), [Passport service](app/services/passport_service.py) |
| Visitor Companion | Connects account-owned journeys, reminders and announcements | [Companion service](app/services/companion_service.py) |
| Optional AI recommendations | Provides advisory business insights from aggregated data | [Smart suggestions service](app/services/smart_suggestions_service.py) |

The itinerary engine uses configured event dates, operating hours,
session times and transfer allowances. It is not a live routing
or GPS system.

The verified passport stores hashed check-in challenges and supports
expiry, authorization, replay rejection and unique community credit.

Golden Circle recognition is based on completion evidence or authorized
demo check-ins. Its three further missions encourage subsequent experience
completion, unmet-demand discovery and Reverse Tourism participation.

No monetary reward or partner benefit is claimed.

## 10. Real-user evidence

Two potential users tested the earlier working prototype before Milestone 3.

| Participant | Feedback | Response |
|---|---|---|
| Potential user whose company operates two outlets in Liwa | Communicate platform value more clearly | Guided visitor journey, clearer explanations and improved impact visibility |
| Potential Liwa festival visitor | Live festival deployment could reveal additional practical needs | Refined regional discovery and visitor experience, with a live pilot proposed |

The final version includes mobile-first navigation, My Journey,
Athar Today, visual regional discovery and clearer economic outcomes.

These changes reflect the project's response to early qualitative feedback.

The two participants tested the earlier prototype. They are not represented
as having independently tested every subsequent feature. Further user
retesting and live festival validation remain necessary.

## 11. Automated validation

Run:

```bash
python -m pytest -q
```

Latest recorded result on main, 19 December 2026:

```text
136 passed in 29.26s
```

| Test file | Review coverage |
|---|---|
| [Reservation lifecycle](tests/test_reservation_lifecycle.py) | Requests, capacity, confirmation, recovery, redemption, impact and business workflows |
| [Itinerary tests](tests/test_itinerary.py) | Dates, session feasibility and schedule-aware recovery |
| [Account tests](tests/test_accounts.py) | Roles, ownership, notifications, announcements, authorized check-ins and Golden achievements |
| [Smart suggestions tests](tests/test_smart_suggestions.py) | Structured AI suggestion behavior |

The test suite grew from 80 passing tests at Milestone 3 to
136 passing tests in the final MVP.

Technical validation is not proof of commercial adoption or
real-world economic effectiveness.

## 12. What is real and what is simulated

| Component | Status |
|---|---|
| Website, forms and application logic | Working software |
| Database persistence and account workflows | Working local implementation |
| Reservation and recovery decisions | Working with demonstration data |
| QR generation, redemption and check-in validation | Working demonstration mechanisms |
| Notifications | Working in-app notifications, not SMS or push delivery |
| AI suggestions | Optional live API integration |
| Festival dates, schedules and travel allowances | Illustrative fixtures |
| Business profiles, offers and commercial transactions | Simulated |
| Economic value and customer interest figures | Simulated |
| Physical presence at community checkpoints | Not independently verified |
| Collaboration between businesses | Planning prototype |
| Real payments and production deployment | Not implemented |
| Local partnership | None claimed |

The demo is not production-ready. Real deployment requires trusted
operator onboarding, production security, approved schedules, consent,
reliable inventory, privacy review and fraud oversight.

## 13. Feasibility and community impact

A practical pilot could be operated by one festival organizer or regional
community coordinator and a small group of participating local businesses.

The coordinator would maintain verified provider information, festival
schedules, public announcements and designated checkpoint operations.

Businesses would manage capacity, confirm reservations and record completed
experiences. Visitors would access the mobile-friendly website through
festival QR codes without installing an application.

The prototype uses open-source software and optional AI.
Pilot cost categories include hosting, backups, secure identity,
operator time, onboarding, support and optional AI usage.

Actual costs must be validated with the pilot operator before deployment.

Suggested evaluation measures:

- Number of customer requests transferred between festivals.
- Unavailable requests successfully recovered.
- Completed experiences and attributed economic value.
- Productive families and artisans participating.
- Repeat community engagement.
- Opted-in future buying interest converted to fulfilled opportunities.

Compare these measures with baseline festival activity before claiming
real economic impact.

## 14. Development evidence and changes since Milestone 3

The project has an incremental Git history reflecting implementation
and testing across multiple development phases.

Key post-Milestone-3 commits:

| Commit | Development |
|---|---|
| a3fb073 | Proactive evidence-driven Action Board |
| 614ffb9 | Itinerary-aware recovery and mobile navigation |
| 2b7c09c | Individual accounts and role-based authentication |
| df7b3f0 | Digital community passport and achievements |
| ee25aa8 | Visitor companion, verified passport and Golden Circle |
| 3ab02f8 | Final MVP documentation |
| 92149ac | Final demonstration and validated outcomes |

The complete [development documentation](docs/) records the project's
progress, design decisions and prototype limitations.

No partnership bonus is claimed.

---

Dhafra Athar - One Region. Connected Communities. Lasting Impact.
