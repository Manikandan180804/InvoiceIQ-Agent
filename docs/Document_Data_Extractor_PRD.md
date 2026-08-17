# Product Requirements Document
## Document Data Extractor (Advanced)

**Version:** 1.0
**Status:** Draft
**Owner:** [Your Name]
**Last Updated:** August 16, 2026

---

## 1. Overview

The Document Data Extractor is an AI agent that ingests messy, real-world business documents — invoices, receipts, and purchase orders — in PDF, image, or plain-text form, and converts them into clean, validated, structured JSON. The system must work across multiple document layouts without per-layout hardcoding, and must self-check its own output for arithmetic and logical consistency before returning results.

This is fundamentally a **document understanding + extraction + validation pipeline**, not just an OCR wrapper. The differentiator between a "basic" and "advanced" version of this tool is the validation layer and layout generalization — both are first-class requirements here, not afterthoughts.

---

## 2. Problem Statement

Finance, procurement, and operations teams receive documents from dozens of vendors, each with its own template, field naming, currency format, and layout. Manual data entry from these documents is:

- **Slow** — a single invoice can take 2–5 minutes to key in by hand
- **Error-prone** — transposed digits, missed line items, mismatched totals
- **Inconsistent** — different people extract different fields, or interpret ambiguous fields differently
- **Hard to audit** — no systematic record of *why* an extracted value was trusted

Teams need a tool that extracts fields reliably regardless of source layout, flags likely errors automatically, and produces output that downstream systems (ERP, accounting software, spreadsheets) can consume without a human re-checking every field.

---

## 3. Goals

| Goal | Description |
|---|---|
| G1 | Extract key structured fields from invoices, receipts, and POs with high accuracy |
| G2 | Output strictly valid, schema-conformant JSON every time (never malformed) |
| G3 | Run automated sanity checks and surface confidence/validation status per document |
| G4 | Generalize across at least two visually distinct layouts per document type without layout-specific code |
| G5 | Be transparent about failure modes — the tool should say "I'm not sure" rather than silently guess |

### Non-Goals (v1)

- Full OCR engine development (we use existing OCR/vision capabilities, not build our own)
- Handling handwritten documents
- Multi-language documents (English only for v1)
- Real-time streaming extraction (batch/single-document only)
- Direct integration with accounting systems (JSON output only; integration is a future phase)

---

## 4. Target Users

- **Accounts payable / finance teams** processing vendor invoices in bulk
- **Procurement teams** reconciling purchase orders against receipts
- **Small business owners / freelancers** digitizing receipts for bookkeeping
- **Developers** who want a JSON extraction API to plug into their own workflows

---

## 5. Core Capabilities (Functional Requirements)

### 5.1 Document Ingestion
- **FR1.1** Accept PDF (text-based and scanned/image-based), common image formats (JPG, PNG), and plain text input.
- **FR1.2** Detect document type automatically (invoice / receipt / purchase order) where not explicitly specified.
- **FR1.3** Handle multi-page PDFs, correctly associating line items and totals that may span pages.

### 5.2 Field Extraction
- **FR2.1** Extract header-level metadata:
  - Document type
  - Document/invoice/PO number
  - Issue date, due date (where applicable)
  - Vendor/seller name and address
  - Buyer/customer name and address
  - Currency
- **FR2.2** Extract line-item table data:
  - Description
  - Quantity
  - Unit price
  - Line total
  - (Optional) tax rate per line, SKU/product code
- **FR2.3** Extract summary/financial fields:
  - Subtotal
  - Tax (itemized by type if present, e.g., CGST/SGST/VAT)
  - Discounts
  - Shipping/handling
  - Grand total
  - Amount paid / balance due (for receipts)
- **FR2.4** Extract payment metadata where present: payment method, payment terms, bank details (masked if sensitive).
- **FR2.5** Where a field is not present in the source document, output `null` rather than omitting the key or guessing.

### 5.3 Output Format
- **FR3.1** Output must conform to a fixed, versioned JSON schema (see Section 7).
- **FR3.2** Output must be valid JSON — verified programmatically before being returned, not just "probably" valid.
- **FR3.3** Every extracted field includes a per-field confidence score (0–1) and, where feasible, a reference to source location (page number, approximate bounding box, or line number) to support auditability.

### 5.4 Validation / Sanity Checks
- **FR4.1** **Arithmetic check:** sum of line-item totals + tax + shipping − discount = grand total (within a small rounding tolerance, e.g., ±0.01 in document currency).
- **FR4.2** **Date validity:** all dates parse to real calendar dates; due date is not earlier than issue date.
- **FR4.3** **Referential consistency:** currency symbol/code is consistent across all monetary fields in the document.
- **FR4.4** **Quantity × unit price = line total** check, per line item.
- **FR4.5** **Completeness check:** required fields for the detected document type (e.g., invoice number, total, vendor name) are present; missing required fields lower the document's overall confidence/status.
- **FR4.6** Each check produces a machine-readable result (`pass` / `fail` / `not_applicable`) plus a human-readable message, included in the output under a `validation` block — not just a single pass/fail flag for the whole document.
- **FR4.7** A document with one or more failed checks is still returned (not rejected) but is clearly flagged as `needs_review`.

