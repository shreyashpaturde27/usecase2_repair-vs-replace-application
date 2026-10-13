# Bruviti Repair vs Replace Classification Service

Deterministic policy decision engine for appliance service ticket classification (`repair`, `replace`, `escalate`), implementing business rules D0 through D6 from the Bruviti Campus Drive 2026 specification.

---

## 1. Quickstart: One Command to Install and Run

Run this single command from the project root:

```bash
pip install -r requirements.txt && uvicorn app.main:app --host 0.0.0.0 --port 8000
```

*(On Windows PowerShell, use `;` instead of `&&` if chained directly: `pip install -r requirements.txt; python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`)*

The service starts on port **8000**, serving both the API and the interactive web interface from the same process.

---

## 2. Running Tests (Offline)

All tests are pure Python unit and integration tests requiring **zero external network access**:

```bash
pytest
```

Or run with verbose output:

```bash
pytest -v
```

---

## 3. Endpoints

### Health Check
- **`GET /health`**
- Returns `HTTP 200` with `{"status": "ok"}` once the service is ready.
```bash
curl http://localhost:8000/health
```

### Policy Decision
- **`POST /decide`**
- Classifies a service case against policy rules D0–D6.
- Response payload contract:
  - `case_id` (string): Echoed unchanged.
  - `decision` (string): `"repair"`, `"replace"`, or `"escalate"`.
  - `estimated_repair_cost` (number or null): Per formula in Appendix D. Null only when uncomputable.
  - `confidence` (float): Value between 0.0 and 1.0.
  - `reason` (string): One sentence naming the rule or threshold that decided it.

Example curl command:
```bash
curl -X POST http://localhost:8000/decide \
  -H "Content-Type: application/json" \
  -d '{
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
        "lead_time_days": 4
      }
    ],
    "labour_hours": 1.5,
    "labour_rate_per_hour": 900,
    "technician_travel_minutes": 40,
    "prior_repairs_12m": 0,
    "customer_sentiment": "neutral",
    "symptom_text": "drum does not turn, motor hums"
  }'
```

### Interactive Web UI
- **`GET /`**
- Open [http://localhost:8000/](http://localhost:8000/) in any web browser to:
  - Load and evaluate reference cases (**C-2001**, **C-2002**, **C-2003**, and safety hazards) with one click.
  - Test custom JSON payloads in real time.
  - Upload single case or batch JSON files for automated processing.

---

## 4. Policy Engine Rules (D0–D6) Summary

1. **D0 (Repair Cost)**:
   $$\text{cost} = \sum \text{parts.price} + (\text{labour\_hours} \times \text{rate}) + \left(\frac{\text{travel\_minutes}}{60} \times \text{rate}\right)$$
   If any part price or labour hours is null, cost cannot be computed (`null`).
2. **D5 (Escalate - Precedence 1)**:
   - Safety hazards (`sparks`, `smoke`, `gas smell`, `electric shock`, `fire`).
   - Symptom text contradicting structured fault fields.
   - 2+ prior repairs in 12 months with negative sentiment.
   - Cost uncomputable (null part price or null labour hours).
   - Missing replacement price when decision depends on it.
3. **D3 (Travel - Precedence 2)**:
   - If technician travel $> 120$ minutes and repair cost $> 40\%$ replacement price $\rightarrow$ `replace`.
4. **D1 (In Warranty or Extended - Precedence 3)**:
   - **D1b**: Any part lead time $> 21$ days $\rightarrow$ `replace` regardless of cost.
   - **D1a**: Repair cost $> 60\%$ replacement price $\rightarrow$ `replace`, else `repair`.
5. **D2 (Out of Warranty - Precedence 3)**:
   - `repair` if cost $\le 50\%$ replacement price **AND** product age $\le 70\%$ of Appendix E expected life. Otherwise `replace`.
6. **D4 (Unknown Warranty)**:
   - Age $> 24$ months $\rightarrow$ treat as `out_of_warranty`; otherwise `in_warranty`. Lower confidence by 0.15.
7. **D6 (Precedence & Confidence Penalty)**:
   - Escalate wins over everything; then D3; then D1/D2.
   - Within 2 percentage points of decision threshold $\rightarrow$ decide by rule but lower confidence by 0.15.
