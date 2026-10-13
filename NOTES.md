# NOTES.md: Engineering Decisions, Scope Cuts, and Next Steps

## 1. Decisions Made

1. **Pure Deterministic Rule Engine over Machine Learning**:
   - *Rationale*: The brief stipulates an exact policy hierarchy (D0 through D6) with specific percentage thresholds ($40\%$, $50\%$, $60\%$, $70\%$) and zero external network access at runtime. A deterministic rule engine guarantees 100% adherence to explicit policy rules, avoids stochastic decision drift, executes in $<2\text{ms}$ (well under the 1-second budget), and provides full auditability.
2. **Strict Escalation Precedence (D6)**:
   - Rule D5 escalation rules are evaluated before cost/ratio thresholds, ensuring safety hazards and unresolvable missing data are never masked by downstream policy checks.
3. **Transparent Missing Data Handling**:
   - Missing fields are never silently zeroed out or synthesized. If a field required to settle a case is null (e.g. part price or labour hours for D0; replacement price for D1a/D2), the case is cleanly escalated per D5.
4. **Deterministic Confidence Architecture**:
   - Baseline confidences match ground-truth reference cases ($0.90$ for standard policy rules, $0.85$ for lead time overrides, $0.70$ for escalation with missing data). Inferred warranties (D4) and near-threshold cases (D6, $\le 2\%$) receive explicit $-0.15$ penalties.
5. **Unified Single-Process Architecture**:
   - FastAPI serves both the REST endpoints (`POST /decide`, `GET /health`, `POST /decide/upload`) and the frontend web UI (`GET /`) from port 8000 in a single process, satisfying the "one app" requirement.

---

## 2. What Was Cut (and Why)

1. **Heavy NLP / Local Transformer Embeddings**:
   - *Reason for cut*: Section 4 specifies that no GPU or network calls are available, and laptop CPU training/startup must be swift. Regex-based phrase tokenization for safety hazards and category contradiction indicators provides predictable, zero-latency inference without the memory footprint of PyTorch/SentenceTransformers.
2. **External Database / ORM Dependency**:
   - *Reason for cut*: The service is an idempotent, stateless decision classifier. Introducing SQLite/PostgreSQL would add operational overhead without improving classification accuracy.
3. **Complex Multi-Page Frontend**:
   - *Reason for cut*: Section 5 notes that plain HTML is sufficient and not scored automatically. We implemented a polished, responsive single-page application with quick reference case loaders and JSON upload.

---

## 3. What We Would Do Next

1. **Local Compact Embedding Model for Symptom Nuances**:
   - If ambiguous free-text symptoms grow in variance, package a lightweight quantized ONNX model (e.g. MiniLM, $<25\text{MB}$) to perform zero-network semantic similarity for fault category matching.
2. **Audit Logging & Telemetry**:
   - Add structured logging to capture decision distribution, escalation rates, and rule triggering frequency for warranty operations review.
3. **Batch Streaming API**:
   - Expand `POST /decide/upload` to stream results via Server-Sent Events (SSE) or ndjson when evaluating thousands of historical tickets.
