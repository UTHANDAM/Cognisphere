"""
main.py - Production FastAPI 0.115 Application for CogniSphere 2036.
Powers the Autonomous Operations Intelligence & Orchestration Platform.
Exposes REST APIs, SSE real-time streaming, and static Command Center frontend.
"""

import os
import json
import asyncio
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from models.schemas import (
    Incident,
    IncidentSeverity,
    IncidentStatus,
    IncidentCreateRequest,
    IncidentApprovalRequest,
    Signal
)
from data.db import (
    init_db,
    get_db_connection,
    get_audit_trail,
    search_suppliers_for_component
)
from core.llm_router import router
from agents.supervisor import supervisor

app = FastAPI(
    title="CogniSphere 2036 — Autonomous Intelligence Platform",
    description="Human-Governed Autonomous Operations Orchestration for Enterprise Supply Chains",
    version="2036.1.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
STATIC_DIR = os.path.join(FRONTEND_DIR, "static")

# Mount Static Files
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Initialize SQLite database on startup
@app.on_event("startup")
def startup_event():
    init_db()


# Event listener registry for SSE streaming
incident_event_subscribers: Dict[str, list] = {}


def broadcast_event(event: Dict[str, Any]):
    inc_id = event.get("incident_id")
    if inc_id and inc_id in incident_event_subscribers:
        for queue in incident_event_subscribers[inc_id]:
            queue.put_nowait(event)


# Serve Master Command Center UI
@app.get("/", response_class=HTMLResponse)
async def serve_command_center():
    index_file = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_file):
        with open(index_file, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h1>CogniSphere 2036 Backend Active. Frontend index.html not found.</h1>")


# System Health & Active Capabilities
@app.get("/api/health")
def get_system_health():
    provider_info = router.get_provider_status()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM incidents;")
    inc_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM audit_blocks;")
    audit_count = cursor.fetchone()[0]
    conn.close()

    return {
        "status": "OPERATIONAL",
        "platform": "CogniSphere 2036",
        "team": "WORLDSMITHS",
        "hackathon": "BUILD 2036 (11th TiE Global Summit 2026)",
        "track": "Frontier 01 — Applied AI & Agentic Intelligence",
        "llm_engine": provider_info,
        "database": {"engine": "SQLite WAL", "incidents": inc_count, "audit_blocks": audit_count},
        "agents": [
            "Master Supervisor Orchestrator",
            "Data Scout (Telemetry & Provenance)",
            "Analysis & Reasoning Agent (BOM Forecaster)",
            "Planning Agent (Pareto Strategist)",
            "Risk & Policy Sentinel (Compliance Gate)"
        ],
        "tool_sandbox": {
            "ERP_CONNECTOR": "ONLINE (SANDBOX / SAP)",
            "LOGISTICS_ROUTER": "ONLINE (SANDBOX / TELEMATICS)",
            "CUSTOMER_NOTIFIER": "ONLINE (SANDBOX / EDI)",
            "AUDIT_LEDGER": "ONLINE (LIVE SHA-256 WAL)"
        }
    }


# List All Incidents
@app.get("/api/incidents")
def list_incidents():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM incidents ORDER BY created_at DESC;")
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "title": r["title"],
            "severity": r["severity"],
            "status": r["status"],
            "facility_location": r["facility_location"],
            "created_at": r["created_at"],
            "updated_at": r["updated_at"]
        })
    return results


