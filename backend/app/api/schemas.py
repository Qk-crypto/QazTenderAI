from __future__ import annotations

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class Bid(BaseModel):
    supplier_id: str = Field(..., examples=["SUP-001"])
    supplier_name: str = Field(..., examples=["Supplier A"])
    unit_price: float = Field(..., examples=[12345.0])


class Item(BaseModel):
    item_id: str = Field(..., examples=["ITEM-001"])
    name: str = Field(..., examples=["Laptop"])
    quantity: float = Field(..., examples=[10])
    unit: str = Field(..., examples=["pcs"])


class TenderInput(BaseModel):
    tender_id: str
    title: str
    category: str
    region: str
    currency: str = "EUR"
    spec_text: str
    items: List[Item] = Field(default_factory=list)
    bids: List[Bid] = Field(default_factory=list)
    participants_count: int = 0


class AnalyzeTextRequest(BaseModel):
    text: str
    tender_title: Optional[str] = None
    category: Optional[str] = None
    region: Optional[str] = None
    currency: str = "EUR"
    items: Optional[List[Dict[str, Any]]] = None
    bids: Optional[List[Dict[str, Any]]] = None
    participants_count: Optional[int] = None
    debug: bool = False
    enable_webintel: bool = True


class AnalyzeUrlRequest(BaseModel):
    url: str
    tender_title: Optional[str] = None
    category: Optional[str] = None
    region: Optional[str] = None
    currency: str = "EUR"
    items: Optional[List[Dict[str, Any]]] = None
    bids: Optional[List[Dict[str, Any]]] = None
    participants_count: Optional[int] = None
    debug: bool = False
    enable_webintel: bool = True


class AnalysisResult(BaseModel):
    canonical_text_hash: str
    spec_text: str
    risk_score: float
    suspicious_fragments: List[Dict[str, Any]] = Field(default_factory=list)
    price_intelligence: Dict[str, Any]
    history_intelligence: Dict[str, Any]
    risk_category: Optional[str] = None
    factors: Optional[Dict[str, float]] = None
    web_intel: Optional[Dict[str, Any]] = None
    graphs: Optional[Dict[str, Any]] = None
    explainability: Optional[Dict[str, Any]] = None
    canonical_text: Optional[str] = None
    debug: Optional[Dict[str, Any]] = None


class ExtractResponse(BaseModel):
    title: str
    spec_text: str
    items: List[Dict[str, Any]] = Field(default_factory=list)
