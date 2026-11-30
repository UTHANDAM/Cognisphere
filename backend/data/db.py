"""
db.py - SQLite WAL Persistence Layer & Enterprise Mock Supply Chain Knowledge Store.
Provides atomic state storage, supplier directories, BOM structures, and SOP documents.
"""

import sqlite3
import json
import os
import hashlib
from datetime import datetime
from typing import Dict, Any, List, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "cognisphere.db")


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Incidents table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS incidents (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL,
        severity TEXT NOT NULL,
        status TEXT NOT NULL,
        facility_location TEXT NOT NULL,
        data_json TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    # Audit Blocks table (Immutable Cryptographic SHA-256 Ledger)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_blocks (
        block_index INTEGER PRIMARY KEY AUTOINCREMENT,
        incident_id TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        actor TEXT NOT NULL,
        event_type TEXT NOT NULL,
        payload_hash TEXT NOT NULL,
        previous_hash TEXT NOT NULL,
        block_hash TEXT NOT NULL,
        details_json TEXT NOT NULL
    );
    """)

    # Suppliers table (Enterprise Roster)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS suppliers (
        supplier_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        location TEXT NOT NULL,
        component_types TEXT NOT NULL,
        lead_time_days INTEGER NOT NULL,
        unit_cost_inr REAL NOT NULL,
        reliability_score REAL NOT NULL,
        iso_certified BOOLEAN NOT NULL,
        contact_email TEXT NOT NULL
    );
    """)

    # Production Work Orders & BOM
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS work_orders (
        work_order_id TEXT PRIMARY KEY,
        assembly_line TEXT NOT NULL,
        product_name TEXT NOT NULL,
        customer_name TEXT NOT NULL,
        units_demanded INTEGER NOT NULL,
        sla_deadline TEXT NOT NULL,
        critical_components TEXT NOT NULL,
        daily_downtime_penalty_inr REAL NOT NULL
    );
    """)

    # Component Inventory
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        component_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        current_stock INTEGER NOT NULL,
        minimum_buffer INTEGER NOT NULL,
        daily_consumption INTEGER NOT NULL,
        primary_supplier_id TEXT NOT NULL
    );
    """)

    # Seed data if empty
    cursor.execute("SELECT COUNT(*) FROM suppliers;")
    if cursor.fetchone()[0] == 0:
        seed_mock_data(cursor)

    conn.commit()
    conn.close()


