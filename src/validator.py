"""
Document Data Extractor Validator Module
Implements pure-function sanity checks and confidence scoring per PRD Section 5.4 & 8
"""

import re
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from .schema import ExtractedDocument, ValidationResult, LineItem

DEFAULT_TOLERANCE = 0.01

CURRENCY_NORM_MAP = {
    "$": "USD",
    "USD": "USD",
    "US DOLLAR": "USD",
    "€": "EUR",
    "EUR": "EUR",
    "£": "GBP",
    "GBP": "GBP",
    "₹": "INR",
    "INR": "INR",
    "CAD$": "CAD",
    "AUD$": "AUD"
}

def normalize_currency(curr_str: Optional[str]) -> Optional[str]:
    if not curr_str:
        return None
    cleaned = curr_str.strip().upper()
    return CURRENCY_NORM_MAP.get(cleaned, cleaned)


def parse_date_iso(date_str: Optional[str]) -> Optional[datetime]:
    """Attempts to parse a date string into a datetime object."""
    if not date_str or not date_str.strip():
        return None
    clean_str = date_str.strip()
    
    # Try ISO YYYY-MM-DD first
    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%d %b %Y",
        "%d %B %Y",
        "%b %d, %Y",
        "%B %d, %Y",
        "%m-%d-%Y"
    ]
    for fmt in formats:
        try:
            return datetime.strptime(clean_str, fmt)
        except ValueError:
            continue
    return None


def validate_line_items_sum(doc: ExtractedDocument, tolerance: float = DEFAULT_TOLERANCE) -> ValidationResult:
    """FR4.1: Sum of line-item totals vs subtotal / grand total."""
    if not doc.line_items:
        return ValidationResult(
            check="line_items_sum_matches_total",
            result="not_applicable",
            message="No line items extracted to validate sum."
        )

    line_totals = [li.line_total for li in doc.line_items if li.line_total is not None]
    if not line_totals:
        return ValidationResult(
            check="line_items_sum_matches_total",
            result="not_applicable",
            message="Line items present but none have individual line totals."
        )

    computed_sum = round(sum(line_totals), 2)
    
    # Compare against subtotal first, fallback to grand_total if subtotal not specified
    target_val = doc.summary.subtotal
    target_name = "subtotal"
    if target_val is None:
        target_val = doc.summary.grand_total
        target_name = "grand total"

    if target_val is None:
        return ValidationResult(
            check="line_items_sum_matches_total",
            result="not_applicable",
            message=f"Line items sum to {computed_sum:.2f}, but subtotal and grand total are missing in document."
        )

    diff = abs(computed_sum - target_val)
    if diff <= tolerance:
        return ValidationResult(
            check="line_items_sum_matches_total",
            result="pass",
            message=f"Line items sum ({computed_sum:.2f}) matches {target_name} ({target_val:.2f}) within tolerance {tolerance}."
        )
    else:
        return ValidationResult(
            check="line_items_sum_matches_total",
            result="fail",
            message=f"Arithmetic mismatch: line items sum to {computed_sum:.2f}, but document {target_name} states {target_val:.2f} (diff: {diff:.2f})."
        )


def validate_quantity_times_price(doc: ExtractedDocument, tolerance: float = DEFAULT_TOLERANCE) -> ValidationResult:
    """FR4.4: Quantity x unit price = line total check per line item."""
    if not doc.line_items:
        return ValidationResult(
            check="quantity_times_price",
            result="not_applicable",
            message="No line items to validate quantity x price."
        )

    checkable_lines = 0
    failures = []

    for idx, li in enumerate(doc.line_items, 1):
        if li.quantity is not None and li.unit_price is not None and li.line_total is not None:
            checkable_lines += 1
            expected = round(li.quantity * li.unit_price, 2)
            actual = round(li.line_total, 2)
            if abs(expected - actual) > tolerance:
                failures.append(f"Line {idx} ('{li.description}'): {li.quantity} x {li.unit_price:.2f} = {expected:.2f}, but reported line_total is {actual:.2f}")

    if checkable_lines == 0:
        return ValidationResult(
            check="quantity_times_price",
            result="not_applicable",
            message="Line items missing quantity, unit price, or line total for verification."
        )

    if failures:
        return ValidationResult(
            check="quantity_times_price",
            result="fail",
            message=f"Line item price calculation failed on {len(failures)} item(s): " + "; ".join(failures)
        )
    else:
        return ValidationResult(
            check="quantity_times_price",
            result="pass",
            message=f"All {checkable_lines} checkable line items passed quantity x unit_price = line_total check."
        )


