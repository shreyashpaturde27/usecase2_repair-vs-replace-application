"""D0 Repair cost calculator following Bruviti assignment specifications."""

from typing import List, Optional, Tuple
from app.schemas import PartItem


def compute_repair_cost(
    parts: Optional[List[PartItem]],
    labour_hours: Optional[float],
    labour_rate_per_hour: Optional[float],
    technician_travel_minutes: Optional[int],
) -> Tuple[Optional[float], Optional[str]]:
    """Compute estimated repair cost per rule D0:
    
    estimated_repair_cost = sum(part.price for part in parts)
                          + labour_hours * labour_rate_per_hour
                          + (technician_travel_minutes / 60) * labour_rate_per_hour
                          
    Rules:
    - Travel is one way; the formula already allows for the return.
    - If any part price or labour_hours is null, the cost cannot be computed.
    - If labour_rate_per_hour is null, the cost cannot be computed.
    - If technician_travel_minutes is null, travel time is treated as 0 minutes.
    
    Returns:
        (cost, reason_if_cannot_compute)
    """
    if parts is not None:
        for part in parts:
            if part.price is None:
                return None, f"Part '{part.sku}' ({part.description}) has null price"

    if labour_hours is None:
        return None, "Labour hours is null"

    if labour_rate_per_hour is None:
        return None, "Labour rate per hour is null"

    parts_cost = sum(p.price for p in parts) if parts else 0.0
    labour_cost = labour_hours * labour_rate_per_hour

    travel_minutes = technician_travel_minutes if technician_travel_minutes is not None else 0
    travel_cost = (travel_minutes / 60.0) * labour_rate_per_hour

    total_cost = round(parts_cost + labour_cost + travel_cost, 2)
    return total_cost, None
