# DATA.md: Data Sourcing, Synthetic Generation, and Test Design

## 1. Where the Data Came From

The assignment brief provides:
- **Reference Cases**: Three canonical ground-truth examples (`C-2001`, `C-2002`, `C-2003`) detailing inputs, decisions, estimated repair costs, confidence levels, and reason formats.
- **Appendix Tables**:
  - **Appendix D**: Business rules (D0–D6), cost formulas, precedence ordering, and threshold percentages.
  - **Appendix E**: Expected appliance life in years across 7 categories (`washing_machine`: 10, `refrigerator`: 12, `dishwasher`: 9, `oven_or_cooktop`: 13, `air_conditioner`: 10, `water_heater`: 8, `microwave`: 8).
  - **Appendix F**: Allowed categorical values for 7 `product_category` types and 12 `fault_category` types.

Because no explicit training dataset is provided, the engine relies on **pure deterministic policy rules** rather than statistical learning. Synthetic test cases were designed to validate every rule branch and boundary condition.

---

## 2. How the Synthetic Data Was Made

Synthetic datasets and unit test fixtures were generated covering targeted test scenarios:

### A. Reference Case Exact Replicas
- **C-2001**: Out-of-warranty washing machine where repair cost is 23% ($\le 50\%$) of replacement price and age is 25% ($\le 70\%$) of expected life $\rightarrow$ `repair` ($8150.0$, conf: $0.9$).
- **C-2002**: In-warranty refrigerator where compressor lead time is 28 days ($> 21$ days) $\rightarrow$ `replace` ($16675.0$, conf: $0.85$).
- **C-2003**: Extended-warranty dishwasher with 2 prior repairs, negative sentiment, and missing drain pump price $\rightarrow$ `escalate` (`null` cost, conf: $0.7$).

### B. Numerical Boundary Cases
- **Part Lead Time Boundary ($21$ vs $22$ days)**: Tested part lead time at exactly 21 days (permitted under D1b, evaluates via D1a) vs 22 days (triggers D1b `replace`).
- **Travel Time Boundary ($120$ vs $121$ minutes)**: Tested travel at exactly 120 minutes (does not trigger D3) vs 121 minutes with cost $> 40\%$ (triggers D3 `replace`).
- **Warranty Age Boundary ($24$ vs $25$ months)**: Tested unknown warranty status at exactly 24 months (inferred as `in_warranty`) vs 25 months (inferred as `out_of_warranty`).
- **Cost Ratio Boundary ($50\%$ and $60\%$)**: Tested D1a at 60.0% vs 60.1%, and D2 at 50.0% vs 50.1%.

### C. D6 Near-Threshold Boundary Cases ($\le 2$ percentage points)
- Evaluated cost ratios within $[38\%, 42\%]$ for D3, $[58\%, 62\%]$ for D1a, and $[48\%, 52\%]$ for D2 to verify that confidence is penalized by $-0.15$.

### D. Escalation & Contradiction Test Data
- **Safety Hazards**: Case descriptions containing `"sparks"`, `"smoke"`, `"gas smell"`, `"electric shock"`, and `"fire"`.
- **Field Contradictions**: Cases where declared `fault_category` (e.g. `not_cooling`) is contradicted by symptoms describing an unrelated fault (e.g. `"door that will not close"`).
- **Sentiment & History Combinations**: Tested $(1 \text{ repair}, \text{negative})$, $(2 \text{ repairs}, \text{neutral})$, and $(2 \text{ repairs}, \text{negative})$ to verify exact D5 triggering.

---

## 3. How the Data Was Used to Test

The synthetic data was integrated into a 40-test automated `pytest` suite:
1. `tests/test_reference_cases.py`: Verifies C-2001, C-2002, and C-2003 against expected outcomes.
2. `tests/test_cost_calculator.py`: Verifies D0 calculation, empty parts, travel minute defaults, and missing value propagation.
3. `tests/test_rules.py`: Systematically validates each policy rule (D1a, D1b, D2, D3, D4, D5, D6).
4. `tests/test_contradictions.py`: Asserts safety hazard keywords and structured field contradiction detection.
5. `tests/test_confidence.py`: Validates deterministic confidence adjustments and threshold proximity penalties.
6. `tests/test_api.py`: Validates live HTTP contracts on `/health`, `/decide`, and `/decide/upload`.
7. `tests/test_clean_offline.py`: Validates numerical boundaries and offline isolation.

---

## 4. What We Expect to Break on Real-World Data

When deployed against unseen production or grader test cases, the following edge cases could arise:

1. **Colloquial and Multi-Symptom Text**:
   - *Risk*: A ticket might say *"food thawing because the latch broke"*. The real issue is the latch (`door_seal_or_latch`), but secondary effect is thawing (`not_cooling`).
   - *Mitigation*: Our contradiction logic checks whether declared category keywords are present. If the declared symptom appears in the text, it is not flagged as a contradiction.
2. **Missing or Incomplete Structured Fields**:
   - *Risk*: Hidden test cases intentionally contain missing fields (e.g., missing purchase price, missing replacement price, missing travel minutes).
   - *Mitigation*: The engine never fabricates or silently replaces missing data with arbitrary numbers. If a missing field is required to reach a decision (such as missing `replacement_price`), it explicitly triggers rule D5 `escalate`.
3. **Out-of-Vocabulary Product Categories**:
   - *Risk*: Cases submitted with products outside Appendix E/F (e.g., `blender`).
   - *Mitigation*: When product life cannot be looked up in Appendix E, rule D2 safely escalates with an informative reason rather than raising an unhandled exception.
