import json
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .auth import create_access_token, get_current_user, get_password_hash, verify_password
from .database import engine, get_db, init_db
from .models import AuditLog, Control, ControlMapping, GapFinding, Policy, Regulation, Tenant, User, WorkOrder
from .schemas import (
    AssistantQueryRequest,
    AssistantResponse,
    AuditLogOut,
    AuditReportResponse,
    ControlCreate,
    ControlMappingCreate,
    ControlMappingOut,
    ControlOut,
    GapAnalysisResponse,
    GapFindingOut,
    PolicyCreate,
    PolicyOut,
    RegulationCreate,
    RegulationOut,
    TenantCreate,
    TenantOut,
    Token,
    UserCreate,
    UserOut,
    WorkOrderCreate,
    WorkOrderOut,
)

init_db()

app = FastAPI(title="Regulatory Co-Pilot API", version="1.0.0")


def serialize_jurisdictions(jurisdictions):
    if not jurisdictions:
        return None
    if isinstance(jurisdictions, str):
        try:
            parsed = json.loads(jurisdictions)
            return parsed if isinstance(parsed, list) else [parsed]
        except json.JSONDecodeError:
            return [item.strip() for item in jurisdictions.split(",") if item.strip()]
    return list(jurisdictions)


def store_jurisdictions(jurisdictions):
    if not jurisdictions:
        return None
    if isinstance(jurisdictions, str):
        return jurisdictions
    return json.dumps(list(jurisdictions))

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def seed_data():
    db = Session(bind=engine)
    try:
        if db.query(User).count() == 0:
            tenant = Tenant(name="Contoso Bank", region="EMEA", jurisdictions=store_jurisdictions(["UAE", "UK"]))
            db.add(tenant)
            db.commit()
            db.refresh(tenant)

            admin = User(email="admin@bank.com", full_name="Compliance Admin", hashed_password=get_password_hash("AdminPass123!"), role="admin", tenant_id=tenant.id)
            analyst = User(email="analyst@bank.com", full_name="Risk Analyst", hashed_password=get_password_hash("AnalystPass123!"), role="analyst", tenant_id=tenant.id)
            db.add_all([admin, analyst])
            db.commit()
            db.refresh(admin)
            db.refresh(analyst)

            regulations = [
                Regulation(title="EU Capital Monitoring Directive", issuer="EBA", jurisdiction="EU", summary="Requires evidence of control ownership and remediation", owner_id=admin.id, tenant_id=tenant.id),
                Regulation(title="Consumer Data Handling Standard", issuer="ICO", jurisdiction="UK", summary="Requires traceable consent and retention workflows", owner_id=admin.id, tenant_id=tenant.id),
            ]
            db.add_all(regulations)
            db.commit()

            policy = Policy(title="AML Control Policy", version="v3", status="active", tenant_id=tenant.id)
            control = Control(name="PEP Screening Control", type="system", system_ref="pep-screen-01", tenant_id=tenant.id)
            db.add_all([policy, control])
            db.commit()
            db.refresh(policy)
            db.refresh(control)
            db.add(ControlMapping(policy_id=policy.id, control_id=control.id, confidence="0.91", notes="Maps AML policy to screening control"))
            db.commit()

            work_orders = [
                WorkOrder(title="Map ownership evidence", description="Create evidence trail for capital controls", priority="high", status="open", owner_id=admin.id),
                WorkOrder(title="Review retention workflow", description="Link retention policy to control updates", priority="medium", status="in_progress", owner_id=admin.id),
            ]
            db.add_all(work_orders)
            db.commit()

            db.add_all([
                GapFinding(title="Missing ownership evidence", severity="high", status="open", description="Capital controls lack auditable ownership evidence", regulation_id=regulations[0].id, work_order_id=work_orders[0].id),
                GapFinding(title="Consent retention gap", severity="medium", status="open", description="Consent lifecycle workflow is not fully mapped to retention controls", regulation_id=regulations[1].id),
                AuditLog(action="seeded_demo_data", entity_type="system", entity_id="seed", actor_id=admin.id, tenant_id=tenant.id, details="Loaded initial dashboard data"),
            ])
            db.commit()
    finally:
        db.close()


