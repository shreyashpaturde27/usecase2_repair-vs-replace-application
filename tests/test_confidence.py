"""Unit tests for confidence scoring and threshold penalties per D6."""

import pytest
from app.schemas import ServiceCaseRequest, PartItem
from app.policy_engine import evaluate_policy
from app.confidence import compute_confidence


def test_confidence_computation_base_and_penalties():
    # Base clear
    assert compute_confidence(0.90) == 0.90
    # Inferred warranty penalty (-0.15)
    assert compute_confidence(0.90, warranty_inferred=True) == 0.75
    # Near threshold penalty (-0.15)
    assert compute_confidence(0.90, near_threshold=True) == 0.75
    # Both penalties (-0.30)
    assert compute_confidence(0.90, warranty_inferred=True, near_threshold=True) == 0.60


def test_d1a_near_threshold_lowers_confidence():
    # D1a threshold is 60%. If cost ratio is 61% (within 2 percentage points [58%, 62%])
    # Labour: 1 hr * 500 = 500, Travel: 0
    # Part: 5600. Total cost = 6100. Replacement = 10000. Ratio = 61.0%
    case = ServiceCaseRequest(
        case_id="NEAR-1",
        product_category="washing_machine",
        product_age_months=10,
        purchase_price=10000,
        replacement_price=10000,
        warranty_status="in_warranty",
        fault_category="motor_or_drive",
        parts=[PartItem(sku="SKU-1", description="Motor", price=5600, lead_time_days=2)],
        labour_hours=1.0,
        labour_rate_per_hour=500,
        technician_travel_minutes=0,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="motor hums",
    )
    res = evaluate_policy(case)
    assert res.decision == "replace"
    # Base 0.90 - 0.15 = 0.75
    assert res.confidence == 0.75
