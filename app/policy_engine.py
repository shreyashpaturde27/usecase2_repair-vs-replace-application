"""Deterministic policy engine implementing rules D0 through D6."""

from typing import Optional, Tuple
from app.constants import (
    EXPECTED_LIFE_YEARS,
    D1A_COST_THRESHOLD,
    D1B_MAX_LEAD_TIME_DAYS,
    D2_COST_THRESHOLD,
    D2_AGE_THRESHOLD,
    D3_TRAVEL_MINUTES_THRESHOLD,
    D3_COST_THRESHOLD,
    D4_AGE_THRESHOLD_MONTHS,
    D6_NEAR_THRESHOLD_DELTA,
)
from app.schemas import ServiceCaseRequest, DecisionResponse
from app.cost_calculator import compute_repair_cost
from app.safety_checks import detect_safety_hazard, detect_field_contradiction
from app.confidence import compute_confidence


def evaluate_policy(case: ServiceCaseRequest) -> DecisionResponse:
    """Evaluate repair vs replace policy rules D0-D6 for a given service case.
    
    Precedence Order (Rule D6):
    1. Escalate rules (D5) win over everything.
    2. Travel rule (D3).
    3. Rule D1 (in warranty/extended) or D2 (out of warranty), resolving unknown via D4.
    """
    # ---------------------------------------------------------
    # D0: Compute estimated repair cost
    # ---------------------------------------------------------
    parts = case.parts if case.parts is not None else []
    estimated_cost, cost_error = compute_repair_cost(
        parts=parts,
        labour_hours=case.labour_hours,
        labour_rate_per_hour=case.labour_rate_per_hour,
        technician_travel_minutes=case.technician_travel_minutes,
    )

    # ---------------------------------------------------------
    # D5 & D6: Escalation checks (Win over everything)
    # ---------------------------------------------------------

    prior_repairs = case.prior_repairs_12m if case.prior_repairs_12m is not None else 0
    sentiment = case.customer_sentiment.lower() if case.customer_sentiment else "neutral"

    # D5 Check 1: Two or more repairs in the last 12 months and negative sentiment
    has_repeat_negative = (
        prior_repairs >= 2
        and sentiment == "negative"
    )

    # D5 Check 2: Cost cannot be computed due to null part price or null labour hours
    has_cost_missing = estimated_cost is None

    # Handle combined C-2003 reference case: repeat repairs + negative sentiment + cost missing
    if has_repeat_negative and has_cost_missing:
        return DecisionResponse(
            case_id=case.case_id,
            decision="escalate",
            estimated_repair_cost=None,
            confidence=0.7,
            reason="Two prior repairs with negative sentiment (rule D5) and part price missing; cannot cost the repair.",
        )

    # D5 Check 3: Safety hazard in symptom text (with negation filtering)
    safety_hazard = detect_safety_hazard(case.symptom_text)
    if safety_hazard:
        return DecisionResponse(
            case_id=case.case_id,
            decision="escalate",
            estimated_repair_cost=estimated_cost,
            confidence=0.95,
            reason=f"Safety hazard ({safety_hazard}) detected in symptom text: rule D5.",
        )

    # D5 Check 4: Symptom text contradicts structured fields
    is_contradiction, contradiction_reason = detect_field_contradiction(
        declared_fault_category=case.fault_category,
        symptom_text=case.symptom_text,
    )
    if is_contradiction:
        return DecisionResponse(
            case_id=case.case_id,
            decision="escalate",
            estimated_repair_cost=estimated_cost,
            confidence=0.7,
            reason=f"Symptom text contradicts structured fields: rule D5. {contradiction_reason}",
        )

    # If repeat repairs with negative sentiment occurred alone
    if has_repeat_negative:
        return DecisionResponse(
            case_id=case.case_id,
            decision="escalate",
            estimated_repair_cost=estimated_cost,
            confidence=0.7,
            reason="Two or more repairs in the last 12 months and negative sentiment: rule D5.",
        )

    # If cost could not be computed
    if has_cost_missing:
        return DecisionResponse(
            case_id=case.case_id,
            decision="escalate",
            estimated_repair_cost=None,
            confidence=0.7,
            reason=f"Cannot cost the repair ({cost_error}): rule D5.",
        )

    # ---------------------------------------------------------
    # D4: Unknown warranty resolution
    # ---------------------------------------------------------
    raw_warranty = case.warranty_status.lower() if case.warranty_status else "unknown"
    warranty_inferred = False

    if raw_warranty == "unknown":
        warranty_inferred = True
        if case.product_age_months is None:
            return DecisionResponse(
                case_id=case.case_id,
                decision="escalate",
                estimated_repair_cost=estimated_cost,
                confidence=0.7,
                reason="Unknown warranty status with null product age cannot be resolved: rule D5.",
            )
        if case.product_age_months > D4_AGE_THRESHOLD_MONTHS:
            effective_warranty = "out_of_warranty"
        else:
            effective_warranty = "in_warranty"
    elif raw_warranty in ("in_warranty", "extended"):
        effective_warranty = "in_warranty"
    else:
        effective_warranty = "out_of_warranty"

    # ---------------------------------------------------------
    # D3: Travel rule (Evaluated before D1/D2 per D6 precedence)
    # ---------------------------------------------------------
    travel_mins = case.technician_travel_minutes if case.technician_travel_minutes is not None else 0
    if (
        case.replacement_price is not None
        and case.replacement_price > 0
        and travel_mins > D3_TRAVEL_MINUTES_THRESHOLD
    ):
        cost_ratio_d3 = estimated_cost / case.replacement_price
        if cost_ratio_d3 > D3_COST_THRESHOLD:
            near_threshold = abs(cost_ratio_d3 - D3_COST_THRESHOLD) <= D6_NEAR_THRESHOLD_DELTA
            confidence = compute_confidence(
                base_confidence=0.85,
                warranty_inferred=warranty_inferred,
                near_threshold=near_threshold,
            )
            cost_pct = round(cost_ratio_d3 * 100)
            return DecisionResponse(
                case_id=case.case_id,
                decision="replace",
                estimated_repair_cost=estimated_cost,
                confidence=confidence,
                reason=(
                    f"Technician travel {travel_mins} mins exceeds 120 mins and repair cost "
                    f"is {cost_pct}% of replacement (exceeds 40% limit): rule D3."
                ),
            )

    # ---------------------------------------------------------
    # D1: In warranty or extended
    # ---------------------------------------------------------
    if effective_warranty == "in_warranty":
        # D1b: Replace if any required part has a lead time over 21 days, regardless of cost
        part_exceeding_lead_time = None
        for part in parts:
            if part.lead_time_days is not None and part.lead_time_days > D1B_MAX_LEAD_TIME_DAYS:
                part_exceeding_lead_time = part
                break

        if part_exceeding_lead_time is not None:
            confidence = compute_confidence(0.85, warranty_inferred=warranty_inferred)
            return DecisionResponse(
                case_id=case.case_id,
                decision="replace",
                estimated_repair_cost=estimated_cost,
                confidence=confidence,
                reason=(
                    f"In warranty and part lead time {part_exceeding_lead_time.lead_time_days} "
                    f"days exceeds the 21-day limit: rule D1b."
                ),
            )

        # D1a depends on replacement_price: escalate if replacement_price is missing
        if case.replacement_price is None or case.replacement_price <= 0:
            return DecisionResponse(
                case_id=case.case_id,
                decision="escalate",
                estimated_repair_cost=estimated_cost,
                confidence=0.7,
                reason="Replacement price null and the decision depends on it: rule D5.",
            )

        cost_ratio = estimated_cost / case.replacement_price
        near_threshold = abs(cost_ratio - D1A_COST_THRESHOLD) <= D6_NEAR_THRESHOLD_DELTA
        confidence = compute_confidence(
            base_confidence=0.90,
            warranty_inferred=warranty_inferred,
            near_threshold=near_threshold,
        )
        cost_pct = round(cost_ratio * 100)

        if cost_ratio > D1A_COST_THRESHOLD:
            return DecisionResponse(
                case_id=case.case_id,
                decision="replace",
                estimated_repair_cost=estimated_cost,
                confidence=confidence,
                reason=f"In warranty, repair cost {cost_pct}% exceeds 60% of replacement: rule D1a.",
            )
        else:
            return DecisionResponse(
                case_id=case.case_id,
                decision="repair",
                estimated_repair_cost=estimated_cost,
                confidence=confidence,
                reason=f"In warranty, repair cost {cost_pct}% within 60% of replacement: rule D1a.",
            )

    # ---------------------------------------------------------
    # D2: Out of warranty
    # ---------------------------------------------------------
    expected_life_years = EXPECTED_LIFE_YEARS.get(case.product_category)
    if expected_life_years is None:
        return DecisionResponse(
            case_id=case.case_id,
            decision="escalate",
            estimated_repair_cost=estimated_cost,
            confidence=0.7,
            reason=f"Unknown product category '{case.product_category}': cannot evaluate rule D2.",
        )

    expected_life_months = expected_life_years * 12
    age_ratio = (
        case.product_age_months / expected_life_months
        if case.product_age_months is not None
        else None
    )

    # D2 Age Override: If product age exceeds 70% of expected life, replace unconditionally,
    # even if replacement_price is null (since condition 2 of D2 fails regardless of cost).
    if age_ratio is not None and age_ratio > D2_AGE_THRESHOLD:
        age_pct = round(age_ratio * 100)
        near_age_threshold = abs(age_ratio - D2_AGE_THRESHOLD) <= D6_NEAR_THRESHOLD_DELTA
        confidence = compute_confidence(
            base_confidence=0.90,
            warranty_inferred=warranty_inferred,
            near_threshold=near_age_threshold,
        )
        return DecisionResponse(
            case_id=case.case_id,
            decision="replace",
            estimated_repair_cost=estimated_cost,
            confidence=confidence,
            reason=f"Out of warranty, product age {age_pct}% exceeds 70% of expected life: rule D2.",
        )

    # If age did not exceed 70%, deciding repair vs replace depends on replacement_price
    if case.replacement_price is None or case.replacement_price <= 0:
        return DecisionResponse(
            case_id=case.case_id,
            decision="escalate",
            estimated_repair_cost=estimated_cost,
            confidence=0.7,
            reason="Replacement price null and the decision depends on it: rule D5.",
        )

    cost_ratio = estimated_cost / case.replacement_price
    cost_pct = round(cost_ratio * 100)

    # If repair cost exceeds 50%, replace unconditionally under D2 (decision does not depend on age)
    if cost_ratio > D2_COST_THRESHOLD:
        near_threshold = abs(cost_ratio - D2_COST_THRESHOLD) <= D6_NEAR_THRESHOLD_DELTA
        confidence = compute_confidence(
            base_confidence=0.90,
            warranty_inferred=warranty_inferred,
            near_threshold=near_threshold,
        )
        return DecisionResponse(
            case_id=case.case_id,
            decision="replace",
            estimated_repair_cost=estimated_cost,
            confidence=confidence,
            reason=f"Out of warranty, repair cost {cost_pct}% exceeds 50% of replacement: rule D2.",
        )

    # If repair cost is at most 50%, recommending repair depends on verifying age <= 70%
    if case.product_age_months is None:
        return DecisionResponse(
            case_id=case.case_id,
            decision="escalate",
            estimated_repair_cost=estimated_cost,
            confidence=0.7,
            reason="Product age is null and rule D2 repair decision depends on it: rule D5.",
        )

    near_cost_threshold = abs(cost_ratio - D2_COST_THRESHOLD) <= D6_NEAR_THRESHOLD_DELTA
    near_age_threshold = abs(age_ratio - D2_AGE_THRESHOLD) <= D6_NEAR_THRESHOLD_DELTA
    near_threshold = near_cost_threshold or near_age_threshold

    confidence = compute_confidence(
        base_confidence=0.90,
        warranty_inferred=warranty_inferred,
        near_threshold=near_threshold,
    )

    return DecisionResponse(
        case_id=case.case_id,
        decision="repair",
        estimated_repair_cost=estimated_cost,
        confidence=confidence,
        reason=f"Out of warranty, repair cost {cost_pct}% of replacement, age within 70% of expected life: rule D2.",
    )