seed_data()


@app.on_event("startup")
def startup_event():
    init_db()
    seed_data()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/register", response_model=UserOut)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    role = user_in.role or "analyst"
    tenant_id = user_in.tenant_id
    if tenant_id and not db.query(Tenant).filter(Tenant.id == tenant_id).first():
        raise HTTPException(status_code=404, detail="Tenant not found")

    user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=get_password_hash(user_in.password),
        role=role,
        tenant_id=tenant_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    audit_entry = AuditLog(action="registered_user", entity_type="user", entity_id=user.id, actor_id=user.id, tenant_id=tenant_id, details="New user registered")
    db.add(audit_entry)
    db.commit()
    return user


@app.post("/auth/login", response_model=Token)
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")

    token = create_access_token({"sub": user.email, "role": user.role})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@app.get("/api/dashboard")
def get_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tenant_id = current_user.tenant_id
    regulations_count = db.query(Regulation).filter(Regulation.tenant_id == tenant_id).count()
    open_work_orders = db.query(WorkOrder).join(Regulation).filter(Regulation.tenant_id == tenant_id, WorkOrder.status != "completed").count()
    open_gap_findings = db.query(GapFinding).join(Regulation).filter(Regulation.tenant_id == tenant_id, GapFinding.status != "resolved").count()
    high_risk = db.query(GapFinding).join(Regulation).filter(Regulation.tenant_id == tenant_id, GapFinding.severity.in_(["high", "critical"])).count()
    audit_events = db.query(AuditLog).filter(AuditLog.tenant_id == tenant_id).count()
    return {
        "regulations": regulations_count,
        "openWorkOrders": open_work_orders,
        "highRiskGaps": high_risk,
        "gapFindings": open_gap_findings,
        "auditEvents": audit_events,
        "tenantName": current_user.tenant.name if current_user.tenant else "Shared",
        "role": current_user.role,
    }


@app.get("/api/regulations", response_model=list[RegulationOut])
def list_regulations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Regulation).filter(Regulation.tenant_id == current_user.tenant_id).order_by(Regulation.created_at.desc()).all()


@app.post("/api/regulations", response_model=RegulationOut)
def create_regulation(regulation_in: RegulationCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tenant_id = regulation_in.tenant_id or current_user.tenant_id
    if current_user.role != "admin" and tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=403, detail="Only admins can create records for another tenant")

    regulation = Regulation(
        title=regulation_in.title,
        issuer=regulation_in.issuer,
        jurisdiction=regulation_in.jurisdiction,
        summary=regulation_in.summary,
        owner_id=current_user.id,
        tenant_id=tenant_id,
    )
    db.add(regulation)
    db.commit()
    db.refresh(regulation)

    audit_entry = AuditLog(action="created_regulation", entity_type="regulation", entity_id=regulation.id, actor_id=current_user.id, tenant_id=tenant_id, details=regulation.title)
    db.add(audit_entry)
    db.commit()
    return regulation


@app.get("/api/work-orders", response_model=list[WorkOrderOut])
def list_work_orders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(WorkOrder).join(Regulation).filter(Regulation.tenant_id == current_user.tenant_id).order_by(WorkOrder.created_at.desc()).all()


