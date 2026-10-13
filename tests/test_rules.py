"""Unit tests for Policy Rules D1a, D1b, D2, D3, D4, D5, D6."""

import pytest
from app.schemas import ServiceCaseRequest, PartItem
from app.policy_engine import evaluate_policy


def base_case(**kwargs) -> ServiceCaseRequest:
    defaults = {
        "case_id": "TEST-01",
        "product_category": "washing_machine",
        "product_age_months": 24,
        "purchase_price": 30000.0,
        "replacement_price": 30000.0,
        "warranty_status": "in_warranty",
        "fault_category": "drainage_or_blockage",
        "parts": [
            PartItem(sku="SKU-1", description="Pump", price=2000.0, lead_time_days=5)
        ],
        "labour_hours": 1.0,
        "labour_rate_per_hour": 500.0,
        "technician_travel_minutes": 30,
        "prior_repairs_12m": 0,
        "customer_sentiment": "neutral",
        "symptom_text": "washer not draining, water standing in drum",
    }
    defaults.update(kwargs)
    return ServiceCaseRequest(**defaults)


# -------------------------------------------------------------
# D1a Tests
# -------------------------------------------------------------
def test_d1a_in_warranty_repair_within_60_percent():
    # Cost = 2000 + 500 + 250 = 2750. Replacement = 10000. Ratio = 27.5% <= 60%
    case = base_case(
        warranty_status="in_warranty",
        replacement_price=10000.0,
    )
    res = evaluate_policy(case)
    assert res.decision == "repair"
    assert "rule D1a" in res.reason


def test_d1a_in_warranty_replace_exceeds_60_percent():
    # Cost = 7000 + 500 + 250 = 7750. Replacement = 10000. Ratio = 77.5% > 60%
    case = base_case(
        warranty_status="in_warranty",
        replacement_price=10000.0,
        parts=[PartItem(sku="SKU-1", description="Motor", price=7000.0, lead_time_days=5)],
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    assert "rule D1a" in res.reason


# -------------------------------------------------------------
# D1b Tests
# -------------------------------------------------------------
def test_d1b_in_warranty_replace_lead_time_exceeds_21_days():
    # Part lead time = 22 days (> 21), cost is tiny (100) -> replace regardless of cost
    case = base_case(
        warranty_status="in_warranty",
        replacement_price=10000.0,
        parts=[PartItem(sku="SKU-1", description="Valve", price=100.0, lead_time_days=22)],
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    assert "rule D1b" in res.reason
    assert res.confidence == 0.85


# -------------------------------------------------------------
# D2 Tests (Out of warranty)
# -------------------------------------------------------------
def test_d2_out_of_warranty_repair_both_satisfied():
    # Washing machine: expected life 10 years (120 months). 70% is 84 months.
    # Age = 60 months (50% <= 70%). Replacement = 20000. Cost = 2750 (13.75% <= 50%).
    case = base_case(
        warranty_status="out_of_warranty",
        product_category="washing_machine",
        product_age_months=60,
        replacement_price=20000.0,
    )
    res = evaluate_policy(case)
    assert res.decision == "repair"
    assert "rule D2" in res.reason


def test_d2_out_of_warranty_replace_age_exceeds_70_percent():
    # Age = 90 months > 84 months (75% > 70%), cost is low (2750 <= 50%) -> replace
    case = base_case(
        warranty_status="out_of_warranty",
        product_category="washing_machine",
        product_age_months=90,
        replacement_price=20000.0,
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    assert "rule D2" in res.reason
    assert "exceeds 70% of expected life" in res.reason


def test_d2_out_of_warranty_replace_cost_exceeds_50_percent():
    # Age = 30 months (within 70%), Cost = 12750 > 50% of 20000 (63.75% > 50%) -> replace
    case = base_case(
        warranty_status="out_of_warranty",
        product_category="washing_machine",
        product_age_months=30,
        replacement_price=20000.0,
        parts=[PartItem(sku="SKU-1", description="Drum", price=12000.0, lead_time_days=5)],
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    assert "rule D2" in res.reason
    assert "exceeds 50% of replacement" in res.reason


# -------------------------------------------------------------
# D3 Tests (Travel)
# -------------------------------------------------------------
def test_d3_travel_over_120_mins_and_cost_over_40_percent():
    # Travel = 130 mins (> 120), Labour = 500/hr, travel cost = (130/60)*500 = 1083.33
    # Parts = 4000, Labour = 500. Total cost = 5583.33. Replacement = 10000 (55.8% > 40%)
    case = base_case(
        warranty_status="in_warranty",  # In warranty would normally be repair under D1a, but D3 overrides!
        replacement_price=10000.0,
        parts=[PartItem(sku="SKU-1", description="Motor", price=4000.0, lead_time_days=5)],
        technician_travel_minutes=130,
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    assert "rule D3" in res.reason


# -------------------------------------------------------------
# D4 Tests (Unknown warranty)
# -------------------------------------------------------------
def test_d4_unknown_warranty_over_24_months_treated_as_out_of_warranty():
    # Age = 30 months (> 24) -> treated as out_of_warranty. Confidence penalized.
    case = base_case(
        warranty_status="unknown",
        product_category="washing_machine",
        product_age_months=30,
        replacement_price=20000.0,
    )
    res = evaluate_policy(case)
    assert res.decision == "repair"
    # Base 0.90 - 0.15 = 0.75
    assert res.confidence == 0.75
    assert "rule D2" in res.reason


def test_d4_unknown_warranty_under_24_months_treated_as_in_warranty():
    # Age = 12 months (<= 24) -> treated as in_warranty. Confidence penalized.
    case = base_case(
        warranty_status="unknown",
        product_age_months=12,
        replacement_price=20000.0,
    )
    res = evaluate_policy(case)
    assert res.decision == "repair"
    assert res.confidence == 0.75
    assert "rule D1a" in res.reason


# -------------------------------------------------------------
# D5 Escalation Tests & D6 Precedence
# -------------------------------------------------------------
def test_d5_safety_hazard_overrides_everything():
    # Case has travel > 120 and in warranty, but text mentions 'smoke'
    case = base_case(
        technician_travel_minutes=150,
        symptom_text="smoke coming out of the control panel",
    )
    res = evaluate_policy(case)
    assert res.decision == "escalate"
    assert "rule D5" in res.reason
    assert "smoke" in res.reason


def test_d5_repeat_repairs_and_negative_sentiment():
    case = base_case(
        prior_repairs_12m=2,
        customer_sentiment="negative",
    )
    res = evaluate_policy(case)
    assert res.decision == "escalate"
    assert "rule D5" in res.reason


def test_d5_missing_replacement_price_when_dependent():
    # Out of warranty, missing replacement price
    case = base_case(
        warranty_status="out_of_warranty",
        replacement_price=None,
    )
    res = evaluate_policy(case)
    assert res.decision == "escalate"
    assert "Replacement price null" in res.reason
