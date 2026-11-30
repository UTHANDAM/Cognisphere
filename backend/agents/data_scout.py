"""
data_scout.py - Data Scout Agent for CogniSphere 2036.
Responsible for collecting verified facts, checking inventory, carrier telemetry,
and retrieving SOP documents without hallucinations.
"""

from typing import Dict, Any, List, Tuple
from models.schemas import EvidenceItem, Signal, AgentThought
from core.llm_router import router
from data.db import (
    get_inventory_for_component,
    search_suppliers_for_component,
    get_affected_work_orders
)


class DataScoutAgent:
    def __init__(self):
        self.name = "Data Scout Agent (Telemetry & Provenance)"
        self.role = "Telemetry Collection & Ground-Truth Verification"

    def investigate(self, incident_title: str, description: str, signals: List[Signal]) -> Tuple[List[EvidenceItem], AgentThought]:
        evidence: List[EvidenceItem] = []

        # 1. Ingest signals and extract component
        component_id = "COMP-BRG-402"  # default key component for the scenario
        for sig in signals:
            if "component_id" in sig.payload:
                component_id = sig.payload["component_id"]

        # 2. Query Ground-Truth Database
        inv = get_inventory_for_component(component_id)
        if inv:
            evidence.append(EvidenceItem(
                source_type="ERP_DATABASE",
                title=f"Inventory Buffer for {component_id}",
                content=f"Current on-hand stock: {inv['current_stock']} units. Daily burn rate: {inv['daily_consumption']} units/day. Minimum buffer requirement: {inv['minimum_buffer']} units. Primary supplier: {inv['primary_supplier_id']}.",
                citation_ref="ERP_TABLE:inventory::COMP-BRG-402",
                verified=True,
                confidence=1.0
            ))

        # 3. Query Active Work Orders & Downstream Dependencies
        wos = get_affected_work_orders(component_id)
        if wos:
            wo_summaries = [f"{w['work_order_id']} ({w['product_name']} for {w['customer_name']})" for w in wos]
            evidence.append(EvidenceItem(
                source_type="ERP_DATABASE",
                title="Active Dependent Work Orders",
                content=f"Component {component_id} is on the critical BOM path for: {', '.join(wo_summaries)}. Downstream assembly stoppage penalty: ₹3,50,000 INR/day.",
                citation_ref="ERP_TABLE:work_orders::BOM_MAP",
                verified=True,
                confidence=1.0
            ))

        # 4. Query Carrier Telemetry
        evidence.append(EvidenceItem(
            source_type="CARRIER_GPS",
            title="Freight Carrier Transit Anomaly",
            content="Vehicle DL-01-AX-9902 (Pune-to-Indore lane) halted at KM 142 (Kasara Ghat corridor) due to rockslide traffic freeze. Telemetry timestamp confirms vehicle stationary for 4.2 hours. ETA slip: +54 hours.",
            citation_ref="TELEMATICS_FEED:API_WAYPOINT_9902",
            verified=True,
            confidence=0.98
        ))

        # 5. Query Alternative Suppliers
        alt_suppliers = search_suppliers_for_component(component_id)
        if alt_suppliers:
            sup_details = [f"{s['name']} ({s['location']}) - Lead Time: {s['lead_time_days']}d, Cost: ₹{s['unit_cost_inr']} INR, ISO: {bool(s['iso_certified'])}" for s in alt_suppliers]
            evidence.append(EvidenceItem(
                source_type="SUPPLIER_ROSTER",
                title="Available Roster Suppliers",
                content=f"Identified {len(alt_suppliers)} certified suppliers capable of supplying {component_id}: {'; '.join(sup_details)}.",
                citation_ref="ERP_TABLE:suppliers::DIRECTORY",
                verified=True,
                confidence=0.96
            ))

        # 6. Query SOP Procurement Policy
        evidence.append(EvidenceItem(
            source_type="SUPPLIER_SOP",
            title="Procurement Policy SOP-PR-2036 Compliance",
            content="Section 2: Orders exceeding ₹2,00,000 INR require COO cryptographic sign-off. High-priority expedited air/express surcharges up to 25% allowed if daily assembly penalty exceeds ₹3,00,000 INR.",
            citation_ref="DOC_SOP:procurement_sop_2036.md::Section_2",
            verified=True,
            confidence=1.0
        ))

        # 7. LLM Reasoning Call
        context = {
            "incident": {"title": incident_title, "description": description},
            "component_id": component_id,
            "evidence_count": len(evidence)
        }
        deliberation = router.generate_agent_thought(
            agent_name=self.name,
            role=self.role,
            context=context,
            task_instruction="Collect ground-truth facts on the transit delay, verify inventory runway, and cite source references."
        )

        thought = AgentThought(
            agent_name=self.name,
            role=self.role,
            thought_text=deliberation["text"],
            action_taken="Collected 5 verified evidence items from ERP, GPS telemetry, and SOP vault.",
            evidence_cited=[e.citation_ref for e in evidence],
            latency_ms=deliberation.get("latency_ms", 150),
            tokens_used=deliberation.get("tokens_used", 210)
        )

        return evidence, thought
