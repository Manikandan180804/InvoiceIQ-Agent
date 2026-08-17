# Tech Stack
## Document Data Extractor (Advanced)

**Version:** 1.0
**Companion to:** Document Data Extractor — PRD v1.0 / Design Doc v1.0
**Last Updated:** August 16, 2026

---

## Summary

A pipeline-oriented stack built around LangGraph for explicit multi-stage orchestration (classify → extract → validate → repair), LangChain for structured LLM output, and a single hosted vision-capable LLM API. Chosen to keep extraction and validation as clean, separable stages with explicit state at each step, and to generalize across document layouts by pushing layout-handling into the LLM's language understanding rather than hand-written per-template parsers.

---

## Stack

| Layer | Choice | Why |
|---|---|---|
| **Language** | Python | Best ecosystem for document/image processing and LLM tooling |
| **Orchestration** | LangGraph | Extraction is naturally a multi-step graph (classify → extract → validate → repair), not a single prompt call; LangGraph gives explicit state and conditional branching between these steps |
| **LLM layer** | LangChain + a single hosted vision-capable LLM API (Claude or GPT-4-class) | Vision-capable LLMs handle both text-based and scanned/image PDFs through one interface, and generalize across layouts without hand-written per-template rules; hosted-only keeps the extraction path (and structured-output support) consistent |
| **API layer** | Flask | Lightweight REST API to accept document uploads and return JSON |
| **Document pre-processing** | PyMuPDF / pdf2image + Pillow | Convert PDFs to page images and extract embedded text layer where present |
| **Schema validation** | Pydantic (or `jsonschema`) | Enforce the output schema mechanically — never trust the LLM's JSON on its own |
| **Reliability layer** | `tenacity` (retry/backoff) | Wraps every hosted LLM call to handle rate limits and transient failures |
| **Storage** | Local filesystem for v1 (`/samples`, `/outputs`) | No DB needed for a single-user/batch tool at this stage |

---

## Supporting Libraries

| Purpose | Library |
|---|---|
| PDF → text / images | `PyMuPDF` (fitz), `pdf2image` |
| Image handling | `Pillow` |
| Date parsing | `python-dateutil` |
| Schema/data validation | `pydantic` |
| API retry/backoff | `tenacity` |
| LLM orchestration | `langgraph`, `langchain` |
| Web app / API | `flask` |
| Testing | `pytest` |

---

## Why This Stack

- **LangGraph over plain function calls**: the pipeline has real conditional branching — low-confidence extraction routes back to a targeted retry, unclear document type short-circuits the whole run — which is exactly the state-machine-with-branching pattern LangGraph is built for, rather than something you'd want to hand-roll with if/else chains as it grows.
- **LangChain's structured output**: forces the LLM to return fields matching the Pydantic schema directly, instead of parsing free text — this is also the mechanism that makes layout generalization work, since the model is asked for semantic fields ("the grand total") rather than positional ones.
- **Hosted-only LLM**: one consistent API and one consistent structured-output behavior to build and test against, rather than maintaining two extraction code paths (hosted + local fallback).
- **`tenacity` as a separate reliability layer**: API-level failures (rate limits, timeouts) are handled independently from confidence-driven re-extraction — the two retries solve different problems and shouldn't be conflated.
