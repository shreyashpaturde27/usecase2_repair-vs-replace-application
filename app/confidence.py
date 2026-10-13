"""Deterministic confidence scoring with explicit rules per assignment specifications."""

from typing import Optional


def compute_confidence(
    base_confidence: float,
    warranty_inferred: bool = False,
    near_threshold: bool = False,
) -> float:
    """Compute confidence score based on decision certainty and penalties:
    
    Penalties:
    - Rule D4: If warranty_status was unknown and inferred from product age, lower confidence (-0.15).
    - Rule D6: If a metric is within 2 percentage points of a decision threshold, lower confidence (-0.15).
    
    Clamped to range [0.0, 1.0] and rounded to 2 decimal places.
    """
    conf = base_confidence

    if warranty_inferred:
        conf -= 0.15

    if near_threshold:
        conf -= 0.15

    # Clamp and round
    conf = max(0.0, min(1.0, conf))
    return round(conf, 2)
