
# 04 — Technical System Architecture

## Project: Dhafra Athar (أثر)

**Version:** 1.0  
**Date:** 8 December 2026  
**Track:** Community – From Visitors to Opportunity  
**Status:** Proposed Technical Architecture

---

## 1. Architecture Overview

Dhafra Athar follows a modular monolithic web application architecture designed to support rapid development, independent deployment, maintainability and future scalability.

The application connects festival visitors, local businesses and festival organizers through a centralized platform.

The core technical component is the Festival Economic Handover Engine, responsible for transferring customer demand between festivals and measuring cross-community economic engagement.

---

## 2. Architecture Objectives

- Deliver a working MVP within the hackathon timeline.
- Maintain a simple and modular application structure.
- Support mobile and desktop browsers.
- Enable persistent storage of customer demand.
- Maintain traceability between originating and receiving festivals.
- Prevent duplicate pass redemption.
- Distinguish potential economic value from verified transactions.
- Protect visitor information.
- Enable future expansion across Al Dhafra.

---

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| UI Framework | Bootstrap |
| Backend | Python Flask |
| Template Engine | Jinja2 |
| Database | SQLite |
| ORM | SQLAlchemy |
| QR Code Generation | Python qrcode |
| Data Visualization | Chart.js |
| Testing | Pytest |
| Development Environment | Visual Studio Code |
| Version Control | GitHub |
| Deployment | To be finalized |

The initial application will use rule-based processing instead of complex AI models.

---

## 4. High-Level System Architecture

```mermaid
flowchart TD
    V[Festival Visitors] --> UI[Web Application]
    B[Local Businesses] --> UI
    O[Festival Organizers] --> UI

    UI --> FL[Flask Application]

    FL --> EX[Athar Explore]
    FL --> PR[Athar Preview]
    FL --> PA[Athar Pass]
    FL --> DE[Athar Exchange]
    FL --> BU[Athar Business]
    FL --> IN[Athar Insights]

    DE --> ME[Demand Matching]
    DE --> AT[Economic Attribution]

    EX --> DB[(SQLite Database)]
    PR --> DB
    PA --> DB
    DE --> DB
    BU --> DB
    IN --> DB
```

---

## 5. Application Layers

### 5.1 Presentation Layer

Responsible for user interaction through responsive web interfaces.

Components:

- Festival discovery page.
- Festival preview page.
- Product and experience listings.
- Visitor demand registration form.
- Digital Athar Pass.
- Business dashboard.
- Economic impact dashboard.

### 5.2 Application Layer

Implemented using Python Flask.

Responsibilities:

- HTTP request handling.
- Input validation.
- Session management.
- User authentication.
- Authorization.
- Application routing.
- Error handling.

### 5.3 Business Logic Layer

Responsible for processing the functional requirements.

Components:

- Festival Service.
- Business Service.
- Offer Service.
- Demand Transfer Engine.
- Athar Pass Service.
- Redemption Service.
- Economic Attribution Engine.
- Analytics Service.

### 5.4 Data Access Layer

SQLAlchemy provides structured interaction between the application and the database.

Responsibilities:

- Database queries.
- Relationship management.
- Transaction handling.
- Data integrity.
- Persistent storage.

### 5.5 Database Layer

SQLite will be used for the initial MVP.

A future production deployment may migrate to PostgreSQL if concurrent usage and operational requirements increase.

---

## 6. Database Design

### 6.1 Communities

Stores Al Dhafra community information.

| Field | Type |
|---|---|
| id | Integer, Primary Key |
| name | String |
| description | Text |
| active | Boolean |

### 6.2 Festivals

Stores festival information.

| Field | Type |
|---|---|
| id | Integer, Primary Key |
| community_id | Foreign Key |
| name | String |
| description | Text |
| start_date | Date |
| end_date | Date |
| status | String |
| is_demo | Boolean |

### 6.3 Users

Stores authenticated user accounts.

| Field | Type |
|---|---|
| id | Integer, Primary Key |
| display_name | String |
| email | String, Unique |
| password_hash | String |
| role | String |
| created_at | DateTime |

Supported roles:

- Visitor
- Business
- Administrator

### 6.4 Businesses

Stores participating local businesses.

| Field | Type |
|---|---|
| id | Integer, Primary Key |
| owner_id | Foreign Key |
| community_id | Foreign Key |
| name | String |
| category | String |
| description | Text |
| active | Boolean |
| is_demo | Boolean |

### 6.5 Offers

Stores products, workshops and experiences.

