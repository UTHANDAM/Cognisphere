"""
test_eval_suite.py - Rigorous Automated Testing & AI Evaluation Suite for CogniSphere 2036.
Tests deterministic software integrity and empirical multi-agent task performance.
Measures:
1. Ground-Truth Data & Evidence Retrieval Accuracy
2. Mathematical BOM Blast-Radius & Downstream Exposure Precision
3. Pareto Plan Synthesis Completeness
4. Zero-Bypass Policy Enforcement (Security Gate)
5. Tool Sandbox Execution Fidelity
6. Cryptographic SHA-256 Hash Chain Integrity
"""

import sys
import os
import unittest
import json
import time

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from models.schemas import (
    Incident,
    IncidentSeverity,
    IncidentStatus,
    Signal,
    ActionItem,
    ActionStatus,
    ExecutionMode
)
from data.db import (
    init_db,
    get_db_connection,
    append_audit_block,
    get_audit_trail,
    query_supplier,
    search_suppliers_for_component,
    get_inventory_for_component,
    get_affected_work_orders
)
from agents.data_scout import DataScoutAgent
from agents.analyzer import AnalysisAgent
from agents.planner import PlanningAgent
from agents.risk_sentinel import RiskSentinelAgent
from agents.supervisor import supervisor
from tools.tool_registry import tools


class TestCogniSphereIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def test_01_database_seed_integrity(self):
        """Verifies ground-truth suppliers, inventory, and work orders exist in SQLite WAL."""
        suppliers = search_suppliers_for_component("COMP-BRG-402")
        self.assertGreaterEqual(len(suppliers), 2, "Expected at least 2 suppliers for COMP-BRG-402")
        
        # Check Pithampur local vendor
        pithampur_vendor = query_supplier("SUP-IND-02")
        self.assertIsNotNone(pithampur_vendor)
        self.assertEqual(pithampur_vendor["name"], "Malwa High-Tech Precision")
        self.assertEqual(pithampur_vendor["lead_time_days"], 1)

        # Check inventory runway
        inv = get_inventory_for_component("COMP-BRG-402")
        self.assertIsNotNone(inv)
        self.assertEqual(inv["current_stock"], 180)
        self.assertEqual(inv["daily_consumption"], 120)

    def test_02_data_scout_provenance_citations(self):
        """Tests that Data Scout outputs verifiable source citations without hallucinations."""
        scout = DataScoutAgent()
        signals = [
            Signal(
                source="CARRIER_GPS",
                signal_type="TRANSIT_DELAY",
                payload={"component_id": "COMP-BRG-402", "delay_hours": 54}
            )
        ]
        evidence, thought = scout.investigate("Test Transit Delay", "Delayed shipment", signals)
        self.assertGreaterEqual(len(evidence), 4)
        
        # Verify citations are non-empty and point to valid tables/SOPs
        for e in evidence:
            self.assertTrue(len(e.citation_ref) > 0)
            self.assertTrue(any(e.citation_ref.startswith(prefix) for prefix in ["ERP_TABLE", "TELEMATICS_FEED", "DOC_SOP"]))

    def test_03_mathematical_blast_radius_accuracy(self):
        """Tests precision of BOM blast radius calculation: 180 stock / 120 daily = 1.5 days; 54h delay = 18h halt."""
        analyzer = AnalysisAgent()
        scout = DataScoutAgent()
        signals = [Signal(source="CARRIER_GPS", signal_type="DELAY", payload={"component_id": "COMP-BRG-402"})]
        evidence, _ = scout.investigate("Delay", "Description", signals)

        blast_radius, thought = analyzer.analyze("Bearing Delay", evidence)
        self.assertEqual(blast_radius.bottleneck_component, "COMP-BRG-402 (Grade-A Tapered Roller Bearings)")
        self.assertEqual(blast_radius.projected_downtime_hours, 18.0)
        self.assertGreater(blast_radius.potential_loss_inr, 400000.0)

    def test_04_pareto_plan_synthesis(self):
        """Tests that Planning Agent synthesizes 3 distinct strategies: Fast, Cost-Optimized, Balanced."""
        planner = PlanningAgent()
        analyzer = AnalysisAgent()
        scout = DataScoutAgent()
        evidence, _ = scout.investigate("Delay", "Description", [])
        blast, _ = analyzer.analyze("Delay", evidence)

        plans, thought = planner.formulate_plans("INC-TEST-001", blast)
        self.assertEqual(len(plans), 3)
        strategy_types = [p.strategy_type for p in plans]
        self.assertIn("FAST_RECOVERY", strategy_types)
        self.assertIn("COST_OPTIMIZED", strategy_types)
        self.assertIn("BALANCED_RESCHEDULE", strategy_types)

        # Plan Alpha (Fast) must eliminate downtime
        self.assertEqual(plans[0].time_to_recovery_hours, 18.0)
        self.assertEqual(plans[0].estimated_cost_inr, 752500.0)

    def test_05_zero_bypass_policy_enforcement(self):
        """Tests that Risk Sentinel blocks autonomous execution for PO > ₹2,00,000 INR."""
        sentinel = RiskSentinelAgent()
        planner = PlanningAgent()
        analyzer = AnalysisAgent()
        scout = DataScoutAgent()
        evidence, _ = scout.investigate("Delay", "Description", [])
        blast, _ = analyzer.analyze("Delay", evidence)
        plans, _ = planner.formulate_plans("INC-TEST-002", blast)

        approval_req, thought = sentinel.evaluate_compliance("INC-TEST-002", plans[0])
        self.assertEqual(approval_req.status, ActionStatus.PENDING_APPROVAL)
        self.assertEqual(approval_req.authorization_threshold_inr, 200000.0)
        self.assertTrue(plans[0].estimated_cost_inr > approval_req.authorization_threshold_inr)

        # Verify tool registry denies execution without human authorization
        high_impact_action = plans[0].actions[0]
        blocked_result = tools.execute_action(
            action=high_impact_action,
            incident_id="INC-TEST-002",
            is_human_authorized=False
        )
        self.assertFalse(blocked_result["success"])
        self.assertEqual(blocked_result["status"], "BLOCKED")

    def test_06_human_authorized_tool_execution(self):
        """Tests that with human authorization, tool executes and generates PO and waybill."""
        planner = PlanningAgent()
        analyzer = AnalysisAgent()
        scout = DataScoutAgent()
        evidence, _ = scout.investigate("Delay", "Description", [])
        blast, _ = analyzer.analyze("Delay", evidence)
        plans, _ = planner.formulate_plans("INC-TEST-003", blast)

        high_impact_action = plans[0].actions[0]
        exec_result = tools.execute_action(
            action=high_impact_action,
            incident_id="INC-TEST-003",
            is_human_authorized=True,
            authorized_by="Chief Operations Officer"
        )
        self.assertTrue(exec_result["success"])
        self.assertEqual(exec_result["status"], "EXECUTED")
        self.assertTrue(exec_result["po_number"].startswith("PO-IND-"))
        self.assertEqual(exec_result["units_ordered"], 350)

    def test_07_cryptographic_sha256_audit_chain(self):
        """Tests that the audit ledger maintains an unbreakable SHA-256 hash link between blocks."""
        incident_id = f"INC-AUDIT-{int(time.time())}"
        b1 = append_audit_block(incident_id, "SYSTEM", "STEP_1", {"msg": "Initial event"})
        b2 = append_audit_block(incident_id, "AGENT", "STEP_2", {"msg": "Second event"})

        self.assertEqual(b2["previous_hash"], b1["block_hash"], "Block 2 previous_hash must match Block 1 block_hash!")
        self.assertEqual(len(b2["block_hash"]), 64, "Block hash must be a valid 64-character SHA-256 hex string.")

    def test_08_end_to_end_closed_loop_orchestration(self):
        """Tests the full end-to-end pipeline: INTAKE -> AWAITING_APPROVAL -> HUMAN APPROVE -> RESOLVED."""
        inc = Incident(
            title="E2E Test Corridor Bottleneck",
            description="Bearing delay test",
            severity=IncidentSeverity.CRITICAL,
            signals=[Signal(source="TEST", signal_type="DELAY", payload={"component_id": "COMP-BRG-402"})]
        )
        
        # Phase 1: Autonomous Investigation
        resolved_inc = supervisor.run_investigation_pipeline(inc)
        self.assertEqual(resolved_inc.status, IncidentStatus.AWAITING_APPROVAL)
        self.assertIsNotNone(resolved_inc.approval_request)
        self.assertEqual(len(resolved_inc.plans), 3)

        # Phase 2: Human Sign-off and Tool Execution
        final_inc = supervisor.execute_approved_plan(
            incident_id=resolved_inc.id,
            plan_id=resolved_inc.plans[0].id,
            decision="APPROVE",
            approved_by="COO - Test Key",
            notes="Authorized test execution"
        )
        self.assertEqual(final_inc.status, IncidentStatus.RESOLVED)
        for act in final_inc.plans[0].actions:
            self.assertEqual(act.status, ActionStatus.EXECUTED)


if __name__ == "__main__":
    print("=" * 70)
    print("⚡ RUNNING COGNISPHERE 2036 AUTOMATED EVALUATION & TEST SUITE")
    print("=" * 70)
    suite = unittest.TestLoader().loadTestsFromTestCase(TestCogniSphereIntegrity)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