def seed_mock_data(cursor: sqlite3.Cursor):
    # Seed Suppliers
    suppliers = [
        ("SUP-PUN-01", "Precision Castings Ltd", "Chakan Industrial Zone, Pune", "COMP-BRG-402, COMP-SHFT-108", 4, 1850.0, 0.98, 1, "ops@precisioncastings.in"),
        ("SUP-IND-02", "Malwa High-Tech Precision", "Sector 3, Pithampur Auto Cluster, Indore", "COMP-BRG-402, COMP-BUSH-204", 1, 2150.0, 0.96, 1, "expedite@malwatech.in"),
        ("SUP-CHN-03", "Southern Microelectronics Corp", "Sriperumbudur, Chennai", "COMP-MCU-901, COMP-SNS-502", 5, 4200.0, 0.94, 1, "supply@southernmicro.com"),
        ("SUP-BLR-04", "Vanguard Sensors & Actuators", "Peenya Industrial Area, Bengaluru", "COMP-MCU-901, COMP-ACT-301", 2, 4750.0, 0.97, 1, "orders@vanguardsensors.in"),
        ("SUP-DEL-05", "Apex Fasteners & Hardware", "Manesar, Gurugram", "COMP-FST-019, COMP-BRG-402", 3, 1920.0, 0.89, 0, "sales@apexhardware.in")
    ]
    cursor.executemany("""
    INSERT INTO suppliers (supplier_id, name, location, component_types, lead_time_days, unit_cost_inr, reliability_score, iso_certified, contact_email)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, suppliers)

    # Seed Work Orders
    work_orders = [
        ("WO-IND-801", "Assembly Line 2 (Indore)", "Electronic Power Steering (EPS) Units", "Mahindra Auto OEM", 450, "2026-12-05T18:00:00", "COMP-BRG-402, COMP-MCU-901", 350000.0),
        ("WO-IND-802", "Assembly Line 1 (Indore)", "EV Drive Inverter Sub-Assemblies", "Tata Motors Commercial", 300, "2026-12-04T12:00:00", "COMP-MCU-901, COMP-SNS-502", 480000.0),
        ("WO-IND-803", "Assembly Line 3 (Indore)", "Industrial High-Torque Gearboxes", "Bharat Heavy Electricals", 120, "2026-12-08T18:00:00", "COMP-SHFT-108, COMP-BRG-402", 220000.0)
    ]
    cursor.executemany("""
    INSERT INTO work_orders (work_order_id, assembly_line, product_name, customer_name, units_demanded, sla_deadline, critical_components, daily_downtime_penalty_inr)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """, work_orders)

    # Seed Inventory
    inventory = [
        ("COMP-BRG-402", "Grade-A High-Speed Tapered Roller Bearing", 180, 500, 120, "SUP-PUN-01"),
        ("COMP-MCU-901", "Automotive-Grade 32-bit Microcontroller IC", 410, 400, 95, "SUP-CHN-03"),
        ("COMP-SHFT-108", "Precision Forged Transmission Shaft", 620, 300, 60, "SUP-PUN-01"),
        ("COMP-SNS-502", "Hall-Effect Dual Torque Sensor", 290, 200, 50, "SUP-CHN-03")
    ]
    cursor.executemany("""
    INSERT INTO inventory (component_id, name, current_stock, minimum_buffer, daily_consumption, primary_supplier_id)
    VALUES (?, ?, ?, ?, ?, ?);
    """, inventory)


# Genesis Block for Cryptographic Audit Ledger
GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"


def append_audit_block(incident_id: str, actor: str, event_type: str, details: Dict[str, Any]) -> Dict[str, Any]:
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT block_hash FROM audit_blocks ORDER BY block_index DESC LIMIT 1;")
    row = cursor.fetchone()
    previous_hash = row[0] if row else GENESIS_HASH

    timestamp = datetime.utcnow().isoformat()
    details_str = json.dumps(details, sort_keys=True)
    payload_hash = hashlib.sha256(details_str.encode('utf-8')).hexdigest()

    block_data = f"{previous_hash}{incident_id}{timestamp}{actor}{event_type}{payload_hash}"
    block_hash = hashlib.sha256(block_data.encode('utf-8')).hexdigest()

    cursor.execute("""
    INSERT INTO audit_blocks (incident_id, timestamp, actor, event_type, payload_hash, previous_hash, block_hash, details_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """, (incident_id, timestamp, actor, event_type, payload_hash, previous_hash, block_hash, details_str))

    conn.commit()
    block_index = cursor.lastrowid
    conn.close()

    return {
        "block_index": block_index,
        "incident_id": incident_id,
        "timestamp": timestamp,
        "actor": actor,
        "event_type": event_type,
        "payload_hash": payload_hash,
        "previous_hash": previous_hash,
        "block_hash": block_hash,
        "details": details
    }


def get_audit_trail(incident_id: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    if incident_id:
        cursor.execute("SELECT * FROM audit_blocks WHERE incident_id = ? ORDER BY block_index ASC;", (incident_id,))
    else:
        cursor.execute("SELECT * FROM audit_blocks ORDER BY block_index DESC LIMIT 50;")
    rows = cursor.fetchall()
    conn.close()

    result = []
    for r in rows:
        result.append({
            "block_index": r["block_index"],
            "incident_id": r["incident_id"],
            "timestamp": r["timestamp"],
            "actor": r["actor"],
            "event_type": r["event_type"],
            "payload_hash": r["payload_hash"],
            "previous_hash": r["previous_hash"],
            "block_hash": r["block_hash"],
            "details": json.loads(r["details_json"])
        })
    return result


def query_supplier(supplier_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM suppliers WHERE supplier_id = ?;", (supplier_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def search_suppliers_for_component(component_id: str) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM suppliers WHERE component_types LIKE ?;", (f"%{component_id}%",))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_inventory_for_component(component_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM inventory WHERE component_id = ?;", (component_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def get_affected_work_orders(component_id: str) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM work_orders WHERE critical_components LIKE ?;", (f"%{component_id}%",))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]