### 5.5 Layout Generalization
- **FR5.1** The extractor must handle at least two structurally different layouts per document type (e.g., a tabular grid-style invoice vs. a narrative/list-style invoice) without layout-specific branching logic in the core extraction path.
- **FR5.2** Layout differences to withstand: line items in a table vs. a bulleted/paragraph list; totals at the bottom vs. in a sidebar; single-column vs. two-column headers; varying date formats (DD/MM/YYYY, MM-DD-YY, "12 Aug 2026").

---

## 6. Non-Functional Requirements

| Category | Requirement |
|---|---|
| Accuracy | ≥90% field-level extraction accuracy on the sample document set (Section 9) |
| Reliability | 100% of outputs are syntactically valid JSON matching the schema — zero malformed responses |
| Latency | Single document (≤5 pages) processed in under 30 seconds |
| Transparency | Every output includes validation results and confidence scores — no silent failures |
| Auditability | Extracted values are traceable back to source location where possible |
| Extensibility | Adding a third document type (e.g., "credit note") should not require rewriting the core pipeline |

---

## 7. Output JSON Schema (v1)

```json
{
  "schema_version": "1.0",
  "document_type": "invoice | receipt | purchase_order",
  "source_file": "string",
  "extraction_status": "ok | needs_review | failed",
  "header": {
    "document_number": "string | null",
    "issue_date": "YYYY-MM-DD | null",
    "due_date": "YYYY-MM-DD | null",
    "vendor": { "name": "string | null", "address": "string | null" },
    "buyer": { "name": "string | null", "address": "string | null" },
    "currency": "string | null"
  },
  "line_items": [
    {
      "description": "string",
      "quantity": "number | null",
      "unit_price": "number | null",
      "line_total": "number | null",
      "confidence": "number"
    }
  ],
  "summary": {
    "subtotal": "number | null",
    "tax": "number | null",
    "discount": "number | null",
    "shipping": "number | null",
    "grand_total": "number | null",
    "amount_paid": "number | null",
    "balance_due": "number | null"
  },
  "payment_meta": {
    "method": "string | null",
    "terms": "string | null"
  },
  "field_confidence": { "<field_path>": "number (0-1)" },
  "validation": [
    {
      "check": "line_items_sum_matches_total | date_validity | currency_consistency | quantity_times_price | required_fields_present",
      "result": "pass | fail | not_applicable",
      "message": "string"
    }
  ],
  "overall_confidence": "number (0-1)"
}
```

---

## 8. Validation Logic — Design Notes

- **Tolerance banding:** Arithmetic checks use a small absolute tolerance (default 0.01 in document currency, configurable) to absorb rounding artifacts from tax calculations, not a percentage tolerance, since percentage tolerance hides real errors on large invoices.
- **Partial data handling:** If line items are extracted but a grand total is missing (or vice versa), the check that depends on the missing value is marked `not_applicable`, not `fail` — a failed check should mean "we checked and it's wrong," not "we couldn't check."
- **Severity, not binary:** Required-field completeness and arithmetic checks are weighted differently when computing `overall_confidence` — a missing optional field (e.g., SKU) barely moves the score; a failed total-sum check moves it a lot.
- **Known failure cases** (to document in the deliverable note, Section 10):
  - Scanned documents with poor image quality causing OCR misreads of digits (e.g., "8" read as "3")
  - Multi-currency documents (e.g., subtotal in USD, tax in local currency) — flagged as `needs_review`, not auto-converted
  - Line items that wrap across a page break in multi-page PDFs
  - Handwritten annotations or stamps overlapping printed text
  - Documents with taxes embedded inline in unit prices (tax-inclusive pricing) rather than itemized

---

## 9. Deliverables

1. **Sample documents (varied layouts)** — at least 2 layout variants × 2–3 document types (invoice, receipt, PO), covering both clean digital PDFs and lower-quality scanned/image inputs.
2. **Extracted JSON per sample document** — conforming to the schema in Section 7, including validation results and confidence scores.
3. **Validation & failure-case note** — a written explanation of:
   - How each sanity check works and why
   - Tolerance and edge-case decisions
   - Known failure modes and how the system behaves when it hits them (fails gracefully vs. silently wrong)

---

## 10. Success Metrics

| Metric | Target |
|---|---|
| Field-level extraction accuracy | ≥90% across sample set |
| JSON validity rate | 100% |
| Arithmetic validation catch rate (injected errors) | ≥95% of deliberately-broken totals flagged |
| Layout generalization | Correctly extracts core fields from ≥2 distinct layouts per document type without layout-specific code paths |
| False "needs_review" rate | <10% of clean, correct documents incorrectly flagged |

---

## 11. Risks & Open Questions

- **OCR quality dependency:** Extraction accuracy is bounded by upstream OCR/vision quality on scanned documents — this PRD assumes a competent OCR/vision layer is available and treats OCR errors as an input-quality risk, not something this system fixes.
- **Ambiguous layouts:** Some documents mix conventions (e.g., totals appearing twice) — the extraction logic needs a tie-breaking rule (e.g., prefer the value closest to the bottom of the last page) that should be validated against real samples.
- **Currency detection:** Symbol-only currency indicators (e.g., "$") are ambiguous across regions (USD vs. CAD vs. AUD) — open question on whether to infer from vendor address or flag as low-confidence.
- **Schema evolution:** As new document types are added, need a versioning strategy so existing consumers of the JSON schema aren't broken.

---

## 12. Out of Scope (v1)

- Automated correction of failed validation checks (system flags, does not auto-fix)
- Direct write-back to ERP/accounting systems
- Multi-language OCR/extraction
- Handwriting recognition
