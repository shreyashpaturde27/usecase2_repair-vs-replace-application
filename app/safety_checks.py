"""Symptom safety hazard and field contradiction checkers for rule D5."""

import re
from typing import Optional, Tuple
from app.constants import (
    SAFETY_HAZARD_TERMS,
    FAULT_CATEGORY_SYMPTOM_INDICATORS,
)


def detect_safety_hazard(symptom_text: str) -> Optional[str]:
    """Check if symptom text describes a safety hazard under rule D5:
    (sparks, smoke, gas smell, electric shock, fire).
    
    Returns the detected hazard phrase or None.
    """
    if not symptom_text:
        return None

    text_lower = symptom_text.lower()

    for term in SAFETY_HAZARD_TERMS:
        # Match as whole phrase / word boundary
        pattern = r"\b" + re.escape(term) + r"\b"
        if re.search(pattern, text_lower):
            return term

    return None


def detect_field_contradiction(
    declared_fault_category: str,
    symptom_text: str,
) -> Tuple[bool, Optional[str]]:
    """Check if symptom text contradicts the declared fault category under rule D5:
    For example: fault_category of 'not_cooling' with text about 'a door that will not close'.
    
    Returns:
        (is_contradiction, explanation)
    """
    if not symptom_text or not declared_fault_category:
        return False, None

    text_lower = symptom_text.lower()

    # Check if text aligns with declared fault category
    declared_indicators = FAULT_CATEGORY_SYMPTOM_INDICATORS.get(declared_fault_category, [])
    has_declared_match = any(ind in text_lower for ind in declared_indicators)

    # If the symptom text already matches the declared category, there is no contradiction
    if has_declared_match:
        return False, None

    # Check if symptom text clearly points to a conflicting specific category
    for other_category, indicators in FAULT_CATEGORY_SYMPTOM_INDICATORS.items():
        if other_category == declared_fault_category:
            continue
        for ind in indicators:
            if ind in text_lower:
                return (
                    True,
                    f"Symptom text describes '{ind}' (typical of '{other_category}'), "
                    f"which contradicts declared fault category '{declared_fault_category}'",
                )

    return False, None
