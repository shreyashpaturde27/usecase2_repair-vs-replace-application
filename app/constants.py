"""Constants and reference tables from Bruviti assignment Appendices D, E, and F."""

from typing import Dict, List, Set

# Appendix E: Expected product life in years
EXPECTED_LIFE_YEARS: Dict[str, int] = {
    "washing_machine": 10,
    "refrigerator": 12,
    "dishwasher": 9,
    "oven_or_cooktop": 13,
    "air_conditioner": 10,
    "water_heater": 8,
    "microwave": 8,
}

# Appendix F: Allowed values
PRODUCT_CATEGORIES: Set[str] = {
    "washing_machine",
    "refrigerator",
    "dishwasher",
    "oven_or_cooktop",
    "air_conditioner",
    "water_heater",
    "microwave",
}

FAULT_CATEGORIES: Set[str] = {
    "no_power",
    "not_heating",
    "not_cooling",
    "water_leak",
    "drainage_or_blockage",
    "noise_or_vibration",
    "door_seal_or_latch",
    "control_panel_or_display",
    "electrical_or_control_board",
    "motor_or_drive",
    "installation_or_setup",
    "other",
}

WARRANTY_STATUSES: Set[str] = {
    "in_warranty",
    "extended",
    "out_of_warranty",
    "unknown",
}

CUSTOMER_SENTIMENTS: Set[str] = {
    "negative",
    "neutral",
    "positive",
}

# Policy thresholds (Appendix D)
D1A_COST_THRESHOLD = 0.60          # In warranty max repair cost ratio
D1B_MAX_LEAD_TIME_DAYS = 21        # In warranty max part lead time
D2_COST_THRESHOLD = 0.50           # Out of warranty max repair cost ratio
D2_AGE_THRESHOLD = 0.70            # Out of warranty max age ratio
D3_TRAVEL_MINUTES_THRESHOLD = 120  # Travel time threshold in minutes
D3_COST_THRESHOLD = 0.40           # Travel repair cost ratio threshold
D4_AGE_THRESHOLD_MONTHS = 24       # Unknown warranty age threshold
D6_NEAR_THRESHOLD_DELTA = 0.02     # Within 2 percentage points

# D5 Safety hazard indicators explicitly cited: sparks, smoke, gas smell, electric shock, fire
# Plus close morphological variants (spark, smoking, gas leak/smell, flame, burning)
# Note: figurative words like standalone 'shocked' are excluded.
SAFETY_HAZARD_TERMS: List[str] = [
    "spark",
    "sparks",
    "sparking",
    "smoke",
    "smoking",
    "gas smell",
    "smell of gas",
    "gas odor",
    "gas leak",
    "electric shock",
    "electrical shock",
    "electrocution",
    "fire",
    "caught fire",
    "flame",
    "flames",
    "burning smell",
    "charred",
]

# Fault categories that are general/catch-all and should not trigger contradiction escalations
NON_CONTRADICTABLE_CATEGORIES: Set[str] = {
    "other",
    "installation_or_setup",
}


# Symptom keywords mapping to detect structured field contradictions (D5)
# When declared fault_category is X, but symptom unambiguously specifies Y and not X.
FAULT_CATEGORY_SYMPTOM_INDICATORS: Dict[str, List[str]] = {
    "not_cooling": [
        "not cooling", "warm inside", "warm for", "fridge warm", "spoiled food",
        "food spoiled", "ice melting", "not cold", "freezer warm", "thawing"
    ],
    "not_heating": [
        "not heating", "water cold", "cold water", "not getting hot", "won't heat",
        "no heat", "element cold", "cold air only"
    ],
    "no_power": [
        "no power", "dead", "won't turn on", "does not turn on", "won't power on",
        "tripping breaker", "trips breaker", "no lights at all"
    ],
    "water_leak": [
        "water leak", "leaking water", "water on floor", "puddle", "leaking from",
        "leak from bottom", "water pooling"
    ],
    "drainage_or_blockage": [
        "not draining", "water standing", "standing water", "clogged drain",
        "drain blocked", "won't drain", "drainage error"
    ],
    "noise_or_vibration": [
        "loud noise", "banging", "screeching", "rattling", "excessive vibration",
        "loud grinding", "shaking violently", "squeaking"
    ],
    "door_seal_or_latch": [
        "door will not close", "door won't close", "door does not close",
        "latch broken", "broken latch", "door seal torn", "door stuck",
        "door gasket broken", "door lock jammed"
    ],
    "control_panel_or_display": [
        "control panel dead", "display blank", "buttons unresponsive",
        "touch screen unresponsive", "error code on screen", "flashing display"
    ],
    "motor_or_drive": [
        "motor hums", "drum does not turn", "drum not turning", "motor humming",
        "belt broken", "drum won't spin", "motor seized"
    ],
}
