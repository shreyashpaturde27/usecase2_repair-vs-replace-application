"""Verify exact reference cases C-2001, C-2002, and C-2003 from the PDF brief."""

import pytest
from app.schemas import ServiceCaseRequest, PartItem
from app.policy_engine import evaluate_policy


def test_reference_case_c2001():
    """Example 1: C-2001
    Expected:
      decision: repair
      estimated_repair_cost: 8150.0
      confidence: 0.9
      reason: Out of warranty, repair cost 23% of replacement, age within 70% of expected life: rule D2.
    """
    case = ServiceCaseRequest(
        case_id="C-2001",
        product_category="washing_machine",
        product_age_months=30,
        purchase_price=38000,
        replacement_price=36000,
        warranty_status="out_of_warranty",
        fault_category="motor_or_drive",
        parts=[
            PartItem(
                sku="WM-MTR-114",
                description="Drive motor",
                price=6200,
                lead_time_days=4,
            )
        ],
        labour_hours=1.5,
        labour_rate_per_hour=900,
        technician_travel_minutes=40,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="drum does not turn, motor hums",
    )

    response = evaluate_policy(case)

    assert response.case_id == "C-2001"
    assert response.decision == "repair"
    assert response.estimated_repair_cost == 8150.0
    assert response.confidence == 0.9
    assert "rule D2" in response.reason
    assert "repair cost 23% of replacement" in response.reason
    assert "age within 70% of expected life" in response.reason


def test_reference_case_c2002():
    """Example 2: C-2002
    Expected:
      decision: replace
      estimated_repair_cost: 16675.0
      confidence: 0.85
      reason: In warranty and part lead time 28 days exceeds the 21-day limit: rule D1b.
    """
    case = ServiceCaseRequest(
        case_id="C-2002",
        product_category="refrigerator",
        product_age_months=8,
        purchase_price=52000,
        replacement_price=49000,
        warranty_status="in_warranty",
        fault_category="not_cooling",
        parts=[
            PartItem(
                sku="RF-CMP-220",
                description="Compressor",
                price=14500,
                lead_time_days=28,
            )
        ],
        labour_hours=2.0,
        labour_rate_per_hour=900,
        technician_travel_minutes=25,
        prior_repairs_12m=0,
        customer_sentiment="negative",
        symptom_text="fridge warm for 3 days, food spoiled",
    )

    response = evaluate_policy(case)

    assert response.case_id == "C-2002"
    assert response.decision == "replace"
    assert response.estimated_repair_cost == 16675.0
    assert response.confidence == 0.85
    assert response.reason == "In warranty and part lead time 28 days exceeds the 21-day limit: rule D1b."


def test_reference_case_c2003():
    """Example 3: C-2003
    Expected:
      decision: escalate
      estimated_repair_cost: null
      confidence: 0.7
      reason: Two prior repairs with negative sentiment (rule D5) and part price missing; cannot cost the repair.
    """
    case = ServiceCaseRequest(
        case_id="C-2003",
        product_category="dishwasher",
        product_age_months=50,
        purchase_price=41000,
        replacement_price=None,
        warranty_status="extended",
        fault_category="water_leak",
        parts=[
            PartItem(
                sku="DW-PMP-031",
                description="Drain pump",
                price=None,
                lead_time_days=6,
            )
        ],
        labour_hours=1.0,
        labour_rate_per_hour=900,
        technician_travel_minutes=70,
        prior_repairs_12m=2,
        customer_sentiment="negative",
        symptom_text="third leak this year, I want this sorted or taken away",
    )

    response = evaluate_policy(case)

    assert response.case_id == "C-2003"
    assert response.decision == "escalate"
    assert response.estimated_repair_cost is None
    assert response.confidence == 0.7
    assert response.reason == (
        "Two prior repairs with negative sentiment (rule D5) and part price missing; cannot cost the repair."
    )