| Field | Type |
|---|---|
| id | Integer, Primary Key |
| business_id | Foreign Key |
| festival_id | Foreign Key |
| title | String |
| description | Text |
| category | String |
| price_fils | Integer |
| total_capacity | Integer |
| reserved_capacity | Integer |
| active | Boolean |
| is_demo | Boolean |

Monetary values will be stored as integer fils to avoid floating-point rounding errors.

### 6.6 Demand Requests

Stores cross-festival customer demand.

| Field | Type |
|---|---|
| id | Integer, Primary Key |
| visitor_id | Foreign Key |
| source_festival_id | Foreign Key |
| destination_festival_id | Foreign Key |
| offer_id | Foreign Key |
| quantity | Integer |
| quoted_price_fils | Integer |
| preferred_date | Date |
| status | String |
| consent_given | Boolean |
| is_demo | Boolean |
| created_at | DateTime |

### 6.7 Athar Passes

Stores unique visitor passes.

| Field | Type |
|---|---|
| id | Integer, Primary Key |
| demand_request_id | Foreign Key, Unique |
| pass_token | String, Unique |
| status | String |
| issued_at | DateTime |
| expires_at | DateTime |
| redeemed_at | DateTime |

Pass tokens will be generated using cryptographically secure random values.

### 6.8 Transactions

Stores recorded commercial outcomes.

| Field | Type |
|---|---|
| id | Integer, Primary Key |
| pass_id | Foreign Key, Unique |
| business_id | Foreign Key |
| amount_fils | Integer |
| verification_status | String |
| is_demo | Boolean |
| completed_at | DateTime |

The prototype will not process real payments.

---

## 7. Entity Relationship Diagram

```mermaid
erDiagram
    COMMUNITIES ||--o{ FESTIVALS : hosts
    COMMUNITIES ||--o{ BUSINESSES : contains
    USERS ||--o{ BUSINESSES : manages
    USERS ||--o{ DEMAND_REQUESTS : submits
    BUSINESSES ||--o{ OFFERS : provides
    FESTIVALS ||--o{ OFFERS : features
    FESTIVALS ||--o{ DEMAND_REQUESTS : originates
    FESTIVALS ||--o{ DEMAND_REQUESTS : receives
    OFFERS ||--o{ DEMAND_REQUESTS : attracts
    DEMAND_REQUESTS ||--o| ATHAR_PASSES : generates
    ATHAR_PASSES ||--o| TRANSACTIONS : records
    BUSINESSES ||--o{ TRANSACTIONS : receives
```

---

## 8. Demand Transfer Engine

The Demand Transfer Engine processes visitor demand and transfers it to the relevant receiving business.

### Processing Logic

1. Receive visitor demand.
2. Validate consent and required fields.
3. Validate source and destination festivals.
4. Validate selected offer.
5. Confirm that the offer belongs to the destination festival.
6. Validate quantity and price.
7. Store the demand request.
8. Associate the request with the originating festival.
9. Generate a unique Athar Pass.
10. Update the receiving business dashboard.
11. Update cross-festival analytics.

Submitting a request does not guarantee availability.

Capacity is reserved only when the business confirms the request.

### Proposed Algorithm

```text
FUNCTION transfer_demand(request):

    VALIDATE request

    FIND selected_offer

    IF offer is inactive:
        RETURN error

    IF source_festival equals destination_festival:
        RETURN error

    IF offer does not belong to destination_festival:
        RETURN error

    IF requested_quantity is invalid:
        RETURN error

    CALCULATE potential_value

    BEGIN database_transaction

        CREATE demand_record

        GENERATE unique_pass_token

        CREATE athar_pass

    COMMIT database_transaction

    RETURN demand_reference_and_pass
```

The initial implementation will prioritize direct offer selection.

Automated multi-business matching will be considered after the working core is completed.

---

## 9. Application Workflow

```mermaid
sequenceDiagram
    participant V as Visitor
    participant A as Flask Application
    participant D as Database
    participant B as Business
    participant I as Impact Dashboard

    V->>A: Discover upcoming festival
    A->>D: Retrieve available offers
    D-->>A: Return offers
    A-->>V: Display festival preview

    V->>A: Submit demand request
    A->>D: Validate and store request
    A->>D: Create Athar Pass
    A-->>V: Display digital pass

    B->>A: View incoming demand
    A->>D: Retrieve business requests
    D-->>B: Display customer demand

    B->>A: Confirm reservation
    A->>D: Validate and reserve capacity

    B->>A: Redeem confirmed pass
    A->>D: Record redemption and outcome

    I->>D: Retrieve aggregated metrics
    D-->>I: Cross-festival economic results
```

---

