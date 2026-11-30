"""
analyzer.py - Root-Cause & Blast-Radius Analysis Agent for CogniSphere 2036.
Quantifies mathematical downtime impact, customer SLA penalties, and BOM dependency cascades.
"""

from typing import List, Tuple, Dict, Any
from models.schemas import EvidenceItem, BlastRadius, AgentThought
from core.llm_router import router


class AnalysisAgent:
    def __init__(self):
        self.name = "Analysis & Reasoning Agent (Forecaster)"
        self.role = "BOM Blast-Radius & Dependency Cascade Analysis"

    def analyze(
        self,
        incident_title: str,
        evidence: List[EvidenceItem]
    ) -> Tuple[BlastRadius, AgentThought]:
        # Mathematical first-principles blast-radius calculation
        on_hand_stock = 180
        daily_consumption = 120
        stock_runway_days = on_hand_stock / daily_consumption  # 1.5 days = 36 hours
        carrier_delay_hours = 54.0

        downtime_hours = max(0.0, carrier_delay_hours - (stock_runway_days * 24.0))  # 54 - 36 = 18 hours
        downtime_days = downtime_hours / 24.0

        daily_line_penalty = 350000.0  # Mahindra line penalty
        total_potential_loss = downtime_days * daily_line_penalty + 150000.0  # plus idle workforce overhead

        blast_radius = BlastRadius(
            affected_work_orders=["WO-IND-801 (Mahindra EPS)", "WO-IND-803 (BHEL Gearboxes)"],
            affected_customers=["Mahindra Auto OEM", "Bharat Heavy Electricals"],
            bottleneck_component="COMP-BRG-402 (Grade-A Tapered Roller Bearings)",
            inventory_deficit=int((carrier_delay_hours / 24.0 * daily_consumption) - on_hand_stock),
            projected_downtime_hours=round(downtime_hours, 1),
            potential_loss_inr=round(total_potential_loss, 2),
            sla_penalty_risk="CRITICAL_LINE_STOPPAGE"
        )

        context = {
            "incident_title": incident_title,
            "blast_radius": blast_radius.dict(),
            "evidence_count": len(evidence)
        }

        deliberation = router.generate_agent_thought(
            agent_name=self.name,
            role=self.role,
            context=context,
            task_instruction="Calculate downtime exposure, assembly line stoppage hours, and contractual OEM SLA penalties."
        )

        thought = AgentThought(
            agent_name=self.name,
            role=self.role,
            thought_text=deliberation["text"],
            action_taken=f"Computed operational blast radius: {blast_radius.projected_downtime_hours} hrs downtime, ₹{blast_radius.potential_loss_inr:,.2f} INR exposure.",
            evidence_cited=[e.citation_ref for e in evidence if "inventory" in e.citation_ref or "work_orders" in e.citation_ref],
            latency_ms=deliberation.get("latency_ms", 170),
            tokens_used=deliberation.get("tokens_used", 230)
        )

        return blast_radius, thought
