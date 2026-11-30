# Operational Guideline: Customer Delivery Commitments & Downstream Downtime SLA
**Document ID:** SOP-OPS-SLA-08  
**Scope:** Pithampur & Dewas Industrial Corridors  

## 1. OEM Customer Tiering & Penalties
- **Tier 1 Strategic (Mahindra Auto OEM & Tata Motors Commercial):**
  - Contractual stoppage penalty: ₹35,000 to ₹50,000 INR per hour of delayed line feed (capped at ₹5,00,000/day).
  - Proactive advisory requirement: Customer must receive notification of schedule deviation within 4 hours of confirmed supplier transit anomaly.
- **Tier 2 Industrial (Bharat Heavy Electricals & Regional Heavy Machinery):**
  - Penalty rate: ₹25,000 INR per hour. Buffer tolerances: 24 hours.

## 2. Safety Buffer Stock Rules
- Critical Class-A Components (Microcontrollers, High-Speed Bearings): Minimum 3 days buffer stock (360 units for Bearings, 300 units for MCUs).
- When inventory drops below 1.5 days consumption, the system must trigger `LEVEL-2 EXPEDITE` mode immediately.