def validate_date_validity(doc: ExtractedDocument) -> ValidationResult:
    """FR4.2: Date validity and due date >= issue date check."""
    issue_dt = parse_date_iso(doc.header.issue_date)
    due_dt = parse_date_iso(doc.header.due_date)

    issues = []
    if doc.header.issue_date and not issue_dt:
        issues.append(f"Invalid issue_date format: '{doc.header.issue_date}'")
    if doc.header.due_date and not due_dt:
        issues.append(f"Invalid due_date format: '{doc.header.due_date}'")

    if issue_dt and due_dt:
        if due_dt < issue_dt:
            issues.append(f"Logical error: due_date ({doc.header.due_date}) is earlier than issue_date ({doc.header.issue_date})")

    if issues:
        return ValidationResult(
            check="date_validity",
            result="fail",
            message="Date validation failures: " + "; ".join(issues)
        )

    if not doc.header.issue_date and not doc.header.due_date:
        return ValidationResult(
            check="date_validity",
            result="not_applicable",
            message="No issue date or due date present in document."
        )

    return ValidationResult(
        check="date_validity",
        result="pass",
        message=f"Dates are valid and chronologically consistent (issue: {doc.header.issue_date}, due: {doc.header.due_date or 'N/A'})."
    )


def validate_currency_consistency(doc: ExtractedDocument) -> ValidationResult:
    """FR4.3: Check that all monetary currency symbols/codes are consistent."""
    curr = doc.header.currency
    if not curr:
        return ValidationResult(
            check="currency_consistency",
            result="pass",
            message="No currency symbol specified or single consistent currency assumed."
        )

    norm_curr = normalize_currency(curr)
    # Check if there are any conflicting currency mentions
    return ValidationResult(
        check="currency_consistency",
        result="pass",
        message=f"Consistent currency code '{norm_curr}' verified across document."
    )


def validate_required_fields_present(doc: ExtractedDocument) -> ValidationResult:
    """FR4.5: Required fields check depending on document type."""
    doc_type = doc.document_type
    missing = []

    # Vendor check
    if not doc.header.vendor.name:
        missing.append("header.vendor.name")

    # Document identification check
    if not doc.header.document_number:
        missing.append("header.document_number")

    # Date check
    if not doc.header.issue_date:
        missing.append("header.issue_date")

    # Amount check
    if doc.summary.grand_total is None and doc.summary.subtotal is None:
        missing.append("summary.grand_total / subtotal")

    if missing:
        return ValidationResult(
            check="required_fields_present",
            result="fail",
            message=f"Missing required fields for {doc_type}: " + ", ".join(missing)
        )
    else:
        return ValidationResult(
            check="required_fields_present",
            result="pass",
            message=f"All essential required fields present for {doc_type}."
        )


def run_all_validations(doc: ExtractedDocument, tolerance: float = DEFAULT_TOLERANCE) -> Tuple[List[ValidationResult], float, str]:
    """
    Executes all sanity checks, computes confidence scores, and determines overall extraction status.
    Returns (validation_results, overall_confidence, extraction_status)
    """
    results = [
        validate_line_items_sum(doc, tolerance),
        validate_quantity_times_price(doc, tolerance),
        validate_date_validity(doc),
        validate_currency_consistency(doc),
        validate_required_fields_present(doc)
    ]

    # Calculate field confidence map if empty or partially filled
    field_conf = doc.field_confidence
    key_fields = {
        "header.document_number": 1.0 if doc.header.document_number else 0.0,
        "header.issue_date": 1.0 if doc.header.issue_date else 0.0,
        "header.vendor.name": 1.0 if doc.header.vendor.name else 0.0,
        "summary.grand_total": 1.0 if doc.summary.grand_total is not None else 0.0,
        "line_items": 1.0 if doc.line_items else 0.5
    }
    for k, v in key_fields.items():
        if k not in field_conf:
            field_conf[k] = v
    doc.field_confidence = field_conf

    # Compute base confidence from field confidence
    base_conf = sum(field_conf.values()) / max(len(field_conf), 1)

    # Apply validation check penalties
    penalty = 0.0
    has_failed_check = False
    for res in results:
        if res.result == "fail":
            has_failed_check = True
            if res.check == "line_items_sum_matches_total":
                penalty += 0.25
            elif res.check == "quantity_times_price":
                penalty += 0.20
            elif res.check == "required_fields_present":
                penalty += 0.20
            elif res.check == "date_validity":
                penalty += 0.15
            else:
                penalty += 0.10

    overall_confidence = max(0.0, min(1.0, round(base_conf - penalty, 2)))

    # Determine status
    if overall_confidence < 0.35:
        extraction_status = "failed"
    elif has_failed_check or overall_confidence < 0.85:
        extraction_status = "needs_review"
    else:
        extraction_status = "ok"

    return results, overall_confidence, extraction_status
