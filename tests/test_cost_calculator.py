"""Unit tests for D0 Repair Cost Calculator."""

import pytest
from app.schemas import PartItem
from app.cost_calculator import compute_repair_cost


def test_cost_calculation_standard():
    parts = [
        PartItem(sku="P1", description="Part 1", price=100.0, lead_time_days=3),
        PartItem(sku="P2", description="Part 2", price=250.0, lead_time_days=5),
    ]
    # Labour: 2.0 * 50 = 100
    # Travel: (30 / 60) * 50 = 25
    # Parts: 350
    # Total: 475.0
    cost, error = compute_repair_cost(
        parts=parts,
        labour_hours=2.0,
        labour_rate_per_hour=50.0,
        technician_travel_minutes=30,
    )
    assert error is None
    assert cost == 475.0


def test_cost_calculation_empty_parts():
    # 0 parts, labour 1 hr at 100, travel 60 mins at 100 -> 200.0
    cost, error = compute_repair_cost(
        parts=[],
        labour_hours=1.0,
        labour_rate_per_hour=100.0,
        technician_travel_minutes=60,
    )
    assert error is None
    assert cost == 200.0


def test_cost_calculation_null_part_price():
    parts = [
        PartItem(sku="P1", description="Part 1", price=100.0, lead_time_days=3),
        PartItem(sku="P2", description="Part 2", price=None, lead_time_days=5),
    ]
    cost, error = compute_repair_cost(
        parts=parts,
        labour_hours=1.5,
        labour_rate_per_hour=900,
        technician_travel_minutes=30,
    )
    assert cost is None
    assert error is not None
    assert "null price" in error


def test_cost_calculation_null_labour_hours():
    parts = [
        PartItem(sku="P1", description="Part 1", price=100.0, lead_time_days=3),
    ]
    cost, error = compute_repair_cost(
        parts=parts,
        labour_hours=None,
        labour_rate_per_hour=900,
        technician_travel_minutes=30,
    )
    assert cost is None
    assert error is not None
    assert "Labour hours is null" in error


def test_cost_calculation_null_travel_minutes():
    # If travel minutes is None, travel cost defaults to 0
    parts = [
        PartItem(sku="P1", description="Part 1", price=500.0, lead_time_days=2),
    ]
    cost, error = compute_repair_cost(
        parts=parts,
        labour_hours=1.0,
        labour_rate_per_hour=300.0,
        technician_travel_minutes=None,
    )
    assert error is None
    assert cost == 800.0
