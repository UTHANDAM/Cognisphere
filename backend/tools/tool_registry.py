"""
tool_registry.py - Sandboxed Execution Environment for CogniSphere 2036.
Connects agents to ERP, Logistics, and CRM systems with strict authorization boundaries.
Transparently labels every execution as LIVE or SANDBOX.
"""

from typing import Dict, Any, List, Optional
import uuid
import datetime
from models.schemas import ExecutionMode, ActionStatus, ActionItem


class ToolRegistry:
    def __init__(self):
        self.execution_log: List[Dict[str, Any]] = []

    def execute_action(
        self,
        action: ActionItem,
        incident_id: str,
        is_human_authorized: bool = False,
        authorized_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes an action with strict policy checking.
        If the action is high-impact, it MUST have verified human authorization.
        """
        action_type = action.action_type
        payload = action.payload

        if action.is_high_impact and not is_human_authorized:
            error_msg = f"SECURITY_BLOCK: Action '{action_type}' is HIGH-IMPACT and requires human approval."
            return {
                "status": "BLOCKED",
                "success": False,
                "error": error_msg,
                "mode": ExecutionMode.SANDBOX.value,
                "timestamp": datetime.datetime.utcnow().isoformat()
            }

        # Route to appropriate tool handler
        if action_type == "ISSUE_PURCHASE_ORDER":
            result = self._execute_erp_purchase_order(payload, authorized_by)
        elif action_type == "REROUTE_CARRIER":
            result = self._execute_carrier_reroute(payload, authorized_by)
        elif action_type == "NOTIFY_CUSTOMER":
            result = self._execute_customer_notification(payload, authorized_by)
        elif action_type == "ADJUST_SAFETY_STOCK":
            result = self._execute_inventory_adjustment(payload, authorized_by)
        else:
            result = {
                "status": "UNKNOWN_ACTION",
                "success": False,
                "error": f"Tool '{action_type}' not registered in sandbox.",
                "mode": ExecutionMode.SANDBOX.value
            }

        result["incident_id"] = incident_id
        result["action_id"] = action.id
        result["timestamp"] = datetime.datetime.utcnow().isoformat()
        self.execution_log.append(result)
        return result

    def _execute_erp_purchase_order(self, payload: Dict[str, Any], authorized_by: Optional[str]) -> Dict[str, Any]:
        po_number = f"PO-IND-{uuid.uuid4().hex[:6].upper()}"
        vendor_id = payload.get("vendor_id", "SUP-IND-02")
        vendor_name = payload.get("vendor_name", "Malwa High-Tech Precision, Indore")
        component_id = payload.get("component_id", "COMP-BRG-402")
        quantity = payload.get("quantity", 350)
        unit_price = payload.get("unit_price_inr", 2150.0)
        total_inr = quantity * unit_price

        return {
            "status": "EXECUTED",
            "success": True,
            "tool": "ERP_CONNECTOR_V4 (SAP/Tally Interface)",
            "mode": ExecutionMode.SANDBOX.value,
            "po_number": po_number,
            "vendor": vendor_name,
            "component_id": component_id,
            "units_ordered": quantity,
            "total_value_inr": total_inr,
            "authorized_by": authorized_by or "SYSTEM_AUTONOMOUS_LOW_RISK",
            "dispatch_eta": "18 Hours (Local Express Courier)",
            "message": f"Successfully created Purchase Order {po_number} for ₹{total_inr:,.2f} INR."
        }

    def _execute_carrier_reroute(self, payload: Dict[str, Any], authorized_by: Optional[str]) -> Dict[str, Any]:
        waybill = f"WB-{uuid.uuid4().hex[:8].upper()}"
        carrier = payload.get("carrier_name", "BlueDart Apex Express Freight")
        origin = payload.get("origin", "Pithampur Sector 3")
        destination = payload.get("destination", "Assembly Plant 2, Indore")
        priority = payload.get("priority", "CRITICAL_GREEN_CORRIDOR")

        return {
            "status": "EXECUTED",
            "success": True,
            "tool": "LOGISTICS_TELEMATICS_GATEWAY",
            "mode": ExecutionMode.SANDBOX.value,
            "waybill_number": waybill,
            "carrier": carrier,
            "route": f"{origin} -> {destination}",
            "transit_priority": priority,
            "expected_delivery": "Tomorrow 08:30 AM IST",
            "message": f"Dispatched electronic waypoint reroute {waybill} to {carrier}."
        }

    def _execute_customer_notification(self, payload: Dict[str, Any], authorized_by: Optional[str]) -> Dict[str, Any]:
        customer = payload.get("customer_name", "Mahindra Auto OEM (Chakan Plant)")
        sla_impact = payload.get("sla_impact", "Zero downtime; schedule preserved via local expedited lot.")

        return {
            "status": "EXECUTED",
            "success": True,
            "tool": "ENTERPRISE_CRM_DISPATCHER",
            "mode": ExecutionMode.SANDBOX.value,
            "recipient": customer,
            "channel": "EDI_SECURE_CHANNEL + AUTOMATED_EXECUTIVE_ADVISORY",
            "advisory_status": "PROACTIVE_CONFIRMED",
            "sla_impact": sla_impact,
            "message": f"Delivered proactive schedule compliance advisory to {customer}."
        }

    def _execute_inventory_adjustment(self, payload: Dict[str, Any], authorized_by: Optional[str]) -> Dict[str, Any]:
        component_id = payload.get("component_id", "COMP-BRG-402")
        allocated_units = payload.get("allocated_units", 150)

        return {
            "status": "EXECUTED",
            "success": True,
            "tool": "WAREHOUSE_WMS_CONTROLLER",
            "mode": ExecutionMode.SANDBOX.value,
            "component_id": component_id,
            "allocated_units": allocated_units,
            "status": "SAFETY_BUFFER_ALLOCATED",
            "message": f"Rebalanced warehouse buffer: {allocated_units} units dedicated to WO-IND-801."
        }


# Global Singleton Registry
tools = ToolRegistry()
