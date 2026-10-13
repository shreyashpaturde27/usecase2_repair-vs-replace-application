"""Integration tests for FastAPI endpoints: /health, /decide, /, and /decide/upload."""

import json
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_index_page():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "Bruviti" in response.text


def test_decide_c2001_api():
    payload = {
        "case_id": "C-2001",
        "product_category": "washing_machine",
        "product_age_months": 30,
        "purchase_price": 38000,
        "replacement_price": 36000,
        "warranty_status": "out_of_warranty",
        "fault_category": "motor_or_drive",
        "parts": [
            {
                "sku": "WM-MTR-114",
                "description": "Drive motor",
                "price": 6200,
                "lead_time_days": 4,
            }
        ],
        "labour_hours": 1.5,
        "labour_rate_per_hour": 900,
        "technician_travel_minutes": 40,
        "prior_repairs_12m": 0,
        "customer_sentiment": "neutral",
        "symptom_text": "drum does not turn, motor hums",
    }
    response = client.post("/decide", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["case_id"] == "C-2001"
    assert data["decision"] == "repair"
    assert data["estimated_repair_cost"] == 8150.0
    assert data["confidence"] == 0.9
    assert "rule D2" in data["reason"]


def test_decide_c2002_api():
    payload = {
        "case_id": "C-2002",
        "product_category": "refrigerator",
        "product_age_months": 8,
        "purchase_price": 52000,
        "replacement_price": 49000,
        "warranty_status": "in_warranty",
        "fault_category": "not_cooling",
        "parts": [
            {
                "sku": "RF-CMP-220",
                "description": "Compressor",
                "price": 14500,
                "lead_time_days": 28,
            }
        ],
        "labour_hours": 2.0,
        "labour_rate_per_hour": 900,
        "technician_travel_minutes": 25,
        "prior_repairs_12m": 0,
        "customer_sentiment": "negative",
        "symptom_text": "fridge warm for 3 days, food spoiled",
    }
    response = client.post("/decide", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["case_id"] == "C-2002"
    assert data["decision"] == "replace"
    assert data["estimated_repair_cost"] == 16675.0
    assert data["confidence"] == 0.85
    assert data["reason"] == "In warranty and part lead time 28 days exceeds the 21-day limit: rule D1b."


def test_decide_c2003_api():
    payload = {
        "case_id": "C-2003",
        "product_category": "dishwasher",
        "product_age_months": 50,
        "purchase_price": 41000,
        "replacement_price": None,
        "warranty_status": "extended",
        "fault_category": "water_leak",
        "parts": [
            {
                "sku": "DW-PMP-031",
                "description": "Drain pump",
                "price": None,
                "lead_time_days": 6,
            }
        ],
        "labour_hours": 1.0,
        "labour_rate_per_hour": 900,
        "technician_travel_minutes": 70,
        "prior_repairs_12m": 2,
        "customer_sentiment": "negative",
        "symptom_text": "third leak this year, I want this sorted or taken away",
    }
    response = client.post("/decide", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["case_id"] == "C-2003"
    assert data["decision"] == "escalate"
    assert data["estimated_repair_cost"] is None
    assert data["confidence"] == 0.7
    assert data["reason"] == (
        "Two prior repairs with negative sentiment (rule D5) and part price missing; cannot cost the repair."
    )


def test_upload_json_file():
    case_data = {
        "case_id": "UPLOAD-1",
        "product_category": "microwave",
        "product_age_months": 12,
        "purchase_price": 8000,
        "replacement_price": 8000,
        "warranty_status": "in_warranty",
        "fault_category": "not_heating",
        "parts": [],
        "labour_hours": 0.5,
        "labour_rate_per_hour": 400,
        "technician_travel_minutes": 10,
        "prior_repairs_12m": 0,
        "customer_sentiment": "neutral",
        "symptom_text": "element cold, not heating",
    }
    file_bytes = json.dumps(case_data).encode("utf-8")
    response = client.post(
        "/decide/upload",
        files={"file": ("case.json", file_bytes, "application/json")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["case_id"] == "UPLOAD-1"
    assert data["decision"] == "repair"


def test_upload_batch_json_file():
    cases = [
        {
            "case_id": "BATCH-1",
            "product_category": "microwave",
            "product_age_months": 12,
            "purchase_price": 8000,
            "replacement_price": 8000,
            "warranty_status": "in_warranty",
            "fault_category": "not_heating",
            "parts": [],
            "labour_hours": 0.5,
            "labour_rate_per_hour": 400,
            "technician_travel_minutes": 10,
            "prior_repairs_12m": 0,
            "customer_sentiment": "neutral",
            "symptom_text": "element cold, not heating",
        }
    ]
    file_bytes = json.dumps(cases).encode("utf-8")
    response = client.post(
        "/decide/upload",
        files={"file": ("batch.json", file_bytes, "application/json")},
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["case_id"] == "BATCH-1"


def test_decide_default_template_api():
    """Verify that the predefined frontend default template produces a valid
    successful decision when submitted to POST /decide.
    """
    default_payload = {
        "case_id": "CASE-NEW-001",
        "product_category": "washing_machine",
        "product_age_months": 36,
        "purchase_price": 35000,
        "replacement_price": 40000,
        "warranty_status": "out_of_warranty",
        "fault_category": "noise_or_vibration",
        "parts": [
            {
                "sku": "WM-PART-001",
                "description": "Example replacement part",
                "price": 2500,
                "lead_time_days": 5,
            }
        ],
        "labour_hours": 2,
        "labour_rate_per_hour": 900,
        "technician_travel_minutes": 30,
        "prior_repairs_12m": 0,
        "customer_sentiment": "neutral",
        "symptom_text": "Describe the product condition here. Example: The washing machine makes a loud noise during the spin cycle.",
    }
    response = client.post("/decide", json=default_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["case_id"] == "CASE-NEW-001"
    assert data["decision"] == "repair"
    # Cost = 2500 + (2 * 900) + (30/60 * 900) = 2500 + 1800 + 450 = 4750.0
    assert data["estimated_repair_cost"] == 4750.0
    assert data["confidence"] == 0.9
    assert "rule D2" in data["reason"]