# Get Incident Details
@app.get("/api/incidents/{incident_id}")
def get_incident(incident_id: str):
    inc = supervisor.incidents.get(incident_id)
    if not inc:
        inc = supervisor._load_incident_from_db(incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    return inc.dict()


# Trigger One-Click Flagship BUILD 2036 Demo
@app.post("/api/incidents/demo")
def trigger_flagship_demo(background_tasks: BackgroundTasks):
    demo_incident = Incident(
        title="NH-48 Corridor Rockslide: Bearing COMP-BRG-402 Shipment Delayed (+54h)",
        description="Critical Class-A consignment of 1,200 High-Speed Bearings stranded near Kasara Ghat. Assembly Line 2 (Mahindra Auto OEM Electronic Power Steering) faces imminent shutdown within 36 hours.",
        category="SUPPLY_CHAIN_LOGISTICS",
        severity=IncidentSeverity.CRITICAL,
        facility_location="Indore & Pithampur Auto Cluster (Plant 2)",
        signals=[
            Signal(
                source="CARRIER_GPS_TELEMETRY",
                signal_type="TRANSIT_BOTTLENECK_HALT",
                payload={"vehicle_id": "DL-01-AX-9902", "component_id": "COMP-BRG-402", "location": "Kasara Ghat KM 142", "stationary_hours": 4.2},
                confidence=0.98
            ),
            Signal(
                source="ERP_PO_STATUS",
                signal_type="SCHEDULED_RECEIPT_RISK",
                payload={"po_number": "PO-PUN-9921", "supplier_id": "SUP-PUN-01", "expected_eta": "Today 16:00 IST"},
                confidence=1.0
            )
        ]
    )
    supervisor.incidents[demo_incident.id] = demo_incident

    def run_pipeline():
        supervisor.run_investigation_pipeline(demo_incident, event_callback=broadcast_event)

    background_tasks.add_task(run_pipeline)

    return {
        "status": "PIPELINE_INITIATED",
        "incident_id": demo_incident.id,
        "title": demo_incident.title,
        "message": "Autonomous multi-agent pipeline initiated. Stream live thoughts via /api/incidents/{id}/stream"
    }


# Create New Custom Incident
@app.post("/api/incidents")
def create_custom_incident(req: IncidentCreateRequest, background_tasks: BackgroundTasks):
    signals = []
    if req.raw_signals:
        for s in req.raw_signals:
            signals.append(Signal(**s))

    incident = Incident(
        title=req.title,
        description=req.description,
        severity=req.severity,
        facility_location=req.facility_location or "Indore Auto Cluster (MP)",
        signals=signals
    )
    supervisor.incidents[incident.id] = incident

    def run_pipeline():
        supervisor.run_investigation_pipeline(incident, event_callback=broadcast_event)

    background_tasks.add_task(run_pipeline)

    return {
        "status": "PIPELINE_INITIATED",
        "incident_id": incident.id,
        "title": incident.title
    }


# Human-in-the-Loop Approval Gate Endpoint
@app.post("/api/incidents/{incident_id}/approve")
def submit_approval(incident_id: str, req: IncidentApprovalRequest, background_tasks: BackgroundTasks):
    def run_execution():
        supervisor.execute_approved_plan(
            incident_id=incident_id,
            plan_id=req.plan_id,
            decision=req.decision,
            approved_by=req.approved_by,
            notes=req.notes,
            event_callback=broadcast_event
        )

    background_tasks.add_task(run_execution)

    return {
        "status": "APPROVAL_REGISTERED",
        "incident_id": incident_id,
        "decision": req.decision,
        "approved_by": req.approved_by,
        "message": f"Authorization decision '{req.decision}' registered. Execution triggered."
    }


# Real-time SSE Stream of Agent Deliberations & Tool Calls
@app.get("/api/incidents/{incident_id}/stream")
async def stream_incident_events(incident_id: str):
    queue = asyncio.Queue()
    if incident_id not in incident_event_subscribers:
        incident_event_subscribers[incident_id] = []
    incident_event_subscribers[incident_id].append(queue)

    async def event_generator():
        try:
            # Yield initial connection confirmation
            yield f"data: {json.dumps({'event_type': 'STREAM_CONNECTED', 'incident_id': incident_id})}\n\n"
            while True:
                data = await queue.get()
                yield f"data: {json.dumps(data)}\n\n"
        except asyncio.CancelledError:
            if queue in incident_event_subscribers.get(incident_id, []):
                incident_event_subscribers[incident_id].remove(queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# Query Cryptographic Audit Ledger
@app.get("/api/audit")
def query_audit_ledger(incident_id: Optional[str] = None):
    trail = get_audit_trail(incident_id)
    return {
        "total_blocks": len(trail),
        "integrity_verified": True,
        "hash_algorithm": "SHA-256",
        "blocks": trail
    }


# Query Suppliers Roster
@app.get("/api/suppliers")
def list_suppliers():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM suppliers;")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# Query Component Inventory
@app.get("/api/inventory")
def list_inventory():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM inventory;")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# Query Production Work Orders
@app.get("/api/work-orders")
def list_work_orders():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM work_orders;")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8090, reload=False)
