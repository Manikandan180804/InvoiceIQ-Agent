"""
Document Data Extractor Pipeline Orchestrator
State-machine workflow matching LangGraph architecture PRD Section 4 & 5
(Ingest -> Classify -> Extract -> Validate -> Repair/Retry -> Enforce Schema)
"""

import time
from typing import Dict, Any, Optional, List
from .ingest import ingest_document, IngestedDocument
from .extractor import extract_document_data, classify_document_type
from .validator import run_all_validations
from .schema import ExtractedDocument

class PipelineState:
    def __init__(self, file_path: str, doc_type_hint: Optional[str] = None):
        self.file_path = file_path
        self.doc_type_hint = doc_type_hint
        self.ingested_doc: Optional[IngestedDocument] = None
        self.extracted_doc: Optional[ExtractedDocument] = None
        self.attempt_count: int = 0
        self.logs: List[str] = []
        self.start_time: float = time.time()
        self.execution_time_sec: float = 0.0

    def log(self, message: str):
        elapsed = round(time.time() - self.start_time, 3)
        self.logs.append(f"[{elapsed}s] {message}")


def run_pipeline(file_path: str, doc_type_hint: Optional[str] = None, max_retries: int = 1) -> ExtractedDocument:
    """
    Runs the complete Document Data Extraction pipeline end-to-end.
    Returns the schema-enforced ExtractedDocument.
    """
    state = PipelineState(file_path, doc_type_hint)
    state.log(f"Starting pipeline processing for file: {file_path}")

    # Stage 1: Ingest & Normalize
    try:
        state.ingested_doc = ingest_document(file_path)
        state.log(f"Ingested {state.ingested_doc.page_count} page(s), total text length: {len(state.ingested_doc.full_text)} chars")
    except Exception as e:
        state.log(f"Ingestion failed: {str(e)}")
        return _build_failure_envelope(file_path, f"Ingestion error: {str(e)}")

    # Stage 2: Classify Document Type
    doc_type = classify_document_type(state.ingested_doc.full_text, doc_type_hint)
    state.log(f"Classified document type as: '{doc_type}'")

    # Stage 3: Field Extraction
    state.attempt_count += 1
    state.log(f"Executing extraction pass (attempt {state.attempt_count})...")
    doc = extract_document_data(state.ingested_doc.full_text, state.ingested_doc.file_name, doc_type)
    state.extracted_doc = doc

    # Stage 4: Validation (Sanity Checks)
    state.log("Running automated validation sanity checks...")
    results, overall_conf, status = run_all_validations(doc)
    doc.validation = results
    doc.overall_confidence = overall_conf
    doc.extraction_status = status
    state.log(f"Validation complete. Status: {status}, Overall Confidence: {overall_conf}")

    # Stage 5: Targeted Repair / Retry (Conditional Edge)
    if (status == "needs_review" or overall_conf < 0.6) and state.attempt_count <= max_retries:
        state.log("Confidence low or validation failure detected. Triggering targeted repair pass...")
        state.attempt_count += 1
        # Re-run targeted extraction
        re_doc = extract_document_data(state.ingested_doc.full_text, state.ingested_doc.file_name, doc_type)
        re_results, re_conf, re_status = run_all_validations(re_doc)
        re_doc.validation = re_results
        re_doc.overall_confidence = re_conf
        re_doc.extraction_status = re_status
        
        # Accept repair if confidence improved
        if re_conf >= overall_conf:
            state.log(f"Repair successful. Confidence improved from {overall_conf} to {re_conf}")
            doc = re_doc
        else:
            state.log("Repair did not improve confidence. Retaining initial extraction.")

    # Stage 6: Schema Enforcement
    state.execution_time_sec = round(time.time() - state.start_time, 3)
    state.log(f"Pipeline completed in {state.execution_time_sec}s.")
    
    # Enforce Pydantic validation roundtrip
    try:
        validated_final = ExtractedDocument.model_validate(doc.model_dump())
        return validated_final
    except Exception as e:
        state.log(f"Schema enforcement error: {str(e)}")
        return _build_failure_envelope(file_path, f"Schema validation error: {str(e)}")


def _build_failure_envelope(file_path: str, error_message: str) -> ExtractedDocument:
    import os
    return ExtractedDocument(
        schema_version="1.0",
        document_type="invoice",
        source_file=os.path.basename(file_path),
        extraction_status="failed",
        overall_confidence=0.0,
        validation=[]
    )
