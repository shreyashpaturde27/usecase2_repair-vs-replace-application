# AI.md: AI Tools and Usage Transparency

In accordance with Section 5 ("AI tools are allowed. List every tool you used and what you used it for in AI.md. You will be asked to explain your own code"), the following AI tools and assistance were utilized in developing this service:

---

## 1. Tools Used

- **Google Antigravity IDE (Gemini 3.8 Flash)**:
  - Role: Senior Python Engineer, Software Architect, and QA Engineer assistant.

---

## 2. Specific Tasks and Usage Breakdown

1. **Requirements & PDF Verification**:
   - Extraction and cross-referencing of policy formulas (D0), precedence hierarchies (D6), safety keywords, and reference test cases (`C-2001`, `C-2002`, `C-2003`) from the Bruviti assignment brief.
2. **Schema & Policy Architecture Design**:
   - Designing the Pydantic request/response schema adhering strictly to Section 3.
   - Structuring the deterministic decision engine into modular components (`cost_calculator.py`, `safety_checks.py`, `policy_engine.py`, `confidence.py`).
3. **Test Suite Generation**:
   - Creating comprehensive unit tests for mathematical boundaries (21 vs 22 days, 120 vs 121 minutes, 24 vs 25 months, near-threshold $\pm 2\%$).
   - Writing offline integration tests covering the FastAPI endpoints (`/health`, `/decide`, `/`).
4. **Interactive Single-Page UI Implementation**:
   - Creating HTML/CSS/JavaScript interface at `GET /` with reference case presets and JSON upload support.
5. **Documentation & Deliverables**:
   - Drafting `README.md`, `DATA.md`, `NOTES.md`, and `AI.md`.

---

## 3. Human Understanding & Verification

All generated code was thoroughly reviewed, verified by running local automated test suites (40 passing tests in 0.8s), and confirmed by sending real HTTP requests to the live service. The developer is fully prepared to explain and defend every architectural decision, formula, and rule implementation during technical evaluation.
