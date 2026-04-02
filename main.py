"""
Building Sustainability Audit API
POST /audit/report  → returns a downloadable PDF
"""

import json
import io
import sys
import os
from typing import List, Optional

from fastapi import FastAPI, Form, File, UploadFile, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

# Ensure local modules are importable
sys.path.insert(0, os.path.dirname(__file__))

from models import AuditInput
from calculations import run_calculations
from visuals import sankey_chart, waterfall_chart, benchmark_gauge, enduse_pie
from report import generate_pdf

app = FastAPI(
    title="Building Sustainability Audit API",
    description=(
        "Accepts building inputs and returns a professional PDF sustainability report "
        "with energy metrics, carbon analysis, retrofit measures, and financial analysis."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

REQUIRED_FIELDS = [
    "postal_code", "building_type", "floor_area_m2",
    "year_built", "heating_system", "cooling_system",
]


@app.post(
    "/audit/report",
    summary="Generate Sustainability Audit Report",
    response_description="PDF sustainability report (application/pdf)",
)
async def generate_audit_report(
    data: str = Form(..., description="JSON string matching AuditInput schema"),
    pdfs: List[UploadFile] = File(default=[], description="Optional floor plan / MEP PDF uploads"),
):
    # ── Parse and validate JSON input ─────────────────────────────────────────
    try:
        raw = json.loads(data)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON in 'data' field: {exc}")

    # Check mandatory fields before Pydantic so we can return descriptive errors
    missing = [f for f in REQUIRED_FIELDS if not raw.get(f)]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "Missing mandatory input fields",
                "missing_fields": missing,
                "message": (
                    f"The following required fields must be provided: {', '.join(missing)}. "
                    "Please complete these fields in the front-end form and resubmit."
                ),
            },
        )

    try:
        inp = AuditInput(**raw)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors())

    inp_dict = inp.model_dump()

    # ── Read uploaded PDFs ────────────────────────────────────────────────────
    uploaded_pdf_bytes: List[bytes] = []
    for upload in pdfs:
        if upload.filename and upload.filename.lower().endswith(".pdf"):
            content = await upload.read()
            uploaded_pdf_bytes.append(content)
            # Add filename to input dict for report appendix listing
            inp_dict.setdefault("uploaded_pdfs", [])
            if upload.filename not in inp_dict["uploaded_pdfs"]:
                inp_dict["uploaded_pdfs"].append(upload.filename)

    # ── Run calculations ──────────────────────────────────────────────────────
    try:
        results = run_calculations(inp_dict)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Calculation error: {exc}",
        )

    # ── Generate charts ───────────────────────────────────────────────────────
    charts = {}
    try:
        charts["sankey"]    = sankey_chart(results, inp_dict)
        charts["waterfall"] = waterfall_chart(results)
        charts["benchmark"] = benchmark_gauge(results["site_eui"], results["montreal_rating"])
        charts["enduse_pie"] = enduse_pie(results["end_uses_kWh_m2"])
    except Exception as exc:
        # Charts are non-critical; log and continue
        print(f"[WARN] Chart generation error: {exc}")

    # ── Compile PDF ───────────────────────────────────────────────────────────
    try:
        pdf_bytes = generate_pdf(inp_dict, results, charts, uploaded_pdf_bytes)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"PDF generation error: {exc}",
        )

    building_slug = (
        inp.building_type.lower().replace(" ", "_")
        + f"_{inp.postal_code}"
    )
    filename = f"sustainability_audit_{building_slug}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/")
def frontend():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))


@app.get("/health")
def health():
    return {"status": "ok", "service": "sustainability-audit-api"}


@app.get("/building-types")
def building_types():
    return {
        "supported_types": [
            "Office", "Hospital", "School", "Retail",
            "Warehouse", "Hotel", "Restaurant", "Residential",
        ]
    }


@app.get("/heating-systems")
def heating_systems():
    return {
        "supported_systems": [
            "Natural Gas Boiler", "Natural Gas Furnace",
            "Electric Baseboard", "Heat Pump",
            "District Heating", "Oil Boiler",
        ]
    }
