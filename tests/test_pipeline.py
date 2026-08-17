"""
Integration Tests for Document Data Extractor Pipeline
"""

import sys
import os
import unittest

# Add project root to path so `src` package is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.pipeline import run_pipeline
from src.generate_samples import generate_all, SAMPLES_DIR

class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        generate_all()

    def test_pipeline_invoice_pdf(self):
        file_path = os.path.join(SAMPLES_DIR, "invoice_tabular_techcorp.pdf")
        doc = run_pipeline(file_path)

        self.assertEqual(doc.document_type, "invoice")
        self.assertEqual(doc.extraction_status, "ok")
        self.assertEqual(doc.header.vendor.name, "TechCorp Solutions Inc.")
        self.assertEqual(doc.summary.grand_total, 1620.0)
        self.assertGreaterEqual(doc.overall_confidence, 0.85)

    def test_pipeline_receipt_txt(self):
        file_path = os.path.join(SAMPLES_DIR, "receipt_digital_services.txt")
        doc = run_pipeline(file_path)

        self.assertEqual(doc.document_type, "receipt")
        self.assertEqual(doc.header.document_number, "REC-2026-55")
        self.assertEqual(doc.summary.grand_total, 49.0)
        self.assertGreaterEqual(doc.overall_confidence, 0.85)

    def test_pipeline_po_pdf(self):
        file_path = os.path.join(SAMPLES_DIR, "po_standard_enterprise.pdf")
        doc = run_pipeline(file_path)

        self.assertEqual(doc.document_type, "purchase_order")
        self.assertEqual(doc.summary.grand_total, 5400.0)
        self.assertEqual(len(doc.line_items), 2)

if __name__ == "__main__":
    unittest.main()
