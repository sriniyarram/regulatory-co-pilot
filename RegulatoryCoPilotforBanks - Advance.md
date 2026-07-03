# Regulatory Co‑Pilot for Banks (Agentic Compliance OS)  
### Enterprise‑Grade, Multi‑Tenant, AI‑Driven Compliance Platform  
### Full End‑to‑End Technical Specification (Markdown Document)

---

## 1. Executive summary

The **Regulatory Co‑Pilot for Banks** is a **multi‑tenant SaaS platform** for banks, NBFCs, fintechs, and regulated financial institutions. It automates:

- **Regulation ingestion**
- **Policy and control mapping**
- **Gap analysis and risk scoring**
- **Workflow orchestration and approvals**
- **Audit‑grade reporting and explainable AI**

Primary users:

- **Compliance teams**
- **Risk officers**
- **Internal audit**
- **Product owners**
- **Regulatory reporting teams**

---

## 2. System goals

### 2.1 Business goals

- **Reduce manual effort:** Automate regulatory interpretation and impact analysis.
- **Improve audit readiness:** Maintain immutable, queryable evidence of decisions and changes.
- **Accelerate remediation:** Turn regulatory changes into structured work orders and workflows.
- **Enable explainable AI:** Every AI suggestion is backed by traceable reasoning and source documents.
- **Support multi‑jurisdiction:** Handle different regulators, regions, and products.

### 2.2 Technical goals

- **Multi‑tenant architecture** with strong isolation.
- **High availability and scalability** via Kubernetes.
- **Secure access control** with OIDC + RBAC + policy‑as‑code.
- **Full observability** (metrics, logs, traces).
- **Agentic workflows** with deterministic guardrails and audit trails.

---

## 3. High‑level architecture

### 3.1 Layered architecture

```text
┌──────────────────────────────────────────────────────────────┐
│                        Presentation Layer                     │
│                     (React + TypeScript SPA)                  │
└──────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────┐
│                     API & Orchestration Layer                 │
│                     (FastAPI + LangGraph)                     │
└──────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────┐
│                         Domain Services                       │
│ Regulation | Policy | Control | Gap Engine | Workflow | AI    │
└──────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────┐
│                         Data Layer                            │
│ PostgreSQL | Vector DB (Qdrant/pgvector) | Object Storage     │
└──────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────┐
│                     Cross‑Cutting Concerns                    │
│ Auth (OIDC) | RBAC | OPA | Audit | Monitoring | Alerts        │
└──────────────────────────────────────────────────────────────┘
```

### 3.2 Main components

- **Frontend (React SPA)**
- **Backend API (FastAPI)**
- **AI orchestration (LangChain + LangGraph)**
- **Domain services:**
  - **Regulation service**
  - **Policy service**
  - **Control service**
  - **Gap analysis engine**
  - **Workflow and approvals engine**
  - **AI assistant service**
  - **Reporting and analytics**
- **Data stores:**
  - **PostgreSQL** (relational)
  - **Vector DB** (embeddings)
  - **Object storage** (documents)
- **Cross‑cutting:**
  - **Auth & RBAC**
  - **Policy‑as‑code (OPA)**
  - **Audit & logging**
  - **Monitoring & alerts**

---

## 4. Multi‑tenant architecture

### 4.1 Tenant isolation model

- **Option A (recommended):** Single PostgreSQL instance with `tenant_id` on all rows.
- **Option B:** Separate database per tenant for high‑end banks.

### 4.2 Tenant configuration

Each tenant has:

- **Branding:** Logo, colors.
- **Jurisdictions:** List of regulators and regions.
- **Products:** Retail, SME, corporate, etc.
- **Risk models:** Custom scoring parameters.
- **Integrations:** Core banking, GRC, ticketing, data lakes.

---

## 5. Technology stack

### 5.1 Frontend

- **Framework:** React 18
- **Language:** TypeScript
- **Bundler:** Vite
- **Styling:** Tailwind CSS
- **Data fetching:** React Query
- **State management:** Zustand
- **Routing:** React Router

### 5.2 Backend

- **Framework:** FastAPI (Python 3.11+)
- **ORM:** SQLAlchemy + Alembic
- **Task queue:** Celery + Redis
- **AI orchestration:** LangChain + LangGraph
- **Vector DB:** Qdrant or PostgreSQL with pgvector
- **Policy engine:** Open Policy Agent (OPA)
- **Auth:** OIDC (Azure AD / Okta)

### 5.3 Infrastructure

