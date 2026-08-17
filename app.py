"""
Document Data Extractor Flask Web Application & REST API
Features rich web dashboard, document processing, validation auditing, and schema API
"""

import sys
import os

# Resolve absolute paths based on this file's location — immune to working directory issues
ROOT_DIR = os.path.abspath(os.path.dirname(os.path.realpath(__file__)))
SRC_DIR = os.path.join(ROOT_DIR, "src")

for _p in [SRC_DIR, ROOT_DIR]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import glob
import json
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

try:
    from src.pipeline import run_pipeline
    from src.schema import get_json_schema
    from src.generate_samples import generate_all, SAMPLES_DIR, OUTPUTS_DIR
except ImportError:
    from pipeline import run_pipeline
    from schema import get_json_schema
    from generate_samples import generate_all, SAMPLES_DIR, OUTPUTS_DIR

app = Flask(__name__, static_folder="frontend/static", template_folder="frontend/templates")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit
UPLOAD_FOLDER = os.path.join(ROOT_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ensure_samples = generate_all()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/extract", methods=["POST"])
def extract_document():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    doc_type_hint = request.form.get("document_type_hint")
    if doc_type_hint == "":
        doc_type_hint = None

    filename = secure_filename(file.filename)
    save_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(save_path)

    try:
        extracted = run_pipeline(save_path, doc_type_hint)
        return jsonify(extracted.model_dump())
    except Exception as e:
        return jsonify({"error": f"Extraction pipeline error: {str(e)}"}), 500


@app.route("/schema", methods=["GET"])
def get_schema():
    """Returns the versioned JSON Schema of ExtractedDocument."""
    return jsonify(get_json_schema())


@app.route("/samples", methods=["GET"])
def get_samples_list():
    sample_files = glob.glob(os.path.join(SAMPLES_DIR, "*.*"))
    samples_data = []
    for sf in sample_files:
        fname = os.path.basename(sf)
        base_name = os.path.splitext(fname)[0]
        out_json_path = os.path.join(OUTPUTS_DIR, f"{base_name}.json")
        has_output = os.path.exists(out_json_path)
        samples_data.append({
            "filename": fname,
            "has_output": has_output,
            "output_url": f"/outputs/{base_name}.json" if has_output else None
        })
    return jsonify(samples_data)


@app.route("/samples/<filename>", methods=["GET"])
def get_sample_file(filename):
    return send_from_directory(SAMPLES_DIR, filename)


@app.route("/outputs/<filename>", methods=["GET"])
def get_output_file(filename):
    return send_from_directory(OUTPUTS_DIR, filename)


@app.route("/evaluate", methods=["POST"])
def run_evaluation_api():
    sample_files = glob.glob(os.path.join(SAMPLES_DIR, "*.*"))
    results = []
    for sf in sample_files:
        doc = run_pipeline(sf)
        results.append(doc.model_dump())
    
    total = len(results)
    passed = sum(1 for d in results if d["extraction_status"] == "ok")
    needs_review = sum(1 for d in results if d["extraction_status"] == "needs_review")
    failed = sum(1 for d in results if d["extraction_status"] == "failed")
    avg_conf = round(sum(d["overall_confidence"] for d in results) / max(total, 1), 2)

    return jsonify({
        "total_documents": total,
        "status_summary": {"ok": passed, "needs_review": needs_review, "failed": failed},
        "average_confidence": avg_conf,
        "results": results
    })


if __name__ == "__main__":
    print("Starting Document Data Extractor Web Server on http://127.0.0.1:5000 ...")
    app.run(host="127.0.0.1", port=5000, debug=True)
