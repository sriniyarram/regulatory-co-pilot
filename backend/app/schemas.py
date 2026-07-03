from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None


class UserBase(BaseModel):
    email: EmailStr
    full_name: str


class UserCreate(UserBase):
    password: str
    tenant_id: Optional[str] = None
    role: Optional[str] = None


class UserOut(UserBase):
    id: str
    role: str
    tenant_id: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class TenantCreate(BaseModel):
    name: str
    region: str
    jurisdictions: Optional[list[str]] = None


class TenantOut(BaseModel):
    id: str
    name: str
    region: str
    jurisdictions: Optional[list[str]]
    created_at: datetime

    class Config:
        from_attributes = True


class RegulationCreate(BaseModel):
    title: str
    issuer: str
    jurisdiction: str
    summary: str
    tenant_id: Optional[str] = None


class RegulationOut(BaseModel):
    id: str
    title: str
    issuer: str
    jurisdiction: str
    summary: str
    effective_date: datetime
    created_at: datetime
    owner_id: str
    tenant_id: Optional[str]

    class Config:
        from_attributes = True


class PolicyCreate(BaseModel):
    title: str
    version: str
    status: str = "active"
    tenant_id: Optional[str] = None


class PolicyOut(BaseModel):
    id: str
    title: str
    version: str
    status: str
    created_at: datetime
    tenant_id: str

    class Config:
        from_attributes = True


class ControlCreate(BaseModel):
    name: str
    type: str
    system_ref: Optional[str] = None
    tenant_id: Optional[str] = None


class ControlOut(BaseModel):
    id: str
    name: str
    type: str
    system_ref: Optional[str]
    created_at: datetime
    tenant_id: str

    class Config:
        from_attributes = True


class ControlMappingCreate(BaseModel):
    policy_id: str
    control_id: str
    confidence: float = 0.8
    notes: Optional[str] = None


class ControlMappingOut(BaseModel):
    id: str
    policy_id: str
    control_id: str
    confidence: str
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class WorkOrderCreate(BaseModel):
    title: str
    description: str
    regulation_id: Optional[str] = None
    priority: str = "medium"


class WorkOrderOut(BaseModel):
    id: str
    title: str
    description: str
    priority: str
    status: str
    created_at: datetime
    due_date: datetime
    owner_id: str
    regulation_id: Optional[str]

    class Config:
        from_attributes = True


class GapFindingOut(BaseModel):
    id: str
    title: str
    severity: str
    status: str
    description: str
    created_at: datetime
    regulation_id: Optional[str]
    work_order_id: Optional[str]

    class Config:
        from_attributes = True


class AssistantQueryRequest(BaseModel):
    query: str


class AssistantResponse(BaseModel):
    answer: str
    sources: list[str]


class GapAnalysisResponse(BaseModel):
    findings: list[GapFindingOut]
    summary: str


class AuditLogOut(BaseModel):
    id: str
    action: str
    entity_type: str
    entity_id: str
    actor_id: str
    tenant_id: Optional[str]
    details: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AuditReportResponse(BaseModel):
    total_events: int
    recent_actions: list[AuditLogOut]
    by_entity: dict[str, int]
