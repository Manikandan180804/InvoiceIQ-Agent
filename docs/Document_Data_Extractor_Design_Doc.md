# Design Document
## Document Data Extractor (Advanced)

**Version:** 1.0
**Status:** Draft
**Companion to:** Document Data Extractor (Advanced) — PRD v1.0
**Last Updated:** August 16, 2026

---

## 1. Purpose & Scope

This document describes the technical design for the Document Data Extractor: the system architecture, component responsibilities, data flow, extraction and validation algorithms, and key design decisions. It translates the requirements in the PRD (field extraction, schema-conformant JSON, sanity checks, multi-layout support) into a concrete, buildable system.

---

## 2. Goals of This Design

- Keep **extraction** and **validation** as cleanly separated stages, so validation logic never has to know how a field was extracted, and extraction never has to know what "correct" means.
- Achieve layout generalization by pushing layout-handling into the **understanding/reasoning layer (LLM)** rather than writing per-template parsers.
- Guarantee schema-valid output on every run, even on partial extraction failure — degrade gracefully instead of crashing or emitting malformed JSON.
- Design for auditability from day one: every field traceable to a confidence score and, where possible, a source location.

---

## 3. Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python | Best ecosystem for document/image processing and LLM tooling |
| Orchestration | LangGraph | Extraction is naturally a multi-step graph (classify → OCR → extract → validate → repair), not a single prompt call; LangGraph gives explicit state and conditional branching between these steps |
| LLM layer | LangChain + a single hosted vision-capable LLM API (Claude or GPT-4-class) | Vision-capable LLMs handle both text-based and scanned/image PDFs through one interface, and generalize across layouts without hand-written per-template rules; hosted-only keeps the extraction path (and structured-output support) consistent instead of maintaining a separate local fallback |
| API layer | Flask | Lightweight REST API to accept document uploads and return JSON |
| Document pre-processing | PyMuPDF / pdf2image + Pillow | Convert PDFs to page images and extract embedded text layer where present |
| Schema validation | Pydantic (or `jsonschema`) | Enforce the output schema mechanically — never trust the LLM's JSON on its own |
| Reliability layer | `tenacity` (retry/backoff) | Wraps every hosted LLM call to handle rate limits and transient failures — required since there's no local fallback to fall back on |
| Storage (samples/results) | Local filesystem for v1 (`/samples`, `/outputs`) | No DB needed for a single-user/batch tool at this stage |

---

## 4. High-Level Architecture

```
                ┌─────────────────────┐
   Upload  ───▶ │   Flask API Layer    │
 (PDF/Image/    │  POST /extract       │
   Text)        └──────────┬───────────┘
                            ▼
                ┌─────────────────────────────┐
                │   LangGraph Extraction       │
                │   Pipeline (state machine)   │
                └──────────────────────────────┘
                            │
      ┌───────────┬─────────┼─────────┬────────────┐
      ▼           ▼         ▼         ▼            ▼
 ┌─────────┐ ┌─────────┐ ┌────────┐ ┌─────────┐ ┌──────────┐
 │ Ingest &│ │ Doc Type│ │ Field  │ │Validate │ │  Repair /│
 │ Normalize│ │ Classify│ │Extract │ │ (sanity │ │  Retry   │
 │ (pages→ │ │ (invoice/│ │ (LLM,  │ │ checks) │ │ (if low  │
 │  images/│ │ receipt/│ │ layout-│ │         │ │confidence│
 │  text)  │ │  PO)    │ │agnostic)│ │         │ │ or fail) │
 └─────────┘ └─────────┘ └────────┘ └─────────┘ └──────────┘
                                                        │
                                                        ▼
                                        ┌────────────────────────┐
                                        │ Schema Enforcement      │
                                        │ (Pydantic validation)   │
                                        └───────────┬─────────────┘
                                                     ▼
                                        ┌────────────────────────┐
                                        │  Final JSON response    │
                                        │  (extraction_status,    │
                                        │  validation[], scores)  │
                                        └────────────────────────┘
```

---

## 5. Pipeline Stages (LangGraph Nodes)

### 5.1 Ingest & Normalize
- Detect input type (PDF / image / text).
- For PDFs: render each page to an image (for vision extraction) **and** attempt embedded-text extraction (for text-based PDFs, which is cheaper and more accurate than OCR when available).
- Output a normalized internal representation: `{pages: [{image, raw_text_or_null}], page_count}`.