- **Containers:** Docker
- **Orchestration:** Kubernetes (AKS/EKS)
- **IaC:** Terraform
- **Monitoring:** Prometheus + Grafana
- **Tracing:** OpenTelemetry
- **Secrets:** Cloud secrets manager (Key Vault / Secrets Manager)

---

## 6. Domain model (database schema)

### 6.1 Tenants

```sql
CREATE TABLE tenants (
  id UUID PRIMARY KEY,
  name TEXT NOT NULL,
  region TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL
);
```

### 6.2 Users

```sql
CREATE TABLE users (
  id UUID PRIMARY KEY,
  tenant_id UUID REFERENCES tenants(id),
  email TEXT NOT NULL,
  display_name TEXT NOT NULL,
  role TEXT NOT NULL, -- 'ComplianceAdmin', 'Analyst', etc.
  created_at TIMESTAMP NOT NULL
);
```

### 6.3 Regulations

```sql
CREATE TABLE regulations (
  id UUID PRIMARY KEY,
  tenant_id UUID REFERENCES tenants(id),
  title TEXT NOT NULL,
  regulator TEXT NOT NULL,
  jurisdiction TEXT NOT NULL,
  effective_date DATE,
  status TEXT NOT NULL, -- 'draft', 'active', 'superseded'
  created_at TIMESTAMP NOT NULL
);
```

### 6.4 Regulation clauses

```sql
CREATE TABLE regulation_clauses (
  id UUID PRIMARY KEY,
  regulation_id UUID REFERENCES regulations(id),
  clause_ref TEXT,
  text TEXT NOT NULL,
  embedding_vector VECTOR, -- pgvector or external ref
  created_at TIMESTAMP NOT NULL
);
```

### 6.5 Policies

```sql
CREATE TABLE policies (
  id UUID PRIMARY KEY,
  tenant_id UUID REFERENCES tenants(id),
  title TEXT NOT NULL,
  owner_user_id UUID REFERENCES users(id),
  version TEXT NOT NULL,
  status TEXT NOT NULL, -- 'draft', 'active', 'retired'
  created_at TIMESTAMP NOT NULL
);
```

### 6.6 Policy clauses

```sql
CREATE TABLE policy_clauses (
  id UUID PRIMARY KEY,
  policy_id UUID REFERENCES policies(id),
  clause_ref TEXT,
  text TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL
);
```

### 6.7 Controls

```sql
CREATE TABLE controls (
  id UUID PRIMARY KEY,
  tenant_id UUID REFERENCES tenants(id),
  name TEXT NOT NULL,
  type TEXT NOT NULL, -- 'system', 'manual', 'monitoring'
  owner_user_id UUID REFERENCES users(id),
  system_ref TEXT,
  created_at TIMESTAMP NOT NULL
);
```

### 6.8 Control links (mapping)

```sql
CREATE TABLE control_links (
  id UUID PRIMARY KEY,
  tenant_id UUID REFERENCES tenants(id),
  regulation_clause_id UUID REFERENCES regulation_clauses(id),
  policy_clause_id UUID REFERENCES policy_clauses(id),
  control_id UUID REFERENCES controls(id),
  confidence NUMERIC,
  created_at TIMESTAMP NOT NULL
);
```

### 6.9 Gap findings

```sql
CREATE TABLE gap_findings (
  id UUID PRIMARY KEY,
  tenant_id UUID REFERENCES tenants(id),
  regulation_clause_id UUID REFERENCES regulation_clauses(id),
  severity TEXT, -- 'low', 'medium', 'high', 'critical'
  status TEXT,   -- 'open', 'in_progress', 'resolved'
  risk_score NUMERIC,
  created_at TIMESTAMP NOT NULL
);
```

### 6.10 Work orders

```sql
CREATE TABLE work_orders (
  id UUID PRIMARY KEY,
  tenant_id UUID REFERENCES tenants(id),
  title TEXT NOT NULL,
  source_type TEXT, -- 'regulation', 'gap', 'audit'
  source_id UUID,
  risk_score NUMERIC,
  status TEXT, -- 'open', 'in_progress', 'awaiting_approval', 'completed'
  owner_user_id UUID REFERENCES users(id),
  due_date DATE,
  created_at TIMESTAMP NOT NULL
);
```

### 6.11 Tasks

