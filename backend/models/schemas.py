"""
schemas.py - Strongly-typed Pydantic V2 Domain Models for CogniSphere 2036.
Enforces strict contracts across the multi-agent closed loop.
"""

from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import uuid


class IncidentSeverity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IncidentStatus(str, Enum):
    INTAKE = "INTAKE"
    INVESTIGATING = "INVESTIGATING"
    REASONING = "REASONING"
    PLANNING = "PLANNING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    EXECUTING = "EXECUTING"
    RESOLVED = "RESOLVED"
    FAILED = "FAILED"


class ActionStatus(str, Enum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"


class ExecutionMode(str, Enum):
    LIVE = "LIVE"
    SANDBOX = "SANDBOX"
    CACHED = "CACHED"
    UNAVAILABLE = "UNAVAILABLE"


class Signal(BaseModel):
    id: str = Field(default_factory=lambda: f"sig_{uuid.uuid4().hex[:8]}")
    source: str = Field(..., description="e.g. 'GPS_CARRIER_TELEMETRY', 'ERP_PO_STATUS', 'WEATHER_RADAR'")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    signal_type: str = Field(..., description="e.g. 'TRANSIT_DELAY', 'STOCKOUT_WARNING', 'ROUTE_BLOCKAGE'")
    payload: Dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(default=0.95, ge=0.0, le=1.0)


class EvidenceItem(BaseModel):
    id: str = Field(default_factory=lambda: f"evi_{uuid.uuid4().hex[:8]}")
    source_type: str = Field(..., description="'ERP_DATABASE', 'CARRIER_GPS', 'SUPPLIER_SOP', 'TELEMETRY'")
    title: str
    content: str
    citation_ref: str
    verified: bool = True
    confidence: float = 0.95
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class BlastRadius(BaseModel):
    affected_work_orders: List[str] = Field(default_factory=list)
    affected_customers: List[str] = Field(default_factory=list)
    bottleneck_component: str = ""
    inventory_deficit: int = 0
    projected_downtime_hours: float = 0.0
    potential_loss_inr: float = 0.0
    sla_penalty_risk: str = "NONE"


class AgentThought(BaseModel):
    id: str = Field(default_factory=lambda: f"th_{uuid.uuid4().hex[:8]}")
    agent_name: str
    role: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    thought_text: str
    action_taken: Optional[str] = None
    evidence_cited: List[str] = Field(default_factory=list)
    latency_ms: int = 0
    tokens_used: int = 0


class ActionItem(BaseModel):
    id: str = Field(default_factory=lambda: f"act_{uuid.uuid4().hex[:8]}")
    action_type: str = Field(..., description="e.g. 'ISSUE_PURCHASE_ORDER', 'REROUTE_CARRIER', 'NOTIFY_CUSTOMER'")
    description: str
    target_system: str = Field(..., description="e.g. 'ERP_SAP_MODULE', 'FREIGHT_LOGISTICS_API', 'CRM_NOTIFY'")
    payload: Dict[str, Any] = Field(default_factory=dict)
    requires_approval: bool = True
    is_high_impact: bool = False
    status: ActionStatus = ActionStatus.PENDING_APPROVAL
    execution_mode: ExecutionMode = ExecutionMode.SANDBOX
    result: Optional[Dict[str, Any]] = None
    executed_at: Optional[str] = None


class MitigationPlan(BaseModel):
    id: str = Field(default_factory=lambda: f"plan_{uuid.uuid4().hex[:8]}")
    incident_id: str
    name: str
    strategy_type: str = Field(..., description="'FAST_RECOVERY', 'COST_OPTIMIZED', 'BALANCED_RESCHEDULE'")
    description: str
    estimated_cost_inr: float
    time_to_recovery_hours: float
    risk_level: str = "LOW"
    confidence: float = 0.90
    actions: List[ActionItem] = Field(default_factory=list)


class ApprovalRequest(BaseModel):
    id: str = Field(default_factory=lambda: f"appr_{uuid.uuid4().hex[:8]}")
    incident_id: str
    plan_id: str
    plan_name: str
    proposed_actions: List[ActionItem]
    risk_score: float = Field(default=0.25, ge=0.0, le=1.0)
    authorization_threshold_inr: float = 200000.0
    reason: str
    status: ActionStatus = ActionStatus.PENDING_APPROVAL
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    notes: Optional[str] = None


class AuditBlock(BaseModel):
    block_index: int
    incident_id: str
    timestamp: str
    actor: str
    event_type: str
    payload_hash: str
    previous_hash: str
    block_hash: str
    details: Dict[str, Any] = Field(default_factory=dict)


class Incident(BaseModel):
    id: str = Field(default_factory=lambda: f"INC-2036-{uuid.uuid4().hex[:6].upper()}")
    title: str
    description: str
    category: str = "SUPPLY_CHAIN_LOGISTICS"
    severity: IncidentSeverity = IncidentSeverity.HIGH
    status: IncidentStatus = IncidentStatus.INTAKE
    facility_location: str = "Pithampur Auto Cluster, Indore (MP)"
    signals: List[Signal] = Field(default_factory=list)
    evidence: List[EvidenceItem] = Field(default_factory=list)
    blast_radius: Optional[BlastRadius] = None
    agent_thoughts: List[AgentThought] = Field(default_factory=list)
    plans: List[MitigationPlan] = Field(default_factory=list)
    selected_plan_id: Optional[str] = None
    approval_request: Optional[ApprovalRequest] = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class IncidentCreateRequest(BaseModel):
    title: str
    description: str
    severity: IncidentSeverity = IncidentSeverity.HIGH
    facility_location: Optional[str] = "Pithampur Auto Cluster, Indore (MP)"
    raw_signals: Optional[List[Dict[str, Any]]] = None


class IncidentApprovalRequest(BaseModel):
    incident_id: str
    plan_id: str
    decision: str = Field(..., description="'APPROVE', 'REJECT', 'MODIFY'")
    approved_by: str = "Chief Operations Officer (COO)"
    notes: Optional[str] = None
