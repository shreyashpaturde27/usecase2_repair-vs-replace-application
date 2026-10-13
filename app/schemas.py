"""Pydantic schemas for the Bruviti Repair vs Replace service."""

from typing import List, Optional
from pydantic import BaseModel, Field


class PartItem(BaseModel):
    sku: str = Field(..., description="Part SKU code")
    description: str = Field(..., description="Part description")
    price: Optional[float] = Field(None, description="Part price in currency units, or null")
    lead_time_days: Optional[int] = Field(None, description="Part lead time in days, or null")


class ServiceCaseRequest(BaseModel):
    case_id: str = Field(..., description="Unique case identifier")
    product_category: str = Field(..., description="One of the seven product categories in Appendix F")
    product_age_months: Optional[int] = Field(None, description="Product age in months, or null")
    purchase_price: Optional[float] = Field(None, description="Original purchase price paid by customer, or null")
    replacement_price: Optional[float] = Field(None, description="Current price of equivalent replacement model, or null")
    warranty_status: str = Field(..., description="in_warranty, extended, out_of_warranty, or unknown")
    fault_category: str = Field(..., description="One of the twelve fault categories in Appendix F")
    parts: Optional[List[PartItem]] = Field(default_factory=list, description="List of required replacement parts, or null")
    labour_hours: Optional[float] = Field(None, description="Estimated hours on site, or null")
    labour_rate_per_hour: Optional[float] = Field(None, description="Hourly labour rate, or null if missing in incomplete ticket")
    technician_travel_minutes: Optional[int] = Field(None, description="One way technician travel time in minutes, or null")
    prior_repairs_12m: Optional[int] = Field(0, description="Repairs on this unit in the last 12 months")
    customer_sentiment: Optional[str] = Field("neutral", description="negative, neutral, or positive")
    symptom_text: Optional[str] = Field("", description="Free text from customer or service ticket")


class DecisionResponse(BaseModel):
    case_id: str = Field(..., description="Case identifier echoed back unchanged")
    decision: str = Field(..., description="repair, replace, or escalate")
    estimated_repair_cost: Optional[float] = Field(None, description="Estimated repair cost, or null if cannot be computed")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    reason: str = Field(..., description="One sentence naming the rule or threshold that decided it")
