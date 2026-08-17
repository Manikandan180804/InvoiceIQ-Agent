"""
Document Data Extractor CLI Interface
Command Line Tool for processing single/batch documents, generating sample outputs,
and running evaluation metrics per PRD & Scoring requirements
"""

import sys
import os
import glob
import json
import argparse

# Add root and src directory to Python path for resilient imports
ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

try:
    from src.pipeline import run_pipeline
    from src.generate_samples import generate_all, SAMPLES_DIR, OUTPUTS_DIR
except ImportError:
    from pipeline import run_pipeline
    from generate_samples import generate_all, SAMPLES_DIR, OUTPUTS_DIR


def process_single(file_path: str, doc_type_hint: str = None, save_out: bool = True):
    print(f"\n[CLI] Processing document: {file_path}")
    doc = run_pipeline(file_path, doc_type_hint)

    output_json = doc.model_dump_json(indent=2)
    print("\n--- Extracted JSON Output ---")
    print(output_json)

    if save_out:
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        out_path = os.path.join(OUTPUTS_DIR, f"{base_name}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(output_json)
        print(f"\n[CLI] Extracted output saved to: {out_path}")
    return doc


def process_batch():
    print(f"\n[CLI] Processing all sample files in: {SAMPLES_DIR}")
    sample_files = glob.glob(os.path.join(SAMPLES_DIR, "*.*"))
    if not sample_files:
        print("[CLI] No sample files found. Generating sample documents first...")
        generate_all()
        sample_files = glob.glob(os.path.join(SAMPLES_DIR, "*.*"))

    results = []
    for s_file in sample_files:
        doc = process_single(s_file, save_out=True)
        results.append(doc)

    print(f"\n==========================================")
    print(f"Batch Processing Completed: {len(results)} files processed.")
    print(f"Pre-extracted JSON saved to: {OUTPUTS_DIR}")
    print(f"==========================================\n")


def evaluate_system():
    print("\n==========================================")
    print("RUNNING SYSTEM EVALUATION METRICS")
    print("==========================================\n")
    sample_files = glob.glob(os.path.join(SAMPLES_DIR, "*.*"))
    if not sample_files:
        generate_all()
        sample_files = glob.glob(os.path.join(SAMPLES_DIR, "*.*"))

    total_docs = len(sample_files)
    valid_json_count = 0
    passed_validations = 0
    needs_review_count = 0
    failed_count = 0
    total_confidence = 0.0

    print(f"{'Filename':<35} | {'Doc Type':<15} | {'Status':<12} | {'Conf':<6} | {'Checks Pass'}")
    print("-" * 85)

    for sf in sample_files:
        doc = run_pipeline(sf)
        fname = os.path.basename(sf)
        
        # JSON Validity check
        try:
            _ = json.loads(doc.model_dump_json())
            valid_json_count += 1
        except Exception:
            pass

        if doc.extraction_status == "ok":
            passed_validations += 1
        elif doc.extraction_status == "needs_review":
            needs_review_count += 1
        else:
            failed_count += 1

        total_confidence += doc.overall_confidence
        passes = sum(1 for v in doc.validation if v.result == "pass")
        total_v = len(doc.validation)

        print(f"{fname:<35} | {doc.document_type:<15} | {doc.extraction_status:<12} | {doc.overall_confidence:<6.2f} | {passes}/{total_v}")

    avg_conf = round(total_confidence / max(total_docs, 1), 2)
    validity_rate = (valid_json_count / total_docs) * 100.0

    print("-" * 85)
    print(f"Total Evaluated Documents  : {total_docs}")
    print(f"Syntactical JSON Validity : {validity_rate:.1f}%")
    print(f"Average Overall Confidence: {avg_conf}")
    print(f"Status Breakdown           : OK={passed_validations}, Needs Review={needs_review_count}, Failed={failed_count}")
    print("==========================================\n")


def main():
    parser = argparse.ArgumentParser(description="Document Data Extractor CLI Agent")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # process
    proc_parser = subparsers.add_parser("process", help="Process a single document")
    proc_parser.add_argument("file", help="Path to input document file")
    proc_parser.add_argument("--hint", help="Optional document type hint (invoice/receipt/purchase_order)")

    # batch
    subparsers.add_parser("batch", help="Batch process all sample documents in samples/")

    # generate
    subparsers.add_parser("generate", help="Generate sample documents in samples/")

    # evaluate
    subparsers.add_parser("evaluate", help="Run evaluation metrics suite")

    args = parser.parse_args()

    if args.command == "process":
        process_single(args.file, args.hint)
    elif args.command == "batch":
        process_batch()
    elif args.command == "generate":
        generate_all()
    elif args.command == "evaluate":
        evaluate_system()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
