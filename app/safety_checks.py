"""Symptom safety hazard and field contradiction checkers for rule D5."""

import re
from typing import Optional, Tuple
from app.constants import (
    SAFETY_HAZARD_TERMS,
    FAULT_CATEGORY_SYMPTOM_INDICATORS,
    NON_CONTRADICTABLE_CATEGORIES,
)

NEGATION_PATTERN = re.compile(
    r"\b(no|not|without|never|neither|nor|zero|didn't|did not|no sign of)\b",
    re.IGNORECASE,
)
CLAUSE_DELIMITER_PATTERN = re.compile(r"[\.,;\n]|\bbut\b|\bhowever\b|\balso\b", re.IGNORECASE)


def is_negated(text: str, match_start: int) -> bool:
    """Check if a match in text is preceded by a negation word within the same clause.
    
    Examines preceding text up to the nearest clause delimiter (comma, period, semicolon, but).
    """
    prefix = text[:match_start]
    # Find last clause boundary before the match
    delimiters = list(CLAUSE_DELIMITER_PATTERN.finditer(prefix))
    clause_start = delimiters[-1].end() if delimiters else 0

    clause = prefix[clause_start:].strip()
    return bool(NEGATION_PATTERN.search(clause))


def detect_safety_hazard(symptom_text: str) -> Optional[str]:
    """Check if symptom text describes a safety hazard under rule D5:
    (sparks, smoke, gas smell, electric shock, fire).
    
    Filters out explicit negations (e.g. 'no smoke', 'no fire seen')
    while preserving genuine hazards.
    
    Returns the detected hazard phrase or None.
    """
    if not symptom_text:
        return None

    text_lower = symptom_text.lower()

    for term in SAFETY_HAZARD_TERMS:
        pattern = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        for match in pattern.finditer(text_lower):
            # If not negated within the clause, it is a genuine hazard
            if not is_negated(text_lower, match.start()):
                return term

    return None


def detect_field_contradiction(
    declared_fault_category: str,
    symptom_text: str,
) -> Tuple[bool, Optional[str]]:
    """Check if symptom text contradicts the declared fault category under rule D5:
    For example: fault_category of 'not_cooling' with text about 'a door that will not close'.
    
    Rules:
    - Non-contradictable / catch-all categories ('other', 'installation_or_setup') never trigger.
    - If the symptom text matches the declared category, no contradiction is flagged.
    - Negated symptoms (e.g. 'no water leak') do not trigger contradictions.
    
    Returns:
        (is_contradiction, explanation)
    """
    if not symptom_text or not declared_fault_category:
        return False, None

    category = declared_fault_category.lower()
    if category in NON_CONTRADICTABLE_CATEGORIES:
        return False, None

    # If the category is not one of our mapped specific categories, do not flag contradictions
    declared_indicators = FAULT_CATEGORY_SYMPTOM_INDICATORS.get(category)
    if declared_indicators is None:
        return False, None

    text_lower = symptom_text.lower()

    # Check if text aligns with declared fault category
    has_declared_match = any(ind in text_lower for ind in declared_indicators)
    if has_declared_match:
        return False, None

    # Check if symptom text clearly points to a conflicting specific category (and is not negated)
    for other_category, indicators in FAULT_CATEGORY_SYMPTOM_INDICATORS.items():
        if other_category == category:
            continue
        for ind in indicators:
            pattern = re.compile(r"\b" + re.escape(ind) + r"\b", re.IGNORECASE)
            for match in pattern.finditer(text_lower):
                if not is_negated(text_lower, match.start()):
                    return (
                        True,
                        f"Symptom text describes '{ind}' (typical of '{other_category}'), "
                        f"which contradicts declared fault category '{declared_fault_category}'",
                    )

    return False, None
