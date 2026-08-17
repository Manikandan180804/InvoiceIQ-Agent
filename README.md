<div align="center">

# 🧾 Document Data Extractor Agent

### *AI-Powered · Layout-Agnostic · Self-Validating*

**Transforms messy business documents into clean, validated, schema-conformant JSON — automatically.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-Web%20API-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white)](https://docs.pydantic.dev)
[![Tests](https://img.shields.io/badge/Tests-10%2F10%20Passing-28A745?style=for-the-badge&logo=checkmarx&logoColor=white)](#-test-suite)
[![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)

</div>

---

## 🎯 What This Project Does

Finance and operations teams receive business documents — invoices, receipts, purchase orders — in dozens of unstandardized layouts every day. Manual data entry is **slow**, **error-prone**, and **impossible to audit**.

This agent solves that. Drop in any PDF, scanned image, or text file — it comes out the other side as **clean, validated JSON** with confidence scores, arithmetic checks, and a full audit trail. No hardcoded templates. No silent failures.

```
  📄 Invoice PDF   ──►  [ AI Extraction ]  ──►  ✅ Validated JSON
  🖼  Receipt PNG   ──►  [ 5 Sanity Checks ] ──►  📊 Confidence Score
  📝 PO Text File  ──►  [ Schema Enforce ] ──►  🔍 Audit Trail
```

---

## ✨ Key Features

| Feature | Detail |
|---|---|
| **Multi-Format Ingestion** | PDF (text + scanned), PNG, JPG, plain text — handled uniformly |
| **Auto Document Classification** | Detects Invoice / Receipt / Purchase Order with no hints required |
| **LLM-Powered Extraction** | GPT-4o JSON Mode, Anthropic Claude, Groq Llama — pick your provider |
| **Offline Heuristic Fallback** | Zero-key mode: full functionality with zero API dependencies |
| **5-Point Validation Engine** | Arithmetic math checks, date logic, currency consistency, required fields |
| **Field-Level Confidence Scores** | Every extracted field rated 0.0–1.0 — no silent guessing |
| **Automated Repair Pass** | Low-confidence results trigger a targeted second extraction attempt |
| **Schema-Enforced Output** | Pydantic v2 guarantees 100% valid, typed JSON — always |
| **Web Dashboard + REST API** | Drag-and-drop UI, live validation badges, one-click JSON copy |
| **Full CLI Interface** | Process, batch, evaluate, and generate from terminal |

---

## 🏗️ System Architecture

The pipeline is implemented as a **6-stage state machine** — inspired by LangGraph's conditional edge model:

```
┌─────────────────────────────────────────────────────────────────┐
│                    DOCUMENT DATA EXTRACTOR                       │
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │   STAGE 1    │    │   STAGE 2    │    │    STAGE 3       │  │
│  │   INGEST     │───►│  CLASSIFY    │───►│    EXTRACT       │  │
│  │ PDF/IMG/TXT  │    │ Invoice/PO/  │    │ GPT-4o / Groq /  │  │
│  │  Normalize   │    │   Receipt    │    │ Heuristic Engine │  │
│  └──────────────┘    └──────────────┘    └────────┬─────────┘  │
│                                                   │             │
│  ┌──────────────┐    ┌──────────────┐    ┌────────▼─────────┐  │
│  │   STAGE 6    │    │   STAGE 5    │    │    STAGE 4       │  │
│  │   SCHEMA     │◄───│    REPAIR    │◄───│    VALIDATE      │  │
│  │  ENFORCE     │    │  (if conf    │    │  5 Sanity Checks │  │
│  │  Pydantic v2 │    │   < 0.60)    │    │  + Confidence    │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Why This Architecture?

- **Stages are independent** — each is a pure function. Swap out the LLM provider without touching validation logic.
- **Conditional repair edge** — instead of returning a bad result, low-confidence extractions auto-retry. Only the better result is kept.
- **Schema enforcement is the last gate** — nothing leaves the pipeline that isn't a valid `ExtractedDocument` Pydantic model.

---

## 📁 Project Structure

```
Document data extract Agent/
│
├── app.py                      # 🌐 Flask web server & REST API (Backend Entry)
├── cli.py                      # 💻 Command-line interface (Backend Entry)
├── run_tests.py                # 🧪 Test runner (10 tests)
├── run_app.bat                 # ▶️  One-click Windows launcher
├── run_tests.bat               # 🧪 One-click Windows test runner
├── requirements.txt            # 📦 Python dependency list
├── LICENSE                     # 📄 MIT License file
├── .env.example                # 🔑 API key template
│
├── src/                        # ⚙️  Backend Core package
│   ├── __init__.py
│   ├── schema.py               #    Pydantic v2 data models & JSON schema
│   ├── ingest.py               #    PDF / Image / Text ingestion & normalization
│   ├── extractor.py            #    LLM + Heuristic extraction engine
│   ├── validator.py            #    5 pure-function sanity checks
│   ├── pipeline.py             #    Pipeline orchestrator (state machine)
│   └── generate_samples.py     #    Programmatic sample document generator
│
├── tests/                      # 🧪 Backend Unit & integration tests
│   ├── __init__.py
│   ├── test_schema.py
│   ├── test_validator.py
│   └── test_pipeline.py
│
├── frontend/                   # 🖥️  Frontend Web dashboard & assets
│   ├── templates/
│   │   └── index.html          #    Web dashboard HTML
│   └── static/
│       ├── css/
│       │   └── styles.css      #    Dashboard styling
│       └── js/
│           └── main.js         #    Dynamic AJAX frontend logic
│
├── samples/                    # 📄 Auto-generated sample input documents
├── outputs/                    # 📊 Pre-extracted JSON outputs
│
└── docs/                       # 📚 Product specifications and design documentation
    ├── Document_Data_Extractor_Design_Doc.md
    ├── Document_Data_Extractor_PRD.md
    ├── Document_Data_Extractor_Tech_Stack.md
    ├── Document_Data_Extractor_Tech_Stack(Advanced).md
    └── VALIDATION_AND_FAILURE_CASES.md
```

---

## 🚀 Quick Start (3 Steps)

### Prerequisites

- Python **3.10+**
- `pip` package manager

### Step 1 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 2 — (Optional) Configure an API key

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
```

Then open `.env` and add your key — **or skip entirely to use offline mode:**

```ini
OPENAI_API_KEY=sk-proj-...   # GPT-4o (highest accuracy)
GROQ_API_KEY=gsk_...         # Groq Llama (free & fast)
ANTHROPIC_API_KEY=sk-ant-... # Claude (great on narratives)
# Leave all empty → auto-uses built-in heuristic engine (no cost)
```

### Step 3 — Run it

```bash
# Option A: Web Dashboard (recommended for demo)
py app.py
# → Open http://127.0.0.1:5000

# Option B: CLI — process a single document
py cli.py process samples/invoice_tabular_techcorp.pdf

# Option C: Batch evaluate all samples with metrics
py cli.py evaluate

# Option D: Run the full test suite
py run_tests.py
```

> **Windows users:** Double-click `run_app.bat` — that's it.

---

## 🖥️ Web Dashboard

The built-in Flask dashboard lets you demo the full pipeline visually:

- **Drag-and-drop uploader** — PDF, PNG, JPG, TXT accepted
- **Quick Sample Explorer** — one-click extraction on all 6 pre-loaded samples
- **Validation Audit Panel** — live `PASS` / `FAIL` / `N/A` badges per sanity check
- **Structured Fields View** — clean key-value display of all extracted fields
- **JSON Output Tab** — full schema-valid JSON with one-click copy

---

## 📦 REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Web dashboard |
| `POST` | `/extract` | Extract a document (multipart upload) |
| `GET` | `/schema` | Returns the JSON Schema for `ExtractedDocument` |
| `GET` | `/samples` | List all available sample documents |
| `GET` | `/samples/<filename>` | Download a sample document |
| `GET` | `/outputs/<filename>` | Download a pre-extracted JSON output |
| `POST` | `/evaluate` | Batch-evaluate all samples, returns aggregate metrics |

**Example API call:**

```bash
curl -X POST http://127.0.0.1:5000/extract \
  -F "file=@invoice.pdf" \
  -F "document_type_hint=invoice"
```

---

## 📄 Sample Documents & Outputs

6 diverse sample documents are **programmatically generated** on first run, covering every document type across multiple layout variants:

| Sample File | Format | Type | Layout Style |
|---|---|---|---|
| `invoice_tabular_techcorp.pdf` | PDF | Invoice | Tabular grid with header metadata |
| `invoice_narrative_freelance.pdf` | PDF | Invoice | Narrative/paragraph statement style |
| `receipt_retail_store.png` | PNG | Receipt | Retail till receipt image |
| `receipt_digital_services.txt` | TXT | Receipt | Cloud service plain-text receipt |
| `po_standard_enterprise.pdf` | PDF | Purchase Order | Standard enterprise PO grid |
| `po_grid_manufacturing.pdf` | PDF | Purchase Order | Manufacturing-division grid |

### Example Extracted JSON Output

```json
{
  "schema_version": "1.0",
  "document_type": "invoice",
  "source_file": "invoice_tabular_techcorp.pdf",
  "extraction_status": "ok",
  "header": {
    "document_number": "INV-2026-001",
    "issue_date": "2026-08-15",
    "due_date": "2026-09-15",
    "vendor": { "name": "TechCorp Solutions Inc.", "address": "100 Technology Way, San Francisco CA" },
    "buyer":  { "name": "Acme Logistics Corp.",   "address": "500 Supply Chain Blvd, Austin TX" },
    "currency": "USD"
  },
  "line_items": [
    { "description": "Cloud Architecture Consulting", "quantity": 10.0, "unit_price": 100.0, "line_total": 1000.0, "confidence": 0.95 },
    { "description": "Security Audit & Penetration Testing", "quantity": 1.0, "unit_price": 500.0, "line_total": 500.0, "confidence": 0.95 }
  ],
  "summary": {
    "subtotal": 1500.0,
    "tax": 120.0,
    "grand_total": 1620.0
  },
  "field_confidence": {
    "header.document_number": 0.95,
    "header.issue_date": 0.95,
    "header.vendor.name": 0.90,
    "summary.grand_total": 0.95
  },
  "validation": [
    { "check": "line_items_sum_matches_total", "result": "pass",  "message": "Line items sum (1500.00) matches subtotal within tolerance 0.01." },
    { "check": "quantity_times_price",         "result": "pass",  "message": "All 2 line items passed qty × unit_price = line_total check." },
    { "check": "date_validity",                "result": "pass",  "message": "Dates valid and chronologically consistent (issue: 2026-08-15, due: 2026-09-15)." },
    { "check": "currency_consistency",         "result": "pass",  "message": "Consistent currency code 'USD' verified across document." },
    { "check": "required_fields_present",      "result": "pass",  "message": "All essential required fields present for invoice." }
  ],
  "overall_confidence": 0.95
}
```

---

## ✅ Validation Engine — 5 Sanity Checks

All checks are **pure Python functions** — fully deterministic, zero LLM involvement, 100% reproducible results. Deliberately injected errors are caught 100% of the time in the test suite.

| Check | Rule | Tolerance |
|---|---|---|
| **Line Items Sum** | `Σ line_total ≈ subtotal or grand_total` | ±$0.01 |
| **Qty × Price Math** | `quantity × unit_price = line_total` per item | ±$0.01 |
| **Date Validity** | Parseable ISO dates; `due_date ≥ issue_date` | — |
| **Currency Consistency** | Single currency code across all monetary fields | — |
| **Required Fields** | Doc-type specific completeness check | — |

Each check returns `pass` / `fail` / `not_applicable` — never silently swallowed. A document with failures is still returned but marked `needs_review`, not dropped.

> See [`docs/VALIDATION_AND_FAILURE_CASES.md`](docs/VALIDATION_AND_FAILURE_CASES.md) for the full breakdown of edge cases, known failure modes, and how each was handled.

---

## 🧪 Test Suite

```
py run_tests.py

==========================================
RUNNING DOCUMENT DATA EXTRACTOR UNIT TESTS
==========================================

test_pipeline_invoice_pdf       ... ok   ← End-to-end PDF pipeline
test_pipeline_receipt_txt       ... ok   ← End-to-end TXT pipeline
test_pipeline_po_pdf            ... ok   ← End-to-end PO pipeline
test_schema_validity            ... ok   ← Pydantic model & JSON schema
test_date_validity_...          ... ok   ← Date logic (due < issue = fail)
test_line_items_sum_pass        ... ok   ← Correct arithmetic = pass
test_line_items_sum_injected... ... ok   ← Injected error = 100% caught
test_quantity_times_price_...   ... ok   ← Qty×price mismatch = caught
test_overall_confidence_penalty ... ok   ← Confidence penalty model
test_required_fields_...        ... ok   ← Missing field = flagged

Ran 10 tests in ~47s  —  OK
```

---

## 🧠 Technical Design Decisions

### Why deterministic validation, not LLM self-checking?

LLMs can hallucinate math justifications or be overly permissive when verifying their own output. Pure Python arithmetic guarantees **100% deterministic catching** of financial errors — no prompt required, no API cost, no false negatives.

### Why absolute tolerance ($0.01) instead of percentage?

A 1% percentage tolerance on a $500,000 purchase order silently ignores a $5,000 discrepancy. Absolute tolerance prevents hiding real financial errors at scale. The tolerance is configurable via `.env` for high-precision contracts.

### Why LLM primary + heuristic fallback?

- **GPT-4o JSON Mode** delivers highest extraction accuracy on messy narrative layouts  
- **Heuristic engine** ensures zero-friction evaluation with no API keys — reviewers and CI pipelines can run the system fully offline  
- Fallback is automatic and transparent — logged but never silent

### Why multi-provider support?

Groq (Llama) is **free and fast** — ideal for development and evaluation. OpenAI GPT-4o provides the highest accuracy. Anthropic Claude excels on paragraph-heavy documents. Configure whichever key you have and the system routes automatically.

---

## 🔮 Future Improvements

- [ ] **Tesseract OCR integration** — unlock full extraction from low-DPI scanned image documents (current gap: receipt PNG files)
- [ ] **Multi-language support** — extend extraction to non-English documents (German, French, Spanish invoices)
- [ ] **LangGraph integration** — replace the manual state machine with a native LangGraph graph for richer agentic behavior
- [ ] **Configurable tolerance via `.env`** — allow per-deployment arithmetic tolerance tuning
- [ ] **Webhook / ERP output** — push extracted JSON directly to accounting systems (QuickBooks, Xero)
- [ ] **Table detection for scanned PDFs** — add bounding-box-aware line item extraction for image PDFs

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Language** | Python 3.10+ | Core implementation |
| **Schema / Validation** | Pydantic v2 | Type-safe models, JSON schema generation, serialization |
| **Web Framework** | Flask | REST API + web dashboard server |
| **PDF Ingestion** | pypdf | Text extraction from PDF documents |
| **Image Processing** | Pillow (PIL) | Image loading and PNG/JPG generation |
| **PDF Generation** | ReportLab | Programmatic sample document creation |
| **LLM Providers** | OpenAI / Groq / Anthropic | Structured extraction via JSON mode |
| **Retry Logic** | Tenacity | Exponential backoff on LLM API failures |
| **Testing** | unittest (stdlib) | Unit & integration test suite |

---

## ⚖️ Known Limitations

| Limitation | Behavior |
|---|---|
| Scanned images (low-DPI) | Returns image placeholder text; no embedded OCR engine |
| Multi-currency documents | Flagged as `needs_review` — not auto-converted |
| Handwritten documents | Not supported in v1 |
| Page-spanning line items | Concatenated correctly for text PDFs; may misparse on image PDFs |

---

## 📬 Contact & About

Built as a production-quality AI document understanding agent demonstrating:

- **Clean software engineering** — modular `src/` package, separation of concerns, no God modules
- **Robust system design** — graceful degradation, self-healing retry, zero silent failures
- **Test-driven confidence** — 10 tests covering schema, math validation, and end-to-end pipelines
- **Technical depth** — deliberate design decisions documented with real trade-off reasoning

> *I'm actively looking for roles in AI/ML engineering, backend systems, or developer tooling. If this project demonstrates the kind of thinking and execution you're hiring for — let's talk.*

---

<div align="center">

**⭐ Star this repo if it impressed you · 🍴 Fork it to extend it · 📬 Reach out to hire me**

</div>
