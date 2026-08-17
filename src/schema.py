"""
Document Data Extractor Schema Definition
Pydantic Models conforming to Document Data Extractor PRD Section 7
"""

from typing import List, Optional, Dict, Literal
from pydantic import BaseModel, Field

class VendorBuyer(BaseModel):
    name: Optional[str] = Field(default=None, description="Name of vendor or buyer entity")
    address: Optional[str] = Field(default=None, description="Full address of vendor or buyer entity")

class HeaderFields(BaseModel):
    document_number: Optional[str] = Field(default=None, description="Invoice, receipt, or PO identifier string")
    issue_date: Optional[str] = Field(default=None, description="Date of document issuance in YYYY-MM-DD format")
    due_date: Optional[str] = Field(default=None, description="Due date for payment in YYYY-MM-DD format")
    vendor: VendorBuyer = Field(default_factory=VendorBuyer, description="Vendor / seller details")
    buyer: VendorBuyer = Field(default_factory=VendorBuyer, description="Buyer / customer details")
    currency: Optional[str] = Field(default=None, description="Currency code or symbol (e.g. USD, EUR, INR, $)")

class LineItem(BaseModel):
    description: str = Field(description="Description of item or service")
    quantity: Optional[float] = Field(default=None, description="Quantity ordered/purchased")
    unit_price: Optional[float] = Field(default=None, description="Price per unit")
    line_total: Optional[float] = Field(default=None, description="Total amount for this line item")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Field confidence score 0.0 to 1.0")

class SummaryFields(BaseModel):
    subtotal: Optional[float] = Field(default=None, description="Subtotal before tax, discount, or shipping")
    tax: Optional[float] = Field(default=None, description="Total tax amount")
    discount: Optional[float] = Field(default=None, description="Discount amount applied")
    shipping: Optional[float] = Field(default=None, description="Shipping or handling fee")
    grand_total: Optional[float] = Field(default=None, description="Grand total amount")
    amount_paid: Optional[float] = Field(default=None, description="Amount paid so far")
    balance_due: Optional[float] = Field(default=None, description="Remaining balance due")

class PaymentMeta(BaseModel):
    method: Optional[str] = Field(default=None, description="Payment method used (e.g. Credit Card, Wire, Cash)")
    terms: Optional[str] = Field(default=None, description="Payment terms (e.g. Net 30, Due on Receipt)")

class ValidationResult(BaseModel):
    check: Literal[
        "line_items_sum_matches_total",
        "date_validity",
        "currency_consistency",
        "quantity_times_price",
        "required_fields_present"
    ] = Field(description="Name of the validation check")
    result: Literal["pass", "fail", "not_applicable"] = Field(description="Result of the check")
    message: str = Field(description="Human-readable detail message explaining the validation outcome")

class ExtractedDocument(BaseModel):
    schema_version: str = Field(default="1.0", description="Version of the JSON schema")
    document_type: Literal["invoice", "receipt", "purchase_order"] = Field(
        description="Detected or specified type of business document"
    )
    source_file: str = Field(default="", description="Filename or path of ingested source file")
    extraction_status: Literal["ok", "needs_review", "failed"] = Field(
        default="ok", description="Overall status of extraction after validation"
    )
    header: HeaderFields = Field(default_factory=HeaderFields, description="Document header metadata")
    line_items: List[LineItem] = Field(default_factory=list, description="Extracted line items array")
    summary: SummaryFields = Field(default_factory=SummaryFields, description="Extracted financial summary fields")
    payment_meta: PaymentMeta = Field(default_factory=PaymentMeta, description="Payment method and terms")
    field_confidence: Dict[str, float] = Field(
        default_factory=dict, description="Mapping of field paths to confidence scores (0.0 to 1.0)"
    )
    validation: List[ValidationResult] = Field(
        default_factory=list, description="Array of validation check results"
    )
    overall_confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Overall document extraction confidence score")


def get_json_schema() -> dict:
    """Returns the JSON schema dict for ExtractedDocument."""
    return ExtractedDocument.model_json_schema()
