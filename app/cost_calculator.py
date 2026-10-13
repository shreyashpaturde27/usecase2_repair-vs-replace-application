"""D0 Repair cost calculator following Bruviti assignment specifications."""

from typing import List, Optional, Tuple
from app.schemas import PartItem


def compute_repair_cost(
    parts: List[PartItem],
    labour_hours: Optional[float],
    labour_rate_per_hour: float,
    technician_travel_minutes: Optional[int],
) -> Tuple[Optional[float], Optional[str]]:
    """Compute estimated repair cost per rule D0:
    
    estimated_repair_cost = sum(part.price for part in parts)
                          + labour_hours * labour_rate_per_hour
                          + (technician_travel_minutes / 60) * labour_rate_per_hour
                          
    Rules:
    - Travel is one way; the formula already allows for the return.
    - If any part price or labour_hours is null, the cost cannot be computed.
    - If technician_travel_minutes is null, travel time is treated as 0 minutes.
    
    Returns:
        (cost, reason_if_cannot_compute)
    """
    # Check if any required part has a null price
    for part in parts:
        if part.price is None:
            return None, f"Part '{part.sku}' ({part.description}) has null price"

    # Check if labour hours is null
    if labour_hours is None:
        return None, "Labour hours is null"

    # Compute components
    parts_cost = sum(p.price for p in parts)  # type: ignore[misc]
    labour_cost = labour_hours * labour_rate_per_hour

    travel_minutes = technician_travel_minutes if technician_travel_minutes is not None else 0
    travel_cost = (travel_minutes / 60.0) * labour_rate_per_hour

    total_cost = round(parts_cost + labour_cost + travel_cost, 2)
    return total_cost, None