```sql
CREATE TABLE tasks (
  id UUID PRIMARY KEY,
  work_order_id UUID REFERENCES work_orders(id),
  assignee_user_id UUID REFERENCES users(id),
  title TEXT NOT NULL,
  status TEXT NOT NULL,
  due_date DATE,
  created_at TIMESTAMP NOT NULL
);
```

### 6.12 Audit events

```sql
CREATE TABLE audit_events (
  id UUID PRIMARY KEY,
  tenant_id UUID REFERENCES tenants(id),
  actor_id UUID,
  actor_type TEXT, -- 'user', 'agent', 'system'
  entity_type TEXT,
  entity_id UUID,
  action TEXT,
  payload JSONB,
  created_at TIMESTAMP NOT NULL
);
```

---

## 7. Sample data (for demo and presentation)

### 7.1 Example regulation

```json
{
  "id": "reg-CDD-2026",
  "tenant_id": "tenant-bank-1",
  "title": "Customer Due Diligence Requirements for Banks",
  "regulator": "RBI",
  "jurisdiction": "India",
  "effective_date": "2026-01-01",
  "status": "active",
  "created_at": "2026-07-03T10:00:00Z"
}
```

### 7.2 Example regulation clause

```json
{
  "id": "clause-4-1",
  "regulation_id": "reg-CDD-2026",
  "clause_ref": "4.1",
  "text": "Banks shall perform enhanced due diligence for high-risk customers, including politically exposed persons (PEPs), with periodic review not exceeding 12 months.",
  "created_at": "2026-07-03T10:00:00Z"
}
```

### 7.3 Example policy clause

```json
{
  "id": "policy-aml-pep-01",
  "policy_id": "policy-aml-2025",
  "clause_ref": "PEP-01",
  "text": "For PEP customers, KYC review shall be conducted every 24 months, with additional checks for source of funds.",
  "created_at": "2025-11-01T09:00:00Z"
}
```

### 7.4 Example control

```json
{
  "id": "control-pep-review-job",
  "tenant_id": "tenant-bank-1",
  "name": "PEP KYC Review Batch Job",
  "type": "system",
  "owner_user_id": "user-risk-ops-1",
  "system_ref": "core-banking-job-PEP-KYC-REVIEW",
  "created_at": "2025-12-10T08:00:00Z"
}
```

### 7.5 Example mapping (control link)

```json
{
  "id": "link-pep-4-1",
  "tenant_id": "tenant-bank-1",
  "regulation_clause_id": "clause-4-1",
  "policy_clause_id": "policy-aml-pep-01",
  "control_id": "control-pep-review-job",
  "confidence": 0.87,
  "created_at": "2026-07-03T11:00:00Z"
}
```

### 7.6 Example gap finding

```json
{
  "id": "gap-pep-review-frequency",
  "tenant_id": "tenant-bank-1",
  "regulation_clause_id": "clause-4-1",
  "severity": "high",
  "status": "open",
  "risk_score": 8.5,
  "created_at": "2026-07-03T11:30:00Z"
}
```

### 7.7 Example work order

```json
{
  "id": "wo-pep-review-change",
  "tenant_id": "tenant-bank-1",
  "title": "Align PEP KYC review frequency with RBI CDD requirements",
  "source_type": "gap",
  "source_id": "gap-pep-review-frequency",
  "risk_score": 8.5,
  "status": "open",
  "owner_user_id": "user-compliance-head-1",
  "due_date": "2026-08-15",
  "created_at": "2026-07-03T11:35:00Z"
}
```

---

## 8. AI agent workflows

### 8.1 Agents

- **Regulation ingestion agent:** Extracts text and clauses from PDFs/Docs and stores them.
- **Obligation extraction agent:** Identifies obligations and tags them (e.g., review frequency).
- **Mapping agent:** Suggests links between regulation clauses, policy clauses, and controls.
- **Gap analysis agent:** Compares obligations vs policies/controls and creates gap findings.
- **Work‑order agent:** Creates work orders and tasks from gaps or regulatory changes.
- **Assistant agent:** Answers user questions with references to clauses, policies, and controls.
- **Audit agent:** Logs all agent actions into `audit_events`.

### 8.2 End‑to‑end flow

1. **Upload regulation PDF**  
   - Regulation ingestion agent extracts text and segments clauses.
2. **Obligation extraction**  
   - Obligations (e.g., “PEP review ≤ 12 months”) are identified and stored.
3. **Mapping**  
   - Mapping agent finds nearest policy clauses and controls using embeddings and rules.
4. **Gap detection**  
   - Gap analysis agent compares regulation obligations vs policy/control parameters.
