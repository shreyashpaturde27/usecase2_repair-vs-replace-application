"""Bruviti Repair vs Replace FastAPI application.

Endpoints:
- POST /decide: Classifies a single service case according to policy rules D0-D6.
- GET /health: Health check returning HTTP 200 with {"status": "ok"}.
- GET /: Web UI for manual case entry, preset reference cases, and file upload.
"""

import os
from pathlib import Path
from typing import List, Union
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.schemas import ServiceCaseRequest, DecisionResponse
from app.policy_engine import evaluate_policy

app = FastAPI(
    title="Bruviti Repair vs Replace Service",
    description="Automated repair vs replace decision service applying policy rules D0-D6.",
    version="1.0.0",
)

STATIC_DIR = Path(__file__).parent / "static"

# Mount static files if directory exists
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/health", status_code=200)
def health_check() -> dict:
    """Health check endpoint required by assignment specification:
    Returns HTTP 200 with {"status": "ok"} when service is ready.
    """
    return {"status": "ok"}


@app.post("/decide", response_model=DecisionResponse, status_code=200)
def decide_case(case: ServiceCaseRequest) -> DecisionResponse:
    """Evaluate a single service case against policy rules D0-D6."""
    return evaluate_policy(case)


@app.post("/decide/upload", status_code=200)
async def decide_upload(file: UploadFile = File(...)):
    """Upload a JSON file containing a single case or an array of cases."""
    import json
    try:
        content = await file.read()
        data = json.loads(content.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON file: {str(exc)}")

    if isinstance(data, list):
        results = []
        for item in data:
            case = ServiceCaseRequest(**item)
            results.append(evaluate_policy(case).model_dump())
        return JSONResponse(content=results)
    elif isinstance(data, dict):
        case = ServiceCaseRequest(**data)
        return JSONResponse(content=evaluate_policy(case).model_dump())
    else:
        raise HTTPException(status_code=400, detail="JSON must be an object or an array of objects")


@app.get("/", response_class=FileResponse)
def index_page():
    """Serve the single-page application at /."""
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        return JSONResponse({"status": "ok", "message": "Bruviti Service Running"})
    return FileResponse(str(index_file))