## 10. Proposed Application Routes

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Homepage |
| GET | /festivals | Festival listing |
| GET | /festivals/{id} | Festival details |
| GET | /offers/{id} | Offer details |
| POST | /demand | Submit demand |
| GET | /pass/{token} | View authorized Athar Pass |
| GET | /business/dashboard | Business dashboard |
| POST | /demand/{id}/confirm | Confirm reservation |
| POST | /demand/{id}/cancel | Cancel reservation |
| POST | /pass/{token}/redeem | Redeem pass |
| GET | /insights | Aggregated impact dashboard |
| GET | /health | Application health check |

Business and administrative operations will require appropriate authorization.

---

## 11. Economic Attribution

Every valid cross-festival demand record contains:

- Originating festival.
- Receiving festival.
- Receiving community.
- Participating business.
- Selected offer.
- Requested quantity.
- Quoted price.
- Reservation status.
- Redemption status.

### Potential Commercial Value

Potential Value =
Sum of active request quantities multiplied by quoted prices.

### Verified Commercial Value

Verified Value =
Sum of completed transactions with verified outcomes.

Potential commercial value must not be represented as actual revenue.

Referral attribution identifies the recorded origin of engagement but does not establish economic additionality.

---

## 12. Security Architecture

The application will follow basic secure development principles.

### Authentication and Authorization

- Password hashing.
- Session-based authentication.
- Role-based access control.
- Business-level access restrictions.
- Protected administrative operations.

### Application Security

- Server-side input validation.
- CSRF protection.
- Parameterized database operations through SQLAlchemy.
- Secure configuration through environment variables.
- Production debug mode disabled.
- HTTPS for public deployment.

### Pass Security

- Cryptographically secure pass tokens.
- Unique pass identifiers.
- Expiration validation.
- Single-use redemption.
- Authorized business confirmation.
- Atomic capacity and redemption updates.

### Data Privacy

- Minimum necessary personal information.
- Explicit visitor consent.
- Anonymized research evidence.
- Aggregated public impact reporting.
- No passwords, personal data or secrets committed to GitHub.

---

## 13. Proposed Repository Structure

```text
dhafra-athar/
│
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── requirements.txt
├── config.py
├── run.py
│
├── docs/
│   ├── 01-problem-analysis.md
│   ├── 02-competitor-analysis.md
│   ├── 03-solution-design.md
│   └── 04-system-architecture.md
│
├── app/
│   ├── __init__.py
│   ├── models.py
│   ├── routes.py
│   │
│   ├── services/
│   │   ├── demand_service.py
│   │   ├── pass_service.py
│   │   └── analytics_service.py
│   │
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── festivals.html
│   │   ├── offers.html
│   │   ├── pass.html
│   │   ├── business_dashboard.html
│   │   └── insights.html
│   │
│   └── static/
│       ├── css/
│       ├── js/
│       └── images/
│
├── instance/
├── tests/
└── evidence/
```

The instance directory and local database files will be excluded from version control.

---

## 14. Testing Strategy

| Test ID | Test Scenario | Expected Result |
|---|---|---|
| TC-01 | Application starts | Homepage loads |
| TC-02 | View festival list | Available festivals displayed |
| TC-03 | Submit valid demand | Request stored successfully |
| TC-04 | Submit invalid quantity | Request rejected |
| TC-05 | Submit mismatched festival and offer | Request rejected |
| TC-06 | Generate Athar Pass | Unique token created |
| TC-07 | View business dashboard | Authorized requests displayed |
| TC-08 | Confirm within capacity | Capacity reserved |
| TC-09 | Confirm beyond capacity | Request rejected |
| TC-10 | Redeem confirmed pass | Redemption recorded |
| TC-11 | Redeem same pass again | Duplicate redemption blocked |
| TC-12 | Access another business's data | Access denied |
| TC-13 | Restart application | Data remains available |
| TC-14 | Review impact dashboard | Metrics reflect stored records |
| TC-15 | Review demonstration records | Simulated results clearly identified |

---

## 15. Development Phases

### Phase 1 — Foundation

- Initialize Flask project.
- Configure development environment.
- Initialize SQLite database.
- Create database models.
- Insert sample festivals and businesses.

### Phase 2 — Visitor Interface

- Develop homepage.
- Develop festival discovery.
- Develop festival previews.
- Develop offer selection.

### Phase 3 — Core Innovation

- Implement demand capture.
- Implement demand transfer.
- Generate Athar Pass.
- Implement business dashboard.

### Phase 4 — Commercial Workflow

- Implement reservation confirmation.
- Implement capacity management.
- Implement redemption.
- Record sample transactions.

