"""Unit tests for safety hazard detection and field contradiction detection."""

import pytest
from app.schemas import ServiceCaseRequest, PartItem
from app.policy_engine import evaluate_policy
from app.safety_checks import detect_safety_hazard, detect_field_contradiction


def test_safety_hazard_keywords():
    hazards = [
        ("unit started throwing sparks from the plug", "sparks"),
        ("heavy smoke smelled in kitchen", "smoke"),
        ("strong gas smell around the oven", "gas smell"),
        ("user received an electric shock when opening door", "electric shock"),
        ("small fire burst from heating element", "fire"),
    ]
    for text, expected in hazards:
        detected = detect_safety_hazard(text)
        assert detected is not None
        assert expected in detected


def test_no_false_positive_safety_hazard():
    safe_texts = [
        "fridge warm for 3 days, food spoiled",
        "washer not spinning, clothes still wet",
        "microwave display is blinking continuously",
    ]
    for text in safe_texts:
        assert detect_safety_hazard(text) is None


def test_symptom_contradiction_detection():
    # PDF specific example: fault_category of not_cooling with text about a door that will not close
    is_contra, reason = detect_field_contradiction(
        declared_fault_category="not_cooling",
        symptom_text="customer complains the door will not close properly",
    )
    assert is_contra is True
    assert "door will not close" in reason


def test_symptom_aligned_no_contradiction():
    is_contra, _ = detect_field_contradiction(
        declared_fault_category="not_cooling",
        symptom_text="fridge warm for 3 days, food spoiled",
    )
    assert is_contra is False


def test_contradiction_escalation_in_policy():
    case = ServiceCaseRequest(
        case_id="CONTRA-1",
        product_category="refrigerator",
        product_age_months=10,
        purchase_price=40000,
        replacement_price=40000,
        warranty_status="in_warranty",
        fault_category="not_cooling",
        parts=[],
        labour_hours=1.0,
        labour_rate_per_hour=500,
        technician_travel_minutes=20,
        prior_repairs_12m=0,
        customer_sentiment="neutral",
        symptom_text="door will not close at all",
    )
    res = evaluate_policy(case)
    assert res.decision == "escalate"
    assert "Symptom text contradicts" in res.reason
