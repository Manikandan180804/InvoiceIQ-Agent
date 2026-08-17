"""
Unit Tests for Validator Sanity Checks per PRD Section 5.4 & Scoring Requirements
"""

import sys
import os
import unittest

# Add project root to path so `src` package is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.schema import ExtractedDocument, HeaderFields, VendorBuyer, LineItem, SummaryFields
from src.validator import (
    validate_line_items_sum,
    validate_quantity_times_price,
    validate_date_validity,
    validate_currency_consistency,
    validate_required_fields_present,
    run_all_validations
)

class TestValidator(unittest.TestCase):
    def test_line_items_sum_pass(self):
        doc = ExtractedDocument(
            document_type="invoice",
            line_items=[
                LineItem(description="A", quantity=1, unit_price=10.0, line_total=10.0),
                LineItem(description="B", quantity=2, unit_price=20.0, line_total=40.0)
            ],
            summary=SummaryFields(subtotal=50.0, grand_total=50.0)
        )
        res = validate_line_items_sum(doc)
        self.assertEqual(res.result, "pass")

    def test_line_items_sum_injected_error_catch(self):
        """Validates that arithmetic errors injected in line items are 100% caught."""
        doc = ExtractedDocument(
            document_type="invoice",
            line_items=[
                LineItem(description="A", quantity=1, unit_price=10.0, line_total=10.0),
                LineItem(description="B", quantity=2, unit_price=20.0, line_total=40.0)
            ],
            summary=SummaryFields(subtotal=999.99, grand_total=999.99)
        )
        res = validate_line_items_sum(doc)
        self.assertEqual(res.result, "fail")
        self.assertIn("Arithmetic mismatch", res.message)

    def test_quantity_times_price_injected_error_catch(self):
        """Validates line item math check detects quantity x unit_price != line_total."""
        doc = ExtractedDocument(
            document_type="invoice",
            line_items=[
                LineItem(description="Product X", quantity=3.0, unit_price=15.0, line_total=100.0)
            ],
            summary=SummaryFields(grand_total=100.0)
        )
        res = validate_quantity_times_price(doc)
        self.assertEqual(res.result, "fail")
        self.assertIn("Line 1", res.message)

    def test_date_validity_due_earlier_than_issue(self):
        doc = ExtractedDocument(
            document_type="invoice",
            header=HeaderFields(
                issue_date="2026-08-15",
                due_date="2026-08-01"
            )
        )
        res = validate_date_validity(doc)
        self.assertEqual(res.result, "fail")
        self.assertIn("earlier than issue_date", res.message)

    def test_required_fields_present_missing_vendor(self):
        doc = ExtractedDocument(
            document_type="invoice",
            header=HeaderFields(
                document_number="INV-001",
                issue_date="2026-08-15",
                vendor=VendorBuyer(name=None)
            ),
            summary=SummaryFields(grand_total=100.0)
        )
        res = validate_required_fields_present(doc)
        self.assertEqual(res.result, "fail")
        self.assertIn("header.vendor.name", res.message)

    def test_overall_confidence_penalty(self):
        doc = ExtractedDocument(
            document_type="invoice",
            header=HeaderFields(
                document_number="INV-001",
                issue_date="2026-08-15",
                vendor=VendorBuyer(name="TechCorp")
            ),
            line_items=[
                LineItem(description="Item 1", quantity=2.0, unit_price=50.0, line_total=100.0)
            ],
            summary=SummaryFields(subtotal=500.0, grand_total=500.0)
        )
        results, conf, status = run_all_validations(doc)
        self.assertEqual(status, "needs_review")
        self.assertLess(conf, 0.85)

if __name__ == "__main__":
    unittest.main()