### Phase 5 — Analytics and Validation

- Implement impact dashboard.
- Conduct functional testing.
- Collect feedback from potential users.
- Document limitations and improvements.

---

## 16. Deployment Strategy

The initial application will run locally during development.

A publicly accessible demonstration may be deployed after core functionality and security checks are completed.

Deployment requirements:

- Python runtime.
- WSGI application server.
- Secure environment configuration.
- Persistent database storage.
- HTTPS.
- Database backup capability.

Hosting selection will depend on availability and cost.

---

## 17. MVP Constraints

The initial MVP will use:

- Two connected festival scenarios.
- A limited number of sample local businesses.
- Sample offers and experiences.
- Rule-based demand processing.
- Basic authentication and authorization.
- Simulated commercial transactions.
- Real user feedback where available.

The following are outside the initial scope:

- Real payment processing.
- Official government integrations.
- Production-scale infrastructure.
- Advanced AI models.
- Native mobile applications.

---

## 18. Architecture Status

- [x] Technology stack selected
- [x] High-level architecture designed
- [x] Initial database schema designed
- [x] Demand transfer workflow designed
- [x] Security requirements defined
- [x] Testing strategy defined
- [ ] Application initialized
- [ ] Database implemented
- [ ] Core services implemented
- [ ] Prototype tested
- [ ] Deployment completed

---

**Dhafra Athar — Every Visit Leaves a Lasting Impact.**


---

# Proposed AI-Assisted Architecture

Updated: 8 December 2026

## 1. Architectural Approach

The existing Flask application and SQLAlchemy
database will be retained.

A lightweight agent orchestration layer will
coordinate economic intelligence services.

The architecture will use a hybrid approach
combining deterministic business rules,
statistical analytics, optimization algorithms
and LLM-assisted reasoning.

## 2. Architecture Diagram

```mermaid
flowchart TD
    V[Visitor Portal] --> F[Flask Application]
    B[Business Portal] --> F
    I[Intelligence Portal] --> F

    F --> A[Athar Intelligence Agent]

    A --> E[Exchange Service]
    A --> R[Recovery Service]
    A --> D[Discovery Service]
    A --> M[Impact Service]

    A --> L[LLM Reasoning Layer]

    E --> DB[(SQLite Database)]
    R --> DB
    D --> DB
    M --> DB

    A --> H[Human Approval]
    H --> S[Validated Action Service]
    S --> DB
```

## 3. Proposed Intelligence Layer

The agent controller will:

- Receive economic events and analysis requests.
- Select appropriate analytical tools.
- Retrieve relevant structured information.
- Generate recommendations.
- Validate recommendation constraints.
- Request human approval when necessary.
- Record recommendation outcomes.

## 4. Proposed Services

| Service | Responsibility |
|---|---|
| Demand Service | Capture and transfer customer demand |
| Pass Service | Manage Athar Pass lifecycle |
| Business Service | Aggregate business demand and capacity |
| Reservation Service | Validate and manage reservations |
| Recovery Service | Identify alternative fulfillment |
| Discovery Service | Analyze emerging opportunities |
| Impact Service | Calculate economic indicators |
| Agent Service | Coordinate analytical tools and AI reasoning |

## 5. Proposed Database Extensions

Existing database entities will be retained.

Additional entities may include:

- Unmet demand records.
- Recovery recommendations.
- Collaborative fulfillment allocations.
- Agent recommendations.
- Human approval records.
- Economic lifecycle events.
- User accounts and audit records.

The final database design will be limited to
the requirements of the working MVP.

## 6. AI Integration

The proposed LLM integration will use structured
inputs and validated outputs.

The LLM will support:

- Semantic opportunity interpretation.
- Recommendation generation.
- Explanation of analytical findings.
- Prioritization of potential actions.

The LLM will not be the authoritative source
for financial calculations, available capacity,
reservation status or transaction records.

These operations will be controlled by
deterministic application services.

## 7. Security Architecture

- Authentication and role-based authorization.
- CSRF protection.
- Server-side input validation.
- Environment-based API secret management.
- Validated agent tool execution.
- Human approval for commercial actions.
- Recommendation and action audit logging.
- Minimal disclosure of customer information.

Agent tools will not receive unrestricted
database or operating system access.

## 8. Deployment Strategy

The hackathon prototype will initially operate
in a controlled demonstration environment.

Production deployment, scalability and external
integrations require additional validation.

## 9. Implementation Status

The Flask foundation, database, visitor portal,
demand transfer and business dashboard are
implemented in v0.3.1.

The intelligence architecture described in this
section is proposed for subsequent development.
