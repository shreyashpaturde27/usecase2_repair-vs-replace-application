"""Comprehensive edge cases, numerical boundaries, and offline verification."""

import pytest
from app.schemas import ServiceCaseRequest, PartItem
from app.policy_engine import evaluate_policy
from app.constants import EXPECTED_LIFE_YEARS


def test_d1b_lead_time_exact_boundary():
    # Exactly 21 days: D1b specifies "over 21 days", so 21 days must NOT trigger D1b
    case_21 = ServiceCaseRequest(
        case_id="BOUND-21",
        product_category="refrigerator",
        product_age_months=6,
        purchase_price=50000,
        replacement_price=50000,
        warranty_status="in_warranty",
        fault_category="not_cooling",
        parts=[PartItem(sku="P-1", description="Part", price=1000, lead_time_days=21)],
        labour_hours=1.0,
        labour_rate_per_hour=500,
        technician_travel_minutes=0,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="fridge warm for 3 days, food spoiled",
    )
    res_21 = evaluate_policy(case_21)
    # Cost = 1500 (3% of 50000) -> D1a repair
    assert res_21.decision == "repair"
    assert "rule D1a" in res_21.reason

    # 22 days: strictly over 21 days -> D1b triggers replace
    case_22 = case_21.model_copy(
        update={"parts": [PartItem(sku="P-1", description="Part", price=1000, lead_time_days=22)]}
    )
    res_22 = evaluate_policy(case_22)
    assert res_22.decision == "replace"
    assert "rule D1b" in res_22.reason


def test_d3_travel_minutes_exact_boundary():
    # D3 specifies: "technician travel is over 120 minutes and repair cost is over 40%"
    # 120 minutes is not over 120 -> D3 does not trigger
    # Cost: Part 4000 + Labour 500 + Travel (120/60)*500 = 5500. Replacement: 10000 (55% > 40%)
    case_120 = ServiceCaseRequest(
        case_id="TRAVEL-120",
        product_category="washing_machine",
        product_age_months=12,
        purchase_price=10000,
        replacement_price=10000,
        warranty_status="in_warranty",
        fault_category="motor_or_drive",
        parts=[PartItem(sku="P-1", description="Motor", price=4000, lead_time_days=5)],
        labour_hours=1.0,
        labour_rate_per_hour=500,
        technician_travel_minutes=120,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="motor hums",
    )
    res_120 = evaluate_policy(case_120)
    # Since in_warranty and travel is <= 120, D3 does NOT trigger. D1a cost ratio 55% <= 60% -> repair!
    assert res_120.decision == "repair"
    assert "rule D1a" in res_120.reason

    # 121 minutes: over 120 -> D3 triggers replace
    case_121 = case_120.model_copy(update={"technician_travel_minutes": 121})
    res_121 = evaluate_policy(case_121)
    assert res_121.decision == "replace"
    assert "rule D3" in res_121.reason


def test_d4_unknown_warranty_age_boundary():
    # D4: "over 24 months is out_of_warranty, otherwise in_warranty"
    # Exactly 24 months -> in_warranty
    case_24 = ServiceCaseRequest(
        case_id="D4-24",
        product_category="washing_machine",
        product_age_months=24,
        purchase_price=20000,
        replacement_price=20000,
        warranty_status="unknown",
        fault_category="motor_or_drive",
        parts=[PartItem(sku="P-1", description="Part", price=1000, lead_time_days=2)],
        labour_hours=1.0,
        labour_rate_per_hour=500,
        technician_travel_minutes=0,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="motor hums",
    )
    res_24 = evaluate_policy(case_24)
    assert "rule D1a" in res_24.reason

    # 25 months -> out_of_warranty
    case_25 = case_24.model_copy(update={"product_age_months": 25})
    res_25 = evaluate_policy(case_25)
    assert "rule D2" in res_25.reason


def test_d2_exact_at_most_boundary():
    # D2: "repair if repair cost is at most 50 percent ... and product age is at most 70 percent"
    # Dishwasher: 9 years = 108 months. 70% of 108 = 75.6 months.
    # Exactly 50% cost: Replacement = 10000, Cost = 5000. Age = 50 months (<= 75.6)
    case_exact = ServiceCaseRequest(
        case_id="D2-EXACT",
        product_category="dishwasher",
        product_age_months=50,
        purchase_price=10000,
        replacement_price=10000,
        warranty_status="out_of_warranty",
        fault_category="drainage_or_blockage",
        parts=[PartItem(sku="P-1", description="Pump", price=4500, lead_time_days=5)],
        labour_hours=1.0,
        labour_rate_per_hour=500,
        technician_travel_minutes=0,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="standing water in tub, not draining",
    )
    res = evaluate_policy(case_exact)
    # Cost = 4500 + 500 = 5000 (exactly 50.0%) -> satisfies "at most 50 percent" -> repair!
    assert res.decision == "repair"
    assert "rule D2" in res.reason


def test_extended_warranty_treated_as_in_warranty():
    case_ext = ServiceCaseRequest(
        case_id="EXT-1",
        product_category="water_heater",
        product_age_months=40,
        purchase_price=20000,
        replacement_price=20000,
        warranty_status="extended",
        fault_category="not_heating",
        parts=[PartItem(sku="P-1", description="Element", price=2000, lead_time_days=5)],
        labour_hours=1.0,
        labour_rate_per_hour=500,
        technician_travel_minutes=0,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="cold water, not heating",
    )
    res = evaluate_policy(case_ext)
    assert res.decision == "repair"
    assert "rule D1a" in res.reason


def test_prior_repairs_negative_sentiment_boundary():
    # 1 prior repair with negative sentiment does NOT escalate under D5
    case_1 = ServiceCaseRequest(
        case_id="REP-1",
        product_category="microwave",
        product_age_months=12,
        purchase_price=10000,
        replacement_price=10000,
        warranty_status="in_warranty",
        fault_category="not_heating",
        parts=[PartItem(sku="P-1", description="Diode", price=500, lead_time_days=2)],
        labour_hours=1.0,
        labour_rate_per_hour=500,
        technician_travel_minutes=0,
        prior_repairs_12m=1,
        customer_sentiment="negative",
        symptom_text="element cold, not heating",
    )
    res_1 = evaluate_policy(case_1)
    assert res_1.decision == "repair"  # Does not escalate

    # 2 prior repairs with neutral sentiment does NOT escalate under D5
    case_2_neutral = case_1.model_copy(update={"prior_repairs_12m": 2, "customer_sentiment": "neutral"})
    res_2_neutral = evaluate_policy(case_2_neutral)
    assert res_2_neutral.decision == "repair"  # Does not escalate

    # 2 prior repairs with negative sentiment DOES escalate under D5
    case_2_negative = case_1.model_copy(update={"prior_repairs_12m": 2, "customer_sentiment": "negative"})
    res_2_negative = evaluate_policy(case_2_negative)
    assert res_2_negative.decision == "escalate"
    assert "rule D5" in res_2_negative.reason
