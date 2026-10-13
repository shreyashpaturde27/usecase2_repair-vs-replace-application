"""Regression tests for the five findings identified in the QA audit."""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.schemas import ServiceCaseRequest, PartItem
from app.policy_engine import evaluate_policy
from app.safety_checks import detect_safety_hazard, detect_field_contradiction

client = TestClient(app)


# ----------------------------------------------------------------------
# Finding 1: D3 (Travel) vs D1b Precedence
# ----------------------------------------------------------------------
def test_d3_precedence_over_d1b():
    """When both D3 conditions (travel > 120 mins, cost > 40%) and D1b (lead time > 21)
    are satisfied, D3 must take precedence per D6.
    """
    case = ServiceCaseRequest(
        case_id="REG-D3-PREC",
        product_category="refrigerator",
        product_age_months=6,
        purchase_price=50000,
        replacement_price=50000,
        warranty_status="in_warranty",
        fault_category="not_cooling",
        parts=[PartItem(sku="P1", description="Compressor", price=25000, lead_time_days=25)],
        labour_hours=2.0,
        labour_rate_per_hour=900,
        technician_travel_minutes=150,  # > 120 mins
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="fridge warm for 3 days",
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    assert "rule D3" in res.reason
    assert "rule D1b" not in res.reason


def test_d1b_settles_when_replacement_price_is_null():
    """Under D1b, replacement is recommended regardless of cost, so it settles
    even when replacement_price is null.
    """
    case = ServiceCaseRequest(
        case_id="REG-D1B-NO-REPL",
        product_category="refrigerator",
        product_age_months=6,
        purchase_price=50000,
        replacement_price=None,  # Missing replacement price
        warranty_status="in_warranty",
        fault_category="not_cooling",
        parts=[PartItem(sku="P1", description="Compressor", price=10000, lead_time_days=25)],
        labour_hours=1.0,
        labour_rate_per_hour=900,
        technician_travel_minutes=20,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="fridge warm",
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    assert "rule D1b" in res.reason
    assert res.estimated_repair_cost is not None


# ----------------------------------------------------------------------
# Finding 2: Safety Hazard Negations & Figurative Words
# ----------------------------------------------------------------------
def test_safety_hazard_negation_not_escalated():
    """Explicitly negated hazard terms should not trigger safety escalation."""
    negated_cases = [
        "no smoke observed, unit just stopped working",
        "no sparks or fire seen",
        "without smoke or burning smell",
        "never caught fire, just motor humming",
        "checked and no gas smell detected",
        "no electric shock reported",
    ]
    for text in negated_cases:
        assert detect_safety_hazard(text) is None, f"Failed for text: {text}"


def test_figurative_shocked_not_escalated():
    """Figurative emotional 'shocked' should not be detected as electric shock."""
    assert detect_safety_hazard("customer was shocked at how loud the motor was") is None
    assert detect_safety_hazard("shocked by the sudden breakdown") is None


def test_genuine_safety_hazards_preserved():
    """Genuine safety hazards must still be detected reliably."""
    genuine_cases = [
        ("heavy smoke coming from the motor", "smoke"),
        ("sparks flying from control panel", "sparks"),
        ("strong gas smell around the oven", "gas smell"),
        ("user received an electric shock when touching door", "electric shock"),
        ("unit caught fire briefly", "caught fire"),
        ("no sparks, but lots of smoke billowing", "smoke"),  # mixed negated + genuine
    ]
    for text, expected_term in genuine_cases:
        detected = detect_safety_hazard(text)
        assert detected is not None, f"Failed to detect hazard in: {text}"
        assert detected in text.lower()


# ----------------------------------------------------------------------
# Finding 3: Rule D2 Missing Product Age Boundaries
# ----------------------------------------------------------------------
def test_d2_missing_age_replaces_when_cost_exceeds_50_percent():
    """If repair cost > 50% of replacement price, D2 requires replace regardless
    of product age, so missing age does not trigger an escalation.
    """
    case = ServiceCaseRequest(
        case_id="REG-D2-HIGH-COST-NO-AGE",
        product_category="washing_machine",
        product_age_months=None,  # Missing age
        purchase_price=30000,
        replacement_price=30000,
        warranty_status="out_of_warranty",
        fault_category="motor_or_drive",
        parts=[PartItem(sku="P1", description="Motor", price=25000, lead_time_days=4)],
        labour_hours=1.0,
        labour_rate_per_hour=900,
        technician_travel_minutes=0,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="motor hums",
    )
    res = evaluate_policy(case)
    # Cost = 25900 (86% of 30000 > 50%) -> replace under D2
    assert res.decision == "replace"
    assert "rule D2" in res.reason


def test_d2_missing_age_escalates_when_cost_within_50_percent():
    """If repair cost <= 50%, recommending repair depends on verifying age <= 70%,
    so missing age must escalate per D5.
    """
    case = ServiceCaseRequest(
        case_id="REG-D2-LOW-COST-NO-AGE",
        product_category="washing_machine",
        product_age_months=None,  # Missing age
        purchase_price=30000,
        replacement_price=30000,
        warranty_status="out_of_warranty",
        fault_category="motor_or_drive",
        parts=[PartItem(sku="P1", description="Belt", price=2000, lead_time_days=4)],
        labour_hours=1.0,
        labour_rate_per_hour=900,
        technician_travel_minutes=0,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="motor hums",
    )
    res = evaluate_policy(case)
    # Cost = 2900 (9.6% <= 50%), but age is unknown -> escalate
    assert res.decision == "escalate"
    assert "Product age is null" in res.reason


# ----------------------------------------------------------------------
# Finding 4: Contradiction Exclusions for Catch-All Categories
# ----------------------------------------------------------------------
def test_installation_and_other_no_false_contradiction():
    """'installation_or_setup' and 'other' must not falsely trigger contradiction."""
    is_contra, _ = detect_field_contradiction(
        declared_fault_category="installation_or_setup",
        symptom_text="installation unlevel causing loud noise during spin",
    )
    assert is_contra is False

    is_contra2, _ = detect_field_contradiction(
        declared_fault_category="other",
        symptom_text="general checkup, noticed small puddle",
    )
    assert is_contra2 is False


def test_genuine_contradiction_preserved():
    """Contradiction between specific categories (e.g. not_cooling with door close issue)
    must still trigger.
    """
    is_contra, reason = detect_field_contradiction(
        declared_fault_category="not_cooling",
        symptom_text="the door will not close properly",
    )
    assert is_contra is True
    assert "door will not close" in reason


def test_negated_symptom_not_flagged_as_contradiction():
    """Text stating 'no water leak' should not contradict a no_power category."""
    is_contra, _ = detect_field_contradiction(
        declared_fault_category="no_power",
        symptom_text="machine does not turn on, no water leak seen",
    )
    assert is_contra is False


# ----------------------------------------------------------------------
# Finding 5: Incomplete Inputs in API
# ----------------------------------------------------------------------
def test_api_handles_null_parts():
    """Payload with parts: null should be accepted and evaluated as zero parts."""
    payload = {
        "case_id": "NULL-PARTS-1",
        "product_category": "microwave",
        "product_age_months": 10,
        "purchase_price": 5000,
        "replacement_price": 5000,
        "warranty_status": "in_warranty",
        "fault_category": "control_panel_or_display",
        "parts": None,  # Explicitly null
        "labour_hours": 0.5,
        "labour_rate_per_hour": 500,
        "technician_travel_minutes": 10,
        "prior_repairs_12m": 0,
        "customer_sentiment": "neutral",
        "symptom_text": "display blank",
    }
    response = client.post("/decide", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "repair"
    # Cost = labour (250) + travel (83.33) = 333.33
    assert data["estimated_repair_cost"] == 333.33


def test_api_handles_null_labour_rate_by_escalating():
    """Payload with labour_rate_per_hour: null cannot be costed and must escalate per D5."""
    payload = {
        "case_id": "NULL-RATE-1",
        "product_category": "microwave",
        "product_age_months": 10,
        "purchase_price": 5000,
        "replacement_price": 5000,
        "warranty_status": "in_warranty",
        "fault_category": "control_panel_or_display",
        "parts": [],
        "labour_hours": 1.0,
        "labour_rate_per_hour": None,  # Missing rate
        "technician_travel_minutes": 0,
        "prior_repairs_12m": 0,
        "customer_sentiment": "neutral",
        "symptom_text": "display blank",
    }
    response = client.post("/decide", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "escalate"
    assert data["estimated_repair_cost"] is None


def test_api_rejects_malformed_syntax_with_http_422():
    """Completely invalid payload (missing case_id or invalid types) must still return 422."""
    response = client.post("/decide", json={"invalid_field": 123})
    assert response.status_code == 422


# ----------------------------------------------------------------------
# Fix 1 & 2 Regressions: D2 Age Override & Unknown Warranty Null Age
# ----------------------------------------------------------------------
def test_d2_age_exceeds_70_percent_replaces_even_if_replacement_price_is_null():
    """T-038 scenario: Out-of-warranty washing machine with age 110 months (> 70% of 120m)
    must replace under D2 even when replacement_price is null.
    """
    case = ServiceCaseRequest(
        case_id="T-038-REG",
        product_category="washing_machine",
        product_age_months=110,
        purchase_price=40000,
        replacement_price=None,  # Null replacement price
        warranty_status="out_of_warranty",
        fault_category="motor_or_drive",
        parts=[PartItem(sku="P1", description="Motor", price=5000, lead_time_days=4)],
        labour_hours=1.5,
        labour_rate_per_hour=900,
        technician_travel_minutes=40,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="fan motor stuck",
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    assert "rule D2" in res.reason
    assert "exceeds 70% of expected life" in res.reason
    assert res.estimated_repair_cost == 6950.0


def test_unknown_warranty_with_null_age_escalates():
    """T-028 scenario: Unknown warranty with null product age cannot determine
    whether age is over 24 months, so it must escalate to human review under D5.
    """
    case = ServiceCaseRequest(
        case_id="T-028-REG",
        product_category="washing_machine",
        product_age_months=None,  # Null age
        purchase_price=44021,
        replacement_price=40000,
        warranty_status="unknown",
        fault_category="motor_or_drive",
        parts=[PartItem(sku="P1", description="Motor", price=10050.0, lead_time_days=4)],
        labour_hours=1.5,
        labour_rate_per_hour=900,
        technician_travel_minutes=40,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="fan motor stuck",
    )
    res = evaluate_policy(case)
    assert res.decision == "escalate"
    assert "rule D5" in res.reason
    assert "Unknown warranty status with null product age" in res.reason
    assert res.estimated_repair_cost == 12000.0

