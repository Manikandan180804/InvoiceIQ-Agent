"""
Unit Tests for Pydantic Schema and JSON Export
"""

import sys
import os
import unittest

# Add project root to path so `src` package is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.schema import ExtractedDocument, HeaderFields, VendorBuyer, LineItem, SummaryFields, get_json_schema

class TestSchema(unittest.TestCase):
    def test_schema_validity(self):
        doc = ExtractedDocument(
            schema_version="1.0",
            document_type="invoice",
            source_file="test_invoice.pdf",
            extraction_status="ok",
            header=HeaderFields(
                document_number="INV-100",
                issue_date="2026-08-15",
                vendor=VendorBuyer(name="Test Vendor Inc"),
                currency="USD"
            ),
            line_items=[
                LineItem(description="Item 1", quantity=2.0, unit_price=50.0, line_total=100.0, confidence=1.0)
            ],
            summary=SummaryFields(subtotal=100.0, grand_total=100.0),
            overall_confidence=0.95
        )

        dumped = doc.model_dump()
        self.assertEqual(dumped["document_type"], "invoice")
        self.assertEqual(dumped["header"]["document_number"], "INV-100")
        self.assertEqual(len(dumped["line_items"]), 1)
        self.assertEqual(dumped["summary"]["grand_total"], 100.0)

        json_schema = get_json_schema()
        self.assertIn("properties", json_schema)
        self.assertIn("document_type", json_schema["properties"])

if __name__ == "__main__":
    unittest.main()