### 5.2 Document Type Classification
- A single LLM call (small prompt, page 1 only) classifies the document as `invoice | receipt | purchase_order | unknown`.
- If the caller already specified the type explicitly via the API, this step is skipped.
- `unknown` short-circuits the graph and returns `extraction_status: failed` with an explanit message rather than forcing a guess downstream.

### 5.3 Field Extraction (the core layout-agnostic step)
- A single structured-extraction prompt is sent per document (or per page for multi-page), instructing the LLM to return fields matching the **target Pydantic schema** directly, using function-calling / structured-output mode rather than free text.
- This is *how* layout generalization is achieved: the model is asked to find semantic fields ("the grand total", "the vendor name") rather than fixed coordinates or regex patterns, so a table-style layout and a narrative-style layout are handled by the same prompt and code path (FR5.1).
- Each returned field is paired with a **confidence score** — requested explicitly in the prompt (self-reported by the model) and cross-checked against extraction consistency (see 5.5).
- For multi-page documents, line items from each page are merged in page order before summary fields are computed, handling line items that span a page break.
- **Rate limits & transient failures:** every call to the hosted LLM API is wrapped in a retry/backoff decorator (`tenacity`, exponential backoff, small fixed max attempts). This is a *different* retry from the confidence-driven repair in 5.6 — this one handles API-level failures (429s, timeouts, transient 5xxs), not low-quality extraction. On exhausted retries, the pipeline fails that document with `extraction_status: failed` and a clear error rather than hanging or silently returning partial data.
- **Cost tracking:** each LLM call's token usage (prompt + completion) is captured from the API response and logged per document, alongside which pipeline stage made the call (classification / extraction / repair). This is cheap to add now and becomes important once processing moves beyond single-document testing, since every call — including retries — is a paid request.

### 5.4 Post-Extraction Normalization
- Dates: parsed through a permissive parser (`dateutil`) that accepts multiple formats (DD/MM/YYYY, MM-DD-YY, "12 Aug 2026") and normalizes to `YYYY-MM-DD`. Unparseable dates become `null` with confidence 0, not a crash.
- Amounts: currency symbols/codes stripped from numeric fields into a separate `currency` field; numbers normalized to `float`.

### 5.5 Validation (Sanity Checks)
Implemented as **pure functions**, independent of the LLM, operating only on the already-extracted structured data:

```python
def check_line_items_sum(doc) -> ValidationResult:
    if not doc.line_items or doc.summary.subtotal is None:
        return ValidationResult("line_items_sum_matches_total", "not_applicable", ...)
    computed = sum(li.line_total for li in doc.line_items if li.line_total is not None)
    if abs(computed - doc.summary.subtotal) <= TOLERANCE:
        return ValidationResult(..., "pass", ...)
    return ValidationResult(..., "fail", f"Line items sum to {computed}, subtotal says {doc.summary.subtotal}")
```

Checks implemented (mirrors PRD §5.4):
1. `line_items_sum_matches_total`
2. `quantity_times_price` (per line item)
3. `date_validity` (parseable + due_date ≥ issue_date)
4. `currency_consistency` (all monetary fields share one currency)
5. `required_fields_present` (per document type)

Each returns `pass | fail | not_applicable` — never conflates "couldn't check" with "checked and it's wrong" (PRD design principle, §8).

### 5.6 Repair / Retry (conditional edge)
- If `overall_confidence` is below a threshold (e.g., 0.6) **or** a required field is missing, the graph routes back to a **targeted re-extraction**: instead of re-running the whole pipeline, only the low-confidence fields are re-prompted with a focused instruction ("re-read the total near the bottom of the document") and, if available, a higher-resolution crop of the relevant page region.
- Retry is bounded (max 1 retry) to keep latency predictable (NFR: <30s/document).
- If still unresolved after retry, the field is left as `null` with its low confidence intact, and the document is marked `needs_review` — never silently guessed.

### 5.7 Schema Enforcement
- The final assembled object is validated against the Pydantic model **before** it leaves the pipeline.
- If Pydantic validation fails (should be rare given structured-output extraction, but must be handled), the system does **not** return malformed JSON — it returns a minimal valid envelope: `{"extraction_status": "failed", "error": "...", "schema_version": "1.0"}`. This guarantees FR3.2 / NFR "100% valid JSON" holds even in the worst case.

---

## 6. API Design

