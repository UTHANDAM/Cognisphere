"""
planner.py - Strategy & Planning Agent for CogniSphere 2036.
Formulates 3 Pareto-optimal mitigation strategies balancing cost, recovery speed, and operational risk.
"""

from typing import List, Tuple, Dict, Any
from models.schemas import MitigationPlan, ActionItem, BlastRadius, AgentThought, ExecutionMode, ActionStatus
from core.llm_router import router


class PlanningAgent:
    def __init__(self):
        self.name = "Planning Agent (Strategist)"
        self.role = "Pareto Mitigation Plan Formulation & Action Synthesis"

    def formulate_plans(
        self,
        incident_id: str,
        blast_radius: BlastRadius
    ) -> Tuple[List[MitigationPlan], AgentThought]:
        plans: List[MitigationPlan] = []

        # Strategy 1: Fast Recovery (Indore Pithampur Local Expedite) - RECOMMENDED
        p1_actions = [
            ActionItem(
                action_type="ISSUE_PURCHASE_ORDER",
                description="Issue Emergency Purchase Order for 350 units of COMP-BRG-402 to Malwa High-Tech Precision (Indore Sector 3).",
                target_system="ERP_SAP_MODULE (Pithampur Cluster)",
                payload={
                    "vendor_id": "SUP-IND-02",
                    "vendor_name": "Malwa High-Tech Precision, Indore",
                    "component_id": "COMP-BRG-402",
                    "quantity": 350,
                    "unit_price_inr": 2150.0,
                    "total_value_inr": 752500.0,
                    "expedited": True
                },
                requires_approval=True,
                is_high_impact=True,
                execution_mode=ExecutionMode.SANDBOX
            ),
            ActionItem(
                action_type="REROUTE_CARRIER",
                description="Engage dedicated intra-city logistics carrier for immediate green-corridor transfer to Plant 2.",
                target_system="FREIGHT_LOGISTICS_API",
                payload={
                    "carrier_name": "BlueDart Apex Express Freight",
                    "origin": "Pithampur Sector 3",
                    "destination": "Plant 2 Assembly Receiving Dock",
                    "priority": "CRITICAL_GREEN_CORRIDOR"
                },
                requires_approval=False,
                is_high_impact=False,
                execution_mode=ExecutionMode.SANDBOX
            ),
            ActionItem(
                action_type="NOTIFY_CUSTOMER",
                description="Transmit proactive EDI schedule adherence notice to Mahindra Auto OEM.",
                target_system="CRM_NOTIFY_GATEWAY",
                payload={
                    "customer_name": "Mahindra Auto OEM (Chakan Plant)",
                    "sla_impact": "Zero downtime. Line 2 production uninterrupted."
                },
                requires_approval=False,
                is_high_impact=False,
                execution_mode=ExecutionMode.SANDBOX
            )
        ]
        plan1 = MitigationPlan(
            incident_id=incident_id,
            name="Plan Alpha: Local Pithampur Emergency Sourcing (Zero-Downtime)",
            strategy_type="FAST_RECOVERY",
            description="Draws 350 bearing units from local Indore supplier within 18 hours, averting ₹8.75L production stoppage.",
            estimated_cost_inr=752500.0,
            time_to_recovery_hours=18.0,
            risk_level="LOW_OPERATIONAL_RISK",
            confidence=0.96,
            actions=p1_actions
        )
        plans.append(plan1)

        # Strategy 2: Cost-Optimized (Rail Freight Expedite from Pune)
        p2_actions = [
            ActionItem(
                action_type="ISSUE_PURCHASE_ORDER",
                description="Issue PO to secondary supplier Precision Castings Pune via Dedicated Rail Container.",
                target_system="ERP_SAP_MODULE",
                payload={
                    "vendor_id": "SUP-PUN-01",
                    "vendor_name": "Precision Castings Ltd, Pune",
                    "component_id": "COMP-BRG-402",
                    "quantity": 200,
                    "unit_price_inr": 1850.0,
                    "total_value_inr": 370000.0
                },
                requires_approval=True,
                is_high_impact=True,
                execution_mode=ExecutionMode.SANDBOX
            ),
            ActionItem(
                action_type="ADJUST_SAFETY_STOCK",
                description="Rebalance safety stock across Assembly Lines 1 and 2 to absorb 12-hour buffer dip.",
                target_system="WAREHOUSE_WMS_CONTROLLER",
                payload={"component_id": "COMP-BRG-402", "allocated_units": 100},
                requires_approval=False,
                is_high_impact=False,
                execution_mode=ExecutionMode.SANDBOX
            )
        ]
        plan2 = MitigationPlan(
            incident_id=incident_id,
            name="Plan Beta: Cost-Optimized Rail Expedite & Buffer Drawdown",
            strategy_type="COST_OPTIMIZED",
            description="Expedites rail shipment while drawing 100 units from central warehouse. Accepts minor 8-hour line rescheduling.",
            estimated_cost_inr=370000.0,
            time_to_recovery_hours=38.0,
            risk_level="MEDIUM_OPERATIONAL_RISK",
            confidence=0.88,
            actions=p2_actions
        )
        plans.append(plan2)

        # Strategy 3: Balanced Production Reschedule
        p3_actions = [
            ActionItem(
                action_type="NOTIFY_CUSTOMER",
                description="Issue 24-hour delivery deferral request to Mahindra and advance BHEL production queue.",
                target_system="CRM_NOTIFY_GATEWAY",
                payload={
                    "customer_name": "Mahindra Auto OEM",
                    "sla_impact": "24h delivery window adjustment under Force Majeure clause."
                },
                requires_approval=True,
                is_high_impact=True,
                execution_mode=ExecutionMode.SANDBOX
            )
        ]
        plan3 = MitigationPlan(
            incident_id=incident_id,
            name="Plan Gamma: Work Order Queue Swapping & Schedule Rebalance",
            strategy_type="BALANCED_RESCHEDULE",
            description="Swaps Line 2 to secondary gearbox assembly. Incurs minimal direct procurement cost but requires OEM schedule concession.",
            estimated_cost_inr=150000.0,
            time_to_recovery_hours=48.0,
            risk_level="HIGH_COMMERCIAL_RISK",
            confidence=0.82,
            actions=p3_actions
        )
        plans.append(plan3)

        context = {
            "incident_id": incident_id,
            "recommended_plan": plan1.dict(),
            "plans_generated": len(plans)
        }

        deliberation = router.generate_agent_thought(
            agent_name=self.name,
            role=self.role,
            context=context,
            task_instruction="Synthesize 3 distinct Pareto mitigation strategies. Highlight Plan Alpha as optimal trade-off."
        )

        thought = AgentThought(
            agent_name=self.name,
            role=self.role,
            thought_text=deliberation["text"],
            action_taken=f"Synthesized {len(plans)} mitigation plans. Recommended Plan Alpha (Fast Recovery, ₹7.52L, 18h recovery).",
            evidence_cited=["ERP_TABLE:suppliers::DIRECTORY", "DOC_SOP:procurement_sop_2036.md::Section_2"],
            latency_ms=deliberation.get("latency_ms", 190),
            tokens_used=deliberation.get("tokens_used", 250)
        )

        return plans, thought
