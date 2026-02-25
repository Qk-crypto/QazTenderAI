from __future__ import annotations

from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from .schemas import TenderInput, AnalysisResult, AnalyzeTextRequest, AnalyzeUrlRequest, ExtractResponse
from ..ingestion.acquire import acquire_from_text, acquire_from_url, acquire_from_file_bytes, AcquireError
from ..services.unified_analyzer import analyze_document
from ..ingestion.pipeline import to_canonical
from ..extraction.item_extractor import extract_items_from_text

router = APIRouter()


def _extract_basic(acquired, *, currency: str = "EUR", tender_title: str | None = None) -> dict:
    canonical = to_canonical(acquired)
    text = canonical.canonical_text or ""
    first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    title = (tender_title or first_line or "Untitled tender")[:140]

    items_ext = extract_items_from_text(text, default_currency=currency)
    items = [
        {
            "item_id": f"I{i+1}",
            "name": it.name,
            "quantity": float(it.quantity) if it.quantity is not None else 1.0,
            "unit": it.unit or "pcs",
            "unit_price": float(it.unit_price) if it.unit_price is not None else 0.0,
            "currency": it.currency or currency,
        }
        for i, it in enumerate(items_ext)
    ]
    if not items:
        items = [{"item_id": "I1", "name": "Item", "quantity": 1.0, "unit": "pcs", "unit_price": 0.0, "currency": currency}]
    return {"title": title, "spec_text": text or "DEMO: empty spec_text", "items": items}


@router.post("/analyze", response_model=AnalysisResult, tags=["analysis"])
def analyze_structured(payload: TenderInput):
    acquired = acquire_from_text(payload.spec_text, source=f"tender:{payload.tender_id}")
    res = analyze_document(
        acquired,
        tender_title=payload.title,
        category=payload.category,
        region=payload.region,
        currency=payload.currency,
        items=[i.model_dump() for i in payload.items] if payload.items else None,
        bids=[b.model_dump() for b in payload.bids] if payload.bids else None,
        participants_count=payload.participants_count,
        debug=False,
        enable_webintel=True,
    )
    return JSONResponse(content=res)


@router.post("/analyze/text", response_model=AnalysisResult, tags=["analysis"])
def analyze_text(payload: AnalyzeTextRequest):
    acquired = acquire_from_text(payload.text, source="pasted")
    res = analyze_document(
        acquired,
        tender_title=payload.tender_title,
        category=payload.category,
        region=payload.region,
        currency=payload.currency,
        items=payload.items,
        bids=payload.bids,
        participants_count=payload.participants_count,
        debug=payload.debug,
        enable_webintel=payload.enable_webintel,
    )
    return JSONResponse(content=res)


@router.post("/analyze/url", response_model=AnalysisResult, tags=["analysis"])
def analyze_url(payload: AnalyzeUrlRequest):
    try:
        acquired = acquire_from_url(payload.url)
    except AcquireError as e:
        raise HTTPException(status_code=400, detail=str(e))
    res = analyze_document(
        acquired,
        tender_title=payload.tender_title,
        category=payload.category,
        region=payload.region,
        currency=payload.currency,
        items=payload.items,
        bids=payload.bids,
        participants_count=payload.participants_count,
        debug=payload.debug,
        enable_webintel=payload.enable_webintel,
    )
    return JSONResponse(content=res)


@router.post("/analyze/file", response_model=AnalysisResult, tags=["analysis"])
async def analyze_file(
    file: UploadFile = File(...),
    tender_title: str | None = None,
    category: str | None = None,
    region: str | None = None,
    currency: str = "EUR",
    debug: bool = False,
    enable_webintel: bool = True,
):
    data = await file.read()
    acquired = acquire_from_file_bytes(file.filename or "upload", data, content_type=file.content_type)
    res = analyze_document(
        acquired,
        tender_title=tender_title,
        category=category,
        region=region,
        currency=currency,
        items=None,
        bids=None,
        participants_count=None,
        debug=debug,
        enable_webintel=enable_webintel,
    )
    return JSONResponse(content=res)


@router.post("/extract/file", response_model=ExtractResponse, tags=["extract"])
async def extract_file(file: UploadFile = File(...), tender_title: str | None = None, currency: str = "EUR"):
    data = await file.read()
    acquired = acquire_from_file_bytes(file.filename or "upload", data, content_type=file.content_type)
    return JSONResponse(content=_extract_basic(acquired, currency=currency, tender_title=tender_title))


@router.post("/extract/url", response_model=ExtractResponse, tags=["extract"])
def extract_url(payload: AnalyzeUrlRequest):
    try:
        acquired = acquire_from_url(payload.url)
    except AcquireError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return JSONResponse(content=_extract_basic(acquired, currency=payload.currency, tender_title=payload.tender_title))


@router.get("/demo", response_model=AnalysisResult, tags=["demo"])
def demo_payload():
    demo_text = (
        "Supply of laptops for a public school\n"
        "Laptop 15.6 inch i5 16GB 512GB SSD, qty 30, unit price 900 EUR\n"
        "Requirements: only brand X, model Y, no equivalent allowed; warranty 36 months.\n"
        "Delivery: 3 days.\n"
    )
    acquired = acquire_from_text(demo_text, source="demo")
    extracted = _extract_basic(acquired, currency="EUR", tender_title="Demo tender")
    analysis = analyze_document(
        acquired,
        tender_title=extracted["title"],
        category="IT_EQUIPMENT",
        region="EU",
        currency="EUR",
        items=extracted["items"],
        bids=[{"supplier_id": "S1", "supplier_name": "Bidder", "unit_price": float(extracted["items"][0].get("unit_price") or 900.0)}],
        participants_count=1,
        debug=True,
        enable_webintel=True,
    )
    return JSONResponse(content=analysis)
