# Validation Logic and Failure Cases Note
## Document Data Extractor (Advanced)

**Version:** 1.0  
**Author:** AI Engineering Team  
**Date:** August 16, 2026  

---

## 1. Overview of Validation Architecture

The Document Data Extractor separates **extraction** from **validation**. Extraction uses vision-capable LLMs (or a high-precision regex heuristic engine) to map unstructured document content into structured JSON. Validation then executes **pure Python deterministic sanity checks** on the output without making assumptions about how values were extracted.

This two-stage approach ensures that arithmetic errors, inconsistent dates, or missing required fields are mechanically caught and flagged before results are returned to downstream systems.

---

## 2. Detailed Validation Rules & Sanity Checks

Every document processed by the pipeline undergoes five automated sanity checks:

### 2.1 Line Items Sum Check (`line_items_sum_matches_total`)
- **Logic:** Calculates the sum of all extracted line item totals:
  $$\text{Computed Subtotal} = \sum_{i=1}^{N} \text{line\_total}_i$$
  Compares this sum against the document's extracted `summary.subtotal` (or `summary.grand_total` if subtotal is omitted).
- **Tolerance:** Uses an absolute tolerance of `0.01` (in document currency) rather than a percentage tolerance, preventing large absolute errors on high-value invoices from hiding under percentage thresholds.
- **Outcome:**
  - `pass`: $|\text{Computed Subtotal} - \text{Reported Subtotal}| \le 0.01$
  - `fail`: Mismatch exceeds tolerance (e.g., line items sum to $1,500.00, but document claims subtotal is $1,620.00).
  - `not_applicable`: No line items present or no subtotal/grand total stated in the document.

### 2.2 Quantity $\times$ Price Check (`quantity_times_price`)
- **Logic:** Iterates through each extracted line item and verifies:
  $$\text{Expected Line Total} = \text{quantity} \times \text{unit\_price}$$
- **Tolerance:** `0.01` per line item to account for standard float/rounding conventions.
- **Outcome:**
  - `pass`: All checkable line items satisfy $\text{quantity} \times \text{unit\_price} = \text{line\_total}$.
  - `fail`: One or more line items fail the calculation (e.g., 3 units at $15.00 listed as $100.00).
  - `not_applicable`: Line items lack quantity or unit price values.

### 2.3 Date Validity & Chronology Check (`date_validity`)
- **Logic:** Parses `issue_date` and `due_date` strings using a flexible multi-format parser (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM/DD/YYYY`, `DD Mon YYYY`).
- **Rules:**
  1. Both dates must be parseable calendar dates.
  2. If both dates are present, verifies that $\text{due\_date} \ge \text{issue\_date}$.
- **Outcome:**
  - `pass`: Dates parse correctly and due date is on or after issue date.
  - `fail`: Unparseable date string OR due date precedes issue date (e.g., issue date 2026-08-15, due date 2026-08-01).
  - `not_applicable`: Neither issue date nor due date is present in document.

### 2.4 Currency Consistency Check (`currency_consistency`)
- **Logic:** Normalizes currency symbols (`$`, `€`, `£`, `₹`) and ISO codes (`USD`, `EUR`, `GBP`, `INR`) across all monetary fields.
- **Outcome:**
  - `pass`: Single consistent currency code detected across header and line items.
  - `fail`: Conflicting currency symbols detected (e.g., line items in USD, subtotal in EUR).

### 2.5 Required Fields Completeness (`required_fields_present`)
- **Logic:** Checks for mandatory baseline metadata based on detected document type:
  - **Invoice:** `document_number`, `issue_date`, `vendor.name`, `grand_total / subtotal`.
  - **Receipt:** `vendor.name`, `issue_date`, `grand_total`.
  - **Purchase Order:** `document_number`, `issue_date`, `vendor.name / buyer.name`, `grand_total / subtotal`.
- **Outcome:**
  - `pass`: All required fields present.
  - `fail`: One or more mandatory fields are `null`.

---

## 3. Confidence Scoring & Status Determination

The pipeline computes an overall document confidence score $C \in [0.0, 1.0]$ based on field-level extraction scores and validation check outcomes:

1. **Base Field Confidence:** Average confidence of key fields (`document_number`, `issue_date`, `vendor.name`, `grand_total`, `line_items`).
2. **Validation Penalties:**
   - Failed arithmetic check (`line_items_sum_matches_total`): $-0.25$
   - Failed line math (`quantity_times_price`): $-0.20$
   - Missing required fields (`required_fields_present`): $-0.20$
   - Failed date check (`date_validity`): $-0.15$
3. **Extraction Status Assignment:**
   - `ok`: Overall confidence $\ge 0.85$ and ZERO failed validation checks.
   - `needs_review`: Overall confidence $< 0.85$ OR one or more validation checks failed.
   - `failed`: Overall confidence $< 0.35$ or critical ingestion collapse.

---

## 4. Known Failure Cases & Edge Cases

The following real-world edge cases have been identified along with the agent's explicit handling strategy:

| Failure Mode / Edge Case | Description | Agent Handling & Behavior |
|---|---|---|
| **Low-Quality Scanned Images** | Low DPI or blurry scans cause OCR digit misreads (e.g., "8" read as "3"). | Arithmetic checks (`line_items_sum_matches_total`) fail; document status set to `needs_review` with confidence penalty. Values are never silently guessed. |
| **Tax-Inclusive Line Pricing** | Receipts where line item prices include tax, but tax is listed separately at the bottom. | Line item totals sum to grand total, but subtotal check fails. System flags `line_items_sum_matches_total` as `fail` with detailed breakdown message. |
| **Multi-Currency Documents** | International invoices with line items in local currency and subtotal in USD. | `currency_consistency` check flags conflicting currencies. System retains original currency values and sets status to `needs_review` (no auto-conversion in v1). |
| **Page-Break Line Item Splitting** | Multi-page PDFs where line items wrap across pages. | Line items are concatenated in page order during ingestion before summary computation, preventing lost items. |
| **Handwritten Annotations / Stamps** | Stamped text overlapping printed numbers. | If extraction confidence drops below 0.60, the pipeline triggers a targeted repair retry pass. If still unresolvable, field set to `null` with `needs_review`. |
| **Missing Optional Metadata** | Receipts missing due date or buyer address. | Missing optional fields produce `null` values with `not_applicable` validation status, avoiding false alarms on valid simple receipts. |

---

## 5. Auditability & Transparency Guarantee

Every JSON response emitted by the Document Data Extractor includes:
1. `extraction_status`: Clear top-level status (`ok`, `needs_review`, `failed`).
2. `field_confidence`: Individual confidence scores for every extracted field path.
3. `validation`: Array of validation check objects containing machine-readable check names, results (`pass`/`fail`/`not_applicable`), and human-readable detail messages.
