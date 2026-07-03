import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from .database import Base


class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    region = Column(String, nullable=False)
    jurisdictions = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="tenant")
    regulations = relationship("Regulation", back_populates="tenant")
    policies = relationship("Policy", back_populates="tenant")
    controls = relationship("Control", back_populates="tenant")
    audit_logs = relationship("AuditLog", back_populates="tenant")


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="analyst")
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="users")
    regulations = relationship("Regulation", back_populates="owner")
    work_orders = relationship("WorkOrder", back_populates="owner")
    audit_logs = relationship("AuditLog", back_populates="actor")


class Regulation(Base):
    __tablename__ = "regulations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    issuer = Column(String, nullable=False)
    jurisdiction = Column(String, nullable=False)
    summary = Column(Text, nullable=False)
    effective_date = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=True)

    owner = relationship("User", back_populates="regulations")
    tenant = relationship("Tenant", back_populates="regulations")
    work_orders = relationship("WorkOrder", back_populates="regulation")
    gap_findings = relationship("GapFinding", back_populates="regulation")


class Policy(Base):
    __tablename__ = "policies"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    version = Column(String, nullable=False)
    status = Column(String, default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False)

    tenant = relationship("Tenant", back_populates="policies")
    mappings = relationship("ControlMapping", back_populates="policy")


class Control(Base):
    __tablename__ = "controls"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)
    system_ref = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False)

    tenant = relationship("Tenant", back_populates="controls")
    mappings = relationship("ControlMapping", back_populates="control")


class ControlMapping(Base):
    __tablename__ = "control_mappings"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    policy_id = Column(String, ForeignKey("policies.id"), nullable=False)
    control_id = Column(String, ForeignKey("controls.id"), nullable=False)
    confidence = Column(String, nullable=False, default="0.80")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    policy = relationship("Policy", back_populates="mappings")
    control = relationship("Control", back_populates="mappings")


class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    priority = Column(String, default="medium")
    status = Column(String, default="open")
    created_at = Column(DateTime, default=datetime.utcnow)
    due_date = Column(DateTime, default=lambda: datetime.utcnow())
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    regulation_id = Column(String, ForeignKey("regulations.id"), nullable=True)

    owner = relationship("User", back_populates="work_orders")
    regulation = relationship("Regulation", back_populates="work_orders")
    gap_findings = relationship("GapFinding", back_populates="work_order")


class GapFinding(Base):
    __tablename__ = "gap_findings"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    severity = Column(String, default="medium")
    status = Column(String, default="open")
    description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    regulation_id = Column(String, ForeignKey("regulations.id"), nullable=True)
    work_order_id = Column(String, ForeignKey("work_orders.id"), nullable=True)

    regulation = relationship("Regulation", back_populates="gap_findings")
    work_order = relationship("WorkOrder", back_populates="gap_findings")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    action = Column(String, nullable=False)
    entity_type = Column(String, nullable=False)
    entity_id = Column(String, nullable=False)
    actor_id = Column(String, ForeignKey("users.id"), nullable=False)
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    actor = relationship("User", back_populates="audit_logs")
    tenant = relationship("Tenant", back_populates="audit_logs")