5. **Work‑order creation**  
   - Work‑order agent creates work orders and initial tasks for relevant owners.
6. **Explanation**  
   - Assistant agent explains “why” a gap exists and how it was scored.
7. **Audit logging**  
   - Audit agent records all steps for regulator‑grade evidence.

---

## 9. API design (FastAPI)

### 9.1 Example endpoints

- **Regulations:**
  - `GET /api/regulations`
  - `POST /api/regulations`
  - `GET /api/regulations/{id}`
- **Regulation clauses:**
  - `GET /api/regulations/{id}/clauses`
  - `POST /api/regulations/{id}/clauses`
- **Policies & controls:**
  - `GET /api/policies`
  - `POST /api/policies`
  - `GET /api/controls`
  - `POST /api/controls`
- **Gap analysis:**
  - `POST /api/gap-analysis/run`
  - `GET /api/gap-analysis/{id}`
- **Work orders & tasks:**
  - `GET /api/work-orders`
  - `POST /api/work-orders`
  - `PATCH /api/work-orders/{id}`
  - `GET /api/tasks`
- **AI assistant:**
  - `POST /api/assistant/query`
- **Audit:**
  - `GET /api/audit/events`
  - `GET /api/audit/entities/{entity_type}/{entity_id}`

### 9.2 API principles

- **RESTful JSON APIs**
- **Pagination and filtering** for list endpoints
- **Idempotent updates** for PATCH/PUT
- **Consistent error model** with error codes and trace IDs

---

## 10. Frontend UX (React)

### 10.1 Key screens

- **Tenant dashboard**
  - **Widgets:** new regulations, open gaps, work orders, upcoming deadlines.
- **Regulation explorer**
  - **Features:** search, filter, clause view, AI summary, impact tags.
- **Policy & control registry**
  - **Features:** list, detail, mappings, version history.
- **Gap analysis view**
  - **Features:** list of gaps, risk scores, suggested actions.
- **Work‑order board**
  - **Features:** Kanban view by status, assignee filters.
- **AI assistant panel**
  - **Features:** chat, “show sources”, “create work order from answer”.
- **Audit explorer**
  - **Features:** timeline, filters by actor, entity, action.

### 10.2 UX principles

- **Explainability first:** Always show “why” behind AI suggestions.
- **Traceability:** One click from any decision to its underlying documents.
- **Role‑aware UI:** Hide actions not permitted by RBAC/OPA.
- **Tenant branding:** Logo and colors per bank.

---

## 11. Non‑functional requirements

### 11.1 Performance

- **Dashboard load:** < 2 seconds under normal load.
- **API latency:** p95 < 500 ms for non‑AI endpoints.

### 11.2 Availability

- **MVP target:** ≥ 99.5% uptime.
- **Enterprise target:** ≥ 99.9% uptime.

### 11.3 Security

- **Authentication:** OIDC (Azure AD / Okta).
- **Authorization:** RBAC + OPA policies.
- **Encryption:** TLS in transit, AES‑256 at rest.
- **Data residency:** Configurable per tenant/region.

### 11.4 Observability

- **Metrics:** per tenant, per service, per agent.
- **Logs:** structured JSON logs.
- **Traces:** OpenTelemetry spans for key workflows.

---

## 12. Development roadmap

### Phase 1 — Foundation (6 weeks)

- **Backend:** FastAPI skeleton, PostgreSQL schema, auth, basic CRUD for tenants, users, regulations.
- **Frontend:** React app shell, auth integration, basic dashboard.

### Phase 2 — Ingestion & registry (8 weeks)

- **Document ingestion:** upload, parsing, clause storage.
- **Policy & control registry:** UI + APIs.

### Phase 3 — AI & gap engine (10 weeks)

- **Vector DB integration.**
- **Retriever + obligation extraction + mapping agents.**
- **Gap analysis engine + UI.**

### Phase 4 — Workflow & audit (8 weeks)

- **Work orders, tasks, approvals.**
- **Audit event model + explorer UI.**

### Phase 5 — Hardening & governance (ongoing)

- **OPA integration, CI/CD, monitoring, security scans.**
- **Performance tuning and multi‑tenant scaling.**

---

## 13. Deliverables for presentation

- **Architecture diagram**
- **Data model diagram**
- **Sample data JSON (as above)**
- **End‑to‑end workflow diagram**
- **Screen mockups**
- **AI agent flowchart**
- **Roadmap timeline**

---

**End of Markdown document**