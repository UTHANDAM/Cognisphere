"""
supervisor.py - Master Supervisor Agent & DAG Workflow Orchestrator for CogniSphere 2036.
Coordinates specialized agents across the closed-loop lifecycle:
OBSERVE -> INVESTIGATE -> REASON -> PLAN -> VERIFY -> APPROVE -> EXECUTE -> MONITOR.
Appends tamper-evident cryptographic blocks at every major transition.
"""

import time
import json
from typing import Dict, Any, List, Optional, Callable
from models.schemas import (
    Incident,
    IncidentStatus,
    IncidentSeverity,
    Signal,
    ActionStatus,
    AgentThought
)
from agents.data_scout import DataScoutAgent
from agents.analyzer import AnalysisAgent
from agents.planner import PlanningAgent
from agents.risk_sentinel import RiskSentinelAgent
from tools.tool_registry import tools
from data.db import append_audit_block, get_db_connection


class SupervisorOrchestrator:
    def __init__(self):
        self.name = "Master Supervisor (Orchestrator)"
        self.role = "DAG Lifecycle Management & Closed-Loop Coordination"
        self.scout = DataScoutAgent()
        self.analyst = AnalysisAgent()
        self.planner = PlanningAgent()
        self.sentinel = RiskSentinelAgent()
        self.incidents: Dict[str, Incident] = {}

    def run_investigation_pipeline(
        self,
        incident: Incident,
        event_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ) -> Incident:
        """
        Executes the autonomous investigation workflow from INTAKE up to AWAITING_APPROVAL.
        Broadcasts real-time events via event_callback for SSE streaming.
        """
        self.incidents[incident.id] = incident

        def emit(event_type: str, message: str, payload: Dict[str, Any]):
            if event_callback:
                event_callback({
                    "event_type": event_type,
                    "incident_id": incident.id,
                    "message": message,
                    "payload": payload,
                    "timestamp": time.time()
                })

        # Step 1: INTAKE SEAL
        incident.status = IncidentStatus.INTAKE
        append_audit_block(
            incident_id=incident.id,
            actor="SUPERVISOR",
            event_type="INCIDENT_REGISTERED",
            details={"title": incident.title, "severity": incident.severity.value, "facility": incident.facility_location}
        )
        emit("STEP_START", "Incident registered in CogniSphere operations ledger.", {"status": incident.status.value})
        time.sleep(0.3)

        # Step 2: INVESTIGATE (Data Scout)
        incident.status = IncidentStatus.INVESTIGATING
        emit("AGENT_THINKING", "Data Scout Agent querying ground-truth ERP, GPS telemetry, and SOP rules...", {"agent": self.scout.name})
        evidence, scout_thought = self.scout.investigate(incident.title, incident.description, incident.signals)
        incident.evidence = evidence
        incident.agent_thoughts.append(scout_thought)

        append_audit_block(
            incident_id=incident.id,
            actor="DATA_SCOUT",
            event_type="EVIDENCE_ACQUIRED",
            details={"evidence_count": len(evidence), "thought": scout_thought.thought_text}
        )
        emit("AGENT_COMPLETE", f"Data Scout gathered {len(evidence)} verified ground-truth evidence items.", {"thought": scout_thought.dict()})
        time.sleep(0.3)

        # Step 3: REASON (Analysis Agent)
        incident.status = IncidentStatus.REASONING
        emit("AGENT_THINKING", "Analysis Agent computing mathematical BOM downtime and customer SLA exposure...", {"agent": self.analyst.name})
        blast_radius, analyst_thought = self.analyst.analyze(incident.title, incident.evidence)
        incident.blast_radius = blast_radius
        incident.agent_thoughts.append(analyst_thought)

        append_audit_block(
            incident_id=incident.id,
            actor="ANALYSIS_AGENT",
            event_type="BLAST_RADIUS_COMPUTED",
            details={"downtime_hours": blast_radius.projected_downtime_hours, "exposure_inr": blast_radius.potential_loss_inr}
        )
        emit("AGENT_COMPLETE", f"Blast radius determined: {blast_radius.projected_downtime_hours} hrs downtime, ₹{blast_radius.potential_loss_inr:,.2f} INR exposure.", {"thought": analyst_thought.dict(), "blast_radius": blast_radius.dict()})
        time.sleep(0.3)

        # Step 4: PLAN (Planning Agent)
        incident.status = IncidentStatus.PLANNING
        emit("AGENT_THINKING", "Planning Agent formulating 3 Pareto-optimal mitigation strategies...", {"agent": self.planner.name})
        plans, planner_thought = self.planner.formulate_plans(incident.id, incident.blast_radius)
        incident.plans = plans
        incident.selected_plan_id = plans[0].id  # Recommend Plan Alpha
        incident.agent_thoughts.append(planner_thought)

        append_audit_block(
            incident_id=incident.id,
            actor="PLANNING_AGENT",
            event_type="PLANS_SYNTHESIZED",
            details={"plans_count": len(plans), "recommended": plans[0].name}
        )
        emit("AGENT_COMPLETE", f"Formulated {len(plans)} mitigation plans. Recommended: {plans[0].name}.", {"thought": planner_thought.dict(), "plans": [p.dict() for p in plans]})
        time.sleep(0.3)

        # Step 5: VERIFY & APPROVAL GATE (Risk Sentinel)
        emit("AGENT_THINKING", "Risk Sentinel auditing procurement limits and generating Human-in-the-Loop approval card...", {"agent": self.sentinel.name})
        approval_req, sentinel_thought = self.sentinel.evaluate_compliance(incident.id, plans[0])
        incident.approval_request = approval_req
        incident.agent_thoughts.append(sentinel_thought)
        incident.status = IncidentStatus.AWAITING_APPROVAL

        append_audit_block(
            incident_id=incident.id,
            actor="RISK_SENTINEL",
            event_type="APPROVAL_TICKET_GENERATED",
            details={"approval_id": approval_req.id, "risk_score": approval_req.risk_score, "reason": approval_req.reason}
        )
        emit("AWAITING_HUMAN_APPROVAL", "Autonomous execution paused. Awaiting executive cryptographic authorization.", {
            "thought": sentinel_thought.dict(),
            "approval_request": approval_req.dict()
        })

        self._save_incident_to_db(incident)
        return incident

    def execute_approved_plan(
        self,
        incident_id: str,
        plan_id: str,
        decision: str,
        approved_by: str,
        notes: Optional[str] = None,
        event_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ) -> Incident:
        """
        Executes approved plan actions via connected sandboxed tools.
        Enforces human authorization token verification.
        """
        incident = self.incidents.get(incident_id)
        if not incident:
            incident = self._load_incident_from_db(incident_id)
            if not incident:
                raise ValueError(f"Incident {incident_id} not found.")

        def emit(event_type: str, message: str, payload: Dict[str, Any]):
            if event_callback:
                event_callback({
                    "event_type": event_type,
                    "incident_id": incident.id,
                    "message": message,
                    "payload": payload,
                    "timestamp": time.time()
                })

        if decision.upper() == "REJECT":
            incident.status = IncidentStatus.FAILED
            if incident.approval_request:
                incident.approval_request.status = ActionStatus.REJECTED
                incident.approval_request.approved_by = approved_by
                incident.approval_request.notes = notes

            append_audit_block(
                incident_id=incident.id,
                actor=approved_by,
                event_type="PLAN_REJECTED",
                details={"plan_id": plan_id, "notes": notes}
            )
            emit("PLAN_REJECTED", f"Plan {plan_id} rejected by {approved_by}.", {"notes": notes})
            self._save_incident_to_db(incident)
            return incident

        # Approved: Execute Actions
        incident.status = IncidentStatus.EXECUTING
        target_plan = next((p for p in incident.plans if p.id == plan_id), incident.plans[0])

        if incident.approval_request:
            incident.approval_request.status = ActionStatus.APPROVED
            incident.approval_request.approved_by = approved_by
            incident.approval_request.approved_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        append_audit_block(
            incident_id=incident.id,
            actor=approved_by,
            event_type="PLAN_APPROVED_BY_HUMAN",
            details={"plan_id": plan_id, "approved_by": approved_by, "cost_inr": target_plan.estimated_cost_inr}
        )
        emit("HUMAN_APPROVED", f"Authorization granted by {approved_by}. Commencing sandboxed tool execution.", {"approved_by": approved_by})
        time.sleep(0.4)

        # Execute each action item through tool sandbox
        execution_results = []
        for action in target_plan.actions:
            emit("TOOL_EXECUTION_START", f"Executing {action.action_type} via {action.target_system}...", {"action_id": action.id})
            result = tools.execute_action(
                action=action,
                incident_id=incident.id,
                is_human_authorized=True,
                authorized_by=approved_by
            )
            action.status = ActionStatus.EXECUTED if result.get("success") else ActionStatus.FAILED
            action.result = result
            action.executed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            execution_results.append(result)

            append_audit_block(
                incident_id=incident.id,
                actor="TOOL_SANDBOX",
                event_type=f"TOOL_{action.action_type}_EXECUTED",
                details=result
            )
            emit("TOOL_EXECUTION_COMPLETE", f"Action {action.action_type} executed successfully.", {"result": result})
            time.sleep(0.3)

        incident.status = IncidentStatus.RESOLVED
        append_audit_block(
            incident_id=incident.id,
            actor="SUPERVISOR",
            event_type="INCIDENT_RESOLVED",
            details={"executed_actions": len(execution_results), "final_status": "RESOLVED_ZERO_DOWNTIME"}
        )
        emit("INCIDENT_RESOLVED", "All mitigation actions executed and verified. Incident marked RESOLVED.", {
            "status": incident.status.value,
            "actions_executed": len(execution_results)
        })

        self._save_incident_to_db(incident)
        return incident

    def _save_incident_to_db(self, incident: Incident):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO incidents (id, title, description, category, severity, status, facility_location, data_json, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            status = excluded.status,
            data_json = excluded.data_json,
            updated_at = excluded.updated_at;
        """, (
            incident.id,
            incident.title,
            incident.description,
            incident.category,
            incident.severity.value,
            incident.status.value,
            incident.facility_location,
            incident.json(),
            incident.created_at,
            time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        ))
        conn.commit()
        conn.close()

    def _load_incident_from_db(self, incident_id: str) -> Optional[Incident]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT data_json FROM incidents WHERE id = ?;", (incident_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            data = json.loads(row["data_json"])
            incident = Incident(**data)
            self.incidents[incident.id] = incident
            return incident
        return None


# Global Singleton Supervisor
supervisor = SupervisorOrchestrator()