@app.post("/api/work-orders", response_model=WorkOrderOut)
def create_work_order(work_order_in: WorkOrderCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    work_order = WorkOrder(
        title=work_order_in.title,
        description=work_order_in.description,
        priority=work_order_in.priority,
        owner_id=current_user.id,
        regulation_id=work_order_in.regulation_id,
    )
    db.add(work_order)
    db.commit()
    db.refresh(work_order)

    audit_entry = AuditLog(action="created_work_order", entity_type="work_order", entity_id=work_order.id, actor_id=current_user.id, tenant_id=current_user.tenant_id, details=work_order.title)
    db.add(audit_entry)
    db.commit()
    return work_order


@app.get("/api/gap-findings", response_model=list[GapFindingOut])
def list_gap_findings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(GapFinding).join(Regulation).filter(Regulation.tenant_id == current_user.tenant_id).order_by(GapFinding.created_at.desc()).all()


@app.post("/api/gap-analysis/run", response_model=GapAnalysisResponse)
def run_gap_analysis(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    regulations = db.query(Regulation).all()
    findings = []
    severity_rank = {"critical": 4, "high": 3, "medium": 2, "low": 1}

    for regulation in regulations:
        existing_finding = db.query(GapFinding).filter(GapFinding.regulation_id == regulation.id).first()
        if existing_finding:
            findings.append(existing_finding)
            continue

        finding = GapFinding(
            title=f"Missing remediation workflow for {regulation.title}",
            severity="high",
            status="open",
            description=f"{regulation.title} requires a linked control and owner workflow before sign-off.",
            regulation_id=regulation.id,
        )
        db.add(finding)
        db.commit()
        db.refresh(finding)
        findings.append(finding)

    if not findings:
        fallback = GapFinding(title="No regulatory obligations detected", severity="low", status="open", description="Add a regulation to kick off the gap-analysis workflow.")
        db.add(fallback)
        db.commit()
        db.refresh(fallback)
        findings = [fallback]

    highest = max(findings, key=lambda item: severity_rank.get(item.severity.lower(), 0), default=findings[0])
    audit_entry = AuditLog(action="ran_gap_analysis", entity_type="gap_analysis", entity_id=highest.id, actor_id=current_user.id, tenant_id=current_user.tenant_id, details="Gap analysis completed")
    db.add(audit_entry)
    db.commit()

    return {
        "findings": findings,
        "summary": f"Analyzed {len(regulations)} regulations and found {len(findings)} action items. Highest priority: {highest.title}.",
    }


@app.post("/api/assistant/query", response_model=AssistantResponse)
def assistant_query(payload: AssistantQueryRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query_text = payload.query.strip().lower()
    regulations = db.query(Regulation).order_by(Regulation.created_at.desc()).all()
    open_work_orders = db.query(WorkOrder).filter(WorkOrder.status != "completed").count()
    findings = db.query(GapFinding).filter(GapFinding.status != "resolved").all()

    if any(token in query_text for token in ["risk", "gap", "critical", "highest"]):
        highest = max(findings, key=lambda item: {"critical": 4, "high": 3, "medium": 2, "low": 1}.get(item.severity.lower(), 0), default=None)
        answer = (
            f"The highest-priority gap is {highest.title if highest else 'not yet identified'} with severity {highest.severity if highest else 'unknown'}."
            if highest
            else "No open gaps are currently registered."
        )
    elif "work order" in query_text or "remediation" in query_text:
        answer = f"There are {open_work_orders} open work orders and the next best action is to assign a remediation owner for the highest-risk finding."
    elif "regulation" in query_text or "policy" in query_text:
        latest = regulations[0].title if regulations else "No regulations registered"
        answer = f"The latest regulation in the registry is {latest}. You can review its obligations and map them to controls."
    else:
        answer = "I can summarize obligations, recommend control mappings, and convert risk observations into auditable work orders."

    sources = [regulation.title for regulation in regulations[:3]]
    audit_entry = AuditLog(action="assistant_query", entity_type="assistant", entity_id=current_user.id, actor_id=current_user.id, tenant_id=current_user.tenant_id, details=payload.query)
    db.add(audit_entry)
    db.commit()

    return {"answer": answer, "sources": sources}


@app.get("/api/tenants", response_model=list[TenantOut])
def list_tenants(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only admins can view tenants")
    tenants = db.query(Tenant).order_by(Tenant.created_at.desc()).all()
    return [TenantOut(id=tenant.id, name=tenant.name, region=tenant.region, jurisdictions=serialize_jurisdictions(tenant.jurisdictions), created_at=tenant.created_at) for tenant in tenants]


@app.post("/api/tenants", response_model=TenantOut)
def create_tenant(tenant_in: TenantCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only admins can create tenants")
    tenant = Tenant(name=tenant_in.name, region=tenant_in.region, jurisdictions=store_jurisdictions(tenant_in.jurisdictions or []))
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return TenantOut(id=tenant.id, name=tenant.name, region=tenant.region, jurisdictions=serialize_jurisdictions(tenant.jurisdictions), created_at=tenant.created_at)


@app.get("/api/policies", response_model=list[PolicyOut])
def list_policies(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Policy).filter(Policy.tenant_id == current_user.tenant_id).order_by(Policy.created_at.desc()).all()


@app.post("/api/policies", response_model=PolicyOut)
def create_policy(policy_in: PolicyCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tenant_id = policy_in.tenant_id or current_user.tenant_id
    if current_user.role != "admin" and tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=403, detail="Only admins can create policies for another tenant")
    policy = Policy(title=policy_in.title, version=policy_in.version, status=policy_in.status, tenant_id=tenant_id)
    db.add(policy)
    db.commit()
    db.refresh(policy)
    return policy


@app.get("/api/controls", response_model=list[ControlOut])
def list_controls(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Control).filter(Control.tenant_id == current_user.tenant_id).order_by(Control.created_at.desc()).all()


@app.post("/api/controls", response_model=ControlOut)
def create_control(control_in: ControlCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tenant_id = control_in.tenant_id or current_user.tenant_id
    if current_user.role != "admin" and tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=403, detail="Only admins can create controls for another tenant")
    control = Control(name=control_in.name, type=control_in.type, system_ref=control_in.system_ref, tenant_id=tenant_id)
    db.add(control)
    db.commit()
    db.refresh(control)
    return control


@app.get("/api/control-mappings", response_model=list[ControlMappingOut])
def list_control_mappings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(ControlMapping).join(Policy).filter(Policy.tenant_id == current_user.tenant_id).order_by(ControlMapping.created_at.desc()).all()


@app.post("/api/control-mappings", response_model=ControlMappingOut)
def create_control_mapping(mapping_in: ControlMappingCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    policy = db.query(Policy).filter(Policy.id == mapping_in.policy_id).first()
    control = db.query(Control).filter(Control.id == mapping_in.control_id).first()
    if not policy or not control:
        raise HTTPException(status_code=404, detail="Policy or control not found")
    if current_user.role != "admin" and (policy.tenant_id != current_user.tenant_id or control.tenant_id != current_user.tenant_id):
        raise HTTPException(status_code=403, detail="Mapping must stay inside your tenant")
    mapping = ControlMapping(policy_id=mapping_in.policy_id, control_id=mapping_in.control_id, confidence=str(mapping_in.confidence), notes=mapping_in.notes)
    db.add(mapping)
    db.commit()
    db.refresh(mapping)
    return mapping


@app.get("/api/audit/events", response_model=list[AuditLogOut])
def list_audit_events(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(AuditLog).filter(AuditLog.tenant_id == current_user.tenant_id).order_by(AuditLog.created_at.desc()).all()


@app.get("/api/audit/report", response_model=AuditReportResponse)
def audit_report(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    events = db.query(AuditLog).filter(AuditLog.tenant_id == current_user.tenant_id).order_by(AuditLog.created_at.desc()).all()
    by_entity = {}
    for event in events:
        by_entity[event.entity_type] = by_entity.get(event.entity_type, 0) + 1
    return {"total_events": len(events), "recent_actions": events[:10], "by_entity": by_entity}
