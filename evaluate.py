"""Usage: python evaluate.py [http://localhost:8000]
Sends every case in test_cases_100.json to POST /decide and reports metrics."""
import json, sys, urllib.request
from collections import Counter
base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
data = json.load(open("test_cases_100.json"))
LABELS = ["repair", "replace", "escalate"]
conf = {a: Counter() for a in LABELS}
cost_total = cost_ok = 0
bad, errors = [], 0
for item in data:
    inp, exp = item["input"], item["expected"]
    req = urllib.request.Request(base + "/decide", json.dumps(inp).encode(), {"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=5))
    except Exception as e:
        errors += 1; r = {"decision": "ERROR"}; print(inp["case_id"], "ERROR", e)
    pred = r.get("decision")
    conf[exp["decision"]][pred] += 1
    if pred != exp["decision"]:
        bad.append((inp["case_id"], item["tag"], exp["decision"], pred, exp["rule"]))
    if exp["estimated_repair_cost"] is not None:
        cost_total += 1
        got = r.get("estimated_repair_cost")
        if got is not None and abs(got - exp["estimated_repair_cost"]) <= 0.10 * exp["estimated_repair_cost"]:
            cost_ok += 1
    elif r.get("estimated_repair_cost") is not None:
        print(inp["case_id"], "expected null cost, got", r["estimated_repair_cost"])
f1s = []
print("\nPer-class metrics")
for l in LABELS:
    tp = conf[l][l]
    fp = sum(conf[o][l] for o in LABELS if o != l)
    fn = sum(v for k, v in conf[l].items() if k != l)
    p = tp / (tp + fp) if tp + fp else 0; rc = tp / (tp + fn) if tp + fn else 0
    f = 2 * p * rc / (p + rc) if p + rc else 0; f1s.append(f)
    print(f"  {l:9} P={p:.2f} R={rc:.2f} F1={f:.2f}")
acc = sum(conf[l][l] for l in LABELS) / len(data)
print(f"\nMacro-F1: {sum(f1s)/3:.3f}   Accuracy: {acc:.3f}   Cost within 10%: {cost_ok}/{cost_total}   Errors: {errors}")
print("\nConfusion (rows=expected, cols=predicted)")
for l in LABELS: print(f"  {l:9}", {k: conf[l][k] for k in LABELS})
print(f"\nMismatches ({len(bad)}):")
for b in bad: print("  ", b)