```
POST /extract
  Content-Type: multipart/form-data
  Fields:
    file: <PDF | image>
    document_type_hint: "invoice" | "receipt" | "purchase_order" | null (optional)

  Response 200:
    <JSON per schema in PRD §7>

  Response 4xx:
    { "error": "unsupported_file_type" | "file_too_large" | ... }
```

- Synchronous for v1 (single document, <30s target latency makes sync acceptable).
- A `GET /schema` endpoint returns the current JSON schema + version, so consumers can validate independently and detect schema drift.

---

## 7. Data Model (Pydantic, abbreviated)

```python
class LineItem(BaseModel):
    description: str
    quantity: Optional[float]
    unit_price: Optional[float]
    line_total: Optional[float]
    confidence: float

class ValidationResult(BaseModel):
    check: str
    result: Literal["pass", "fail", "not_applicable"]
    message: str

class ExtractedDocument(BaseModel):
    schema_version: str = "1.0"
    document_type: Literal["invoice", "receipt", "purchase_order"]
    extraction_status: Literal["ok", "needs_review", "failed"]
    header: HeaderFields
    line_items: List[LineItem]
    summary: SummaryFields
    payment_meta: PaymentMeta
    field_confidence: Dict[str, float]
    validation: List[ValidationResult]
    overall_confidence: float
```

This model is the single source of truth for output shape — both the extraction prompt's structured-output schema and the API response are generated from it, so they can't drift apart.

---

## 8. Layout Generalization Strategy (Design Rationale)

Rather than building per-vendor/per-template parsers (brittle, doesn't scale past a handful of layouts), the design relies on:

1. **Semantic, not positional, extraction** — the LLM is prompted for meaning ("find the grand total"), not position ("read cell at row 12, col 4").
2. **A single extraction prompt + schema for all layouts within a document type** — layout variation is absorbed by the model's language understanding, not by branching code.
3. **Confidence-driven repair (5.6)** as the fallback for layouts that confuse the first-pass extraction, rather than adding new layout-specific code every time a new template is seen.

Trade-off: this pushes accuracy risk onto the LLM's extraction quality rather than deterministic parsing. This is mitigated by the validation layer (Section 5.5), which is layout-independent and catches inconsistent extraction regardless of *why* it went wrong.

---

## 9. Error Handling & Failure Modes

| Failure | Handling |
|---|---|
| Unreadable/corrupted file | Return `400` before entering the pipeline |
| OCR/vision misreads a digit | Caught downstream by arithmetic validation checks (flagged `needs_review`, not silently wrong) |
| Document type unclear | `extraction_status: failed`, explicit error message, no forced classification |
| Multi-currency document | `currency_consistency` check fails → `needs_review`; no auto-conversion (explicit non-goal) |
| LLM returns fields outside schema | Rejected by Pydantic at the enforcement stage; falls back to minimal valid envelope |
| Line items split across a page break | Handled by merging line items across pages before summary computation (5.3) |
| Retry still low-confidence | Field kept as `null`/low-confidence, document flagged, never guessed silently |

---

## 10. Testing Strategy

- **Unit tests** for each validation function in isolation (Section 5.5), including deliberately-broken inputs (mismatched totals, invalid dates, mixed currencies) to confirm the ≥95% injected-error catch rate target from the PRD.
- **Golden-file tests**: run the full pipeline against the sample document set (PRD deliverable) and diff output against hand-verified expected JSON, tracking field-level accuracy over time.
- **Schema tests**: confirm `ExtractedDocument` always round-trips to valid JSON, including the failure-envelope path.
- **Layout regression tests**: at least one test document per layout variant, run on every change to the extraction prompt, to catch regressions when the prompt is tuned for a new layout.

---

## 11. Deployment & Operational Notes

- v1: single-process Flask app, synchronous request handling, suitable for local/dev use and small-batch processing.
- Configuration (tolerance values, retry limits, confidence thresholds) externalized to a config file, not hardcoded, so validation strictness can be tuned without code changes.
- Logging: every pipeline run logs stage-by-stage timing, per-call token usage/cost, and the final `validation[]` block, to support both debugging extraction quality and tracking API spend, since every stage that calls the hosted LLM is a billed request.

---

## 12. Future Considerations (Not in v1)

- Async/queued processing for batch uploads.
- A lightweight layout-classification model (e.g., YOLO-based) to route documents to specialized extraction prompts if pure LLM generalization proves insufficient at scale.
- Persistent storage + review UI for `needs_review` documents.
- Multi-language support.
