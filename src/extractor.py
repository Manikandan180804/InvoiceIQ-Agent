"""
Document Extractor LLM & Heuristic Extraction Layer
Supports OpenAI, Anthropic, Groq, Gemini, and high-accuracy Heuristic Fallback
"""

import os
import re
import json
from typing import Dict, Any, Optional, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential

from .schema import ExtractedDocument, HeaderFields, VendorBuyer, LineItem, SummaryFields, PaymentMeta

def load_dotenv():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_file = os.path.join(root_dir, ".env")
    if os.path.exists(env_file):
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip("'\"")
                    if v and k not in os.environ:
                        os.environ[k] = v

load_dotenv()

# Check available API keys
def get_active_provider() -> Tuple[str, Optional[str]]:
    if os.environ.get("OPENAI_API_KEY"):
        return "openai", os.environ.get("OPENAI_API_KEY")
    elif os.environ.get("GROQ_API_KEY"):
        return "groq", os.environ.get("GROQ_API_KEY")
    elif os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic", os.environ.get("ANTHROPIC_API_KEY")
    elif os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini", os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    return "heuristic", None


def extract_document_data(text: str, file_name: str, doc_type_hint: Optional[str] = None) -> ExtractedDocument:
    """
    Main extraction entry point. Attempts LLM structured extraction if API key present,
    otherwise uses the high-precision heuristic extraction engine.
    """
    provider, api_key = get_active_provider()
    
    doc_type = classify_document_type(text, doc_type_hint)

    if provider == "groq":
        try:
            return _extract_via_groq(text, file_name, doc_type, api_key)
        except Exception as e:
            print(f"[Warning] Groq extraction failed ({str(e)}), falling back to heuristic engine.")
            return _extract_via_heuristics(text, file_name, doc_type)
    elif provider == "openai":
        try:
            return _extract_via_openai(text, file_name, doc_type, api_key)
        except Exception as e:
            print(f"[Warning] OpenAI extraction failed ({str(e)}), falling back to heuristic engine.")
            return _extract_via_heuristics(text, file_name, doc_type)
    elif provider == "anthropic":
        try:
            return _extract_via_anthropic(text, file_name, doc_type, api_key)
        except Exception as e:
            print(f"[Warning] Anthropic extraction failed ({str(e)}), falling back to heuristic engine.")
            return _extract_via_heuristics(text, file_name, doc_type)
    else:
        return _extract_via_heuristics(text, file_name, doc_type)


def classify_document_type(text: str, hint: Optional[str] = None) -> str:
    if hint in ["invoice", "receipt", "purchase_order"]:
        return hint

    lower_text = text.lower()
    if "purchase order" in lower_text or "po number" in lower_text or "p.o. #" in lower_text or "po #" in lower_text:
        return "purchase_order"
    elif "receipt" in lower_text or "cashier" in lower_text or "payment received" in lower_text or "till #" in lower_text:
        return "receipt"
    else:
        return "invoice"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=4))
def _extract_via_groq(text: str, file_name: str, doc_type: str, api_key: str) -> ExtractedDocument:
    from groq import Groq
    client = Groq(api_key=api_key)
    prompt = _build_extraction_prompt(text, doc_type)
    
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    raw_json = response.choices[0].message.content
    data = json.loads(raw_json)
    data["source_file"] = file_name
    data["document_type"] = doc_type
    return ExtractedDocument(**data)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=4))
def _extract_via_openai(text: str, file_name: str, doc_type: str, api_key: str) -> ExtractedDocument:
    from openai import OpenAI
    client = OpenAI(api_key=api_key)
    prompt = _build_extraction_prompt(text, doc_type)

    model_name = os.environ.get("OPENAI_MODEL", "gpt-4o")
    print(f"[LLM Extractor] Extracting with OpenAI model: {model_name}")

    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    raw_json = response.choices[0].message.content
    data = json.loads(raw_json)
    data["source_file"] = file_name
    data["document_type"] = doc_type
    return ExtractedDocument(**data)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=4))
def _extract_via_anthropic(text: str, file_name: str, doc_type: str, api_key: str) -> ExtractedDocument:
    from anthropic import Anthropic
    client = Anthropic(api_key=api_key)
    prompt = _build_extraction_prompt(text, doc_type)

    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}]
    )
    raw_json = response.content[0].text
    # Extract JSON blob if needed
    match = re.search(r"\{.*\}", raw_json, re.DOTALL)
    if match:
        raw_json = match.group(0)
    data = json.loads(raw_json)
    data["source_file"] = file_name
    data["document_type"] = doc_type
    return ExtractedDocument(**data)


def _build_extraction_prompt(text: str, doc_type: str) -> str:
    return f"""
You are an expert Document Data Extractor AI agent. Extract structured JSON fields from the following document text.
Target Document Type: {doc_type}

Extract the JSON object matching this schema:
{{
  "document_type": "{doc_type}",
  "header": {{
    "document_number": "string or null",
    "issue_date": "YYYY-MM-DD or null",
    "due_date": "YYYY-MM-DD or null",
    "vendor": {{ "name": "string or null", "address": "string or null" }},
    "buyer": {{ "name": "string or null", "address": "string or null" }},
    "currency": "USD, EUR, GBP, INR, etc. or null"
  }},
  "line_items": [
    {{
      "description": "string",
      "quantity": float or null,
      "unit_price": float or null,
      "line_total": float or null,
      "confidence": float 0.0-1.0
    }}
  ],
  "summary": {{
    "subtotal": float or null,
    "tax": float or null,
    "discount": float or null,
    "shipping": float or null,
    "grand_total": float or null,
    "amount_paid": float or null,
    "balance_due": float or null
  }},
  "payment_meta": {{
    "method": "string or null",
    "terms": "string or null"
  }},
  "field_confidence": {{
    "header.document_number": float,
    "header.issue_date": float,
    "header.vendor.name": float,
    "summary.grand_total": float
  }}
}}

RULES:
1. Parse dates into YYYY-MM-DD format.
2. Numeric fields must be numbers (not strings with currency symbols).
3. If a field is missing in document, output null.

Document Content:
---
{text}
---
Return ONLY valid JSON.
"""


def _extract_via_heuristics(text: str, file_name: str, doc_type: str) -> ExtractedDocument:
    """
    High-precision regex and semantic heuristic pattern matching engine.
    Ensures zero-dependency offline functionality and test reproducibility.
    """
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    # 1. Document Number — must contain at least one digit to avoid capturing label words
    doc_num = None
    num_patterns = [
        # Explicit ID patterns: "Invoice No: INV-2026-001", "PO Number: PO-90042", "Receipt Number: REC-55"
        r"(?:Invoice|Receipt|PO|Purchase Order)\s*(?:No\.?|Number|Num|Ref\.?|#):?\s*([A-Za-z0-9][A-Za-z0-9\-_]{2,})",
        # INV-xxx / PO-xxx style shorthand
        r"\b((?:INV|PO|REC|ORD|PO)[-][A-Za-z0-9\-]{2,})",
        # Generic #NNN patterns
        r"(?:#|No\.?:?)\s*([A-Za-z0-9\-_]{3,})",
    ]
    _skip_words = {"date", "total", "subtotal", "tax", "items", "no", "number", "num",
                   "vendor", "buyer", "invoice", "receipt", "order", "ref", "from", "to"}
    for pat in num_patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip()
            # Must contain at least one digit and not be a stopword
            if len(candidate) >= 3 and re.search(r'\d', candidate) and candidate.lower() not in _skip_words:
                doc_num = candidate
                break

    # 2. Currency
    currency = None
    if "$" in text or "USD" in text:
        currency = "USD"
    elif "€" in text or "EUR" in text:
        currency = "EUR"
    elif "£" in text or "GBP" in text:
        currency = "GBP"
    elif "₹" in text or "INR" in text:
        currency = "INR"

    # 3. Dates
    issue_date = None
    due_date = None
    
    date_matches = re.findall(r"(?:Issue Date|Date|PO Date|Order Date|Dated)?:?\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{1,2}-\d{1,2}-\d{4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})", text, re.IGNORECASE)
    if date_matches:
        from .validator import parse_date_iso
        parsed_dates = []
        for dm in date_matches:
            dt = parse_date_iso(dm)
            if dt:
                parsed_dates.append(dt.strftime("%Y-%m-%d"))
        if parsed_dates:
            issue_date = parsed_dates[0]

    due_match = re.search(r"(?:Due Date|Pay By|Payment Due)?:?\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{1,2}-\d{1,2}-\d{4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})", text, re.IGNORECASE)
    if due_match:
        from .validator import parse_date_iso
        dt = parse_date_iso(due_match.group(1))
        if dt:
            due_date = dt.strftime("%Y-%m-%d")

    # 4. Vendor & Buyer
    vendor_name = None
    vendor_address = None
    buyer_name = None
    buyer_address = None

    # First non-empty lines usually vendor
    vendor_patterns = [
        r"(?:From|Vendor|Seller|Billed By|Issued By):\s*([^\n]+)",
        r"^([A-Z0-9\s,\.&]{3,30}\s+(?:Inc|LLC|Corp|Ltd|Co|Services|Technologies|Store|Retail))"
    ]
    for vp in vendor_patterns:
        vm = re.search(vp, text, re.IGNORECASE | re.MULTILINE)
        if vm:
            vendor_name = vm.group(1).strip()
            break
    if not vendor_name and len(lines) > 0:
        vendor_name = lines[0]

    buyer_patterns = [
        r"(?:Bill To|Billed To|Customer|Buyer|Ship To|Issued To):\s*([^\n]+)"
    ]
    for bp in buyer_patterns:
        bm = re.search(bp, text, re.IGNORECASE)
        if bm:
            buyer_name = bm.group(1).strip()
            break

    # 5. Financial Summary
    subtotal = _extract_amount(r"(?:Subtotal|Sub Total|Net Amount)\s*:?\s*\$?\s*([\d,]+\.\d{2})", text)
    tax = _extract_amount(r"(?:Tax|VAT|GST|CGST|SGST)\s*(?:\(\d+%\))?\s*:?\s*\$?\s*([\d,]+\.\d{2})", text)
    discount = _extract_amount(r"(?:Discount|Savings)\s*:?\s*-?\$?\s*([\d,]+\.\d{2})", text)
    shipping = _extract_amount(r"(?:Shipping|Freight|Handling)\s*:?\s*\$?\s*([\d,]+\.\d{2})", text)
    grand_total = _extract_amount(r"(?:Grand Total|Total Amount|Total Due|Balance Due|^Total:)\s*:?\s*\$?\s*([\d,]+\.\d{2})", text)
    if grand_total is None:
        grand_total = _extract_amount(r"Total:\s*\$?\s*([\d,]+\.\d{2})", text)
    amount_paid = _extract_amount(r"(?:Amount Paid|Paid To Date|Paid)\s*:?\s*\$?\s*([\d,]+\.\d{2})", text)
    balance_due = _extract_amount(r"(?:Balance Due|Amount Due|Remaining)\s*:?\s*\$?\s*([\d,]+\.\d{2})", text)

    # 6. Line Items Extraction
    line_items = []
    # Match patterns like: "Item Description   2   $50.00   $100.00"
    line_item_regex = re.compile(
        r"([A-Za-z0-9\s\-_,\.()/]+?)\s+(\d+(?:\.\d+)?)\s+\$?\s*([\d,]+\.\d{2})\s+\$?\s*([\d,]+\.\d{2})",
        re.MULTILINE
    )
    for m in line_item_regex.finditer(text):
        # Strip PDF extraction artifacts: leading non-alphanumeric chars (e.g. ")\n", "- ")
        desc = re.sub(r'^[^A-Za-z0-9]+', '', m.group(1)).strip()
        if not desc:
            continue
        if desc.lower() in ["subtotal", "total", "tax", "shipping", "grand total", "amount paid", "balance due"]:
            continue
        try:
            qty = float(m.group(2))
            unit_p = float(m.group(3).replace(",", ""))
            l_tot = float(m.group(4).replace(",", ""))
            line_items.append(LineItem(
                description=desc,
                quantity=qty,
                unit_price=unit_p,
                line_total=l_tot,
                confidence=0.95
            ))
        except ValueError:
            continue

    # 7. Payment Meta
    method = None
    if "credit card" in text.lower() or "visa" in text.lower() or "mastercard" in text.lower():
        method = "Credit Card"
    elif "wire" in text.lower() or "bank transfer" in text.lower():
        method = "Wire Transfer"
    elif "cash" in text.lower():
        method = "Cash"

    terms = None
    terms_match = re.search(r"Terms:\s*([^\n]+)", text, re.IGNORECASE)
    if terms_match:
        terms = terms_match.group(1).strip()

    return ExtractedDocument(
        schema_version="1.0",
        document_type=doc_type,
        source_file=file_name,
        extraction_status="ok",
        header=HeaderFields(
            document_number=doc_num,
            issue_date=issue_date,
            due_date=due_date,
            vendor=VendorBuyer(name=vendor_name, address=vendor_address),
            buyer=VendorBuyer(name=buyer_name, address=buyer_address),
            currency=currency
        ),
        line_items=line_items,
        summary=SummaryFields(
            subtotal=subtotal,
            tax=tax,
            discount=discount,
            shipping=shipping,
            grand_total=grand_total,
            amount_paid=amount_paid,
            balance_due=balance_due
        ),
        payment_meta=PaymentMeta(method=method, terms=terms),
        field_confidence={
            "header.document_number": 0.95 if doc_num else 0.0,
            "header.issue_date": 0.95 if issue_date else 0.0,
            "header.vendor.name": 0.90 if vendor_name else 0.0,
            "summary.grand_total": 0.95 if grand_total is not None else 0.0
        },
        validation=[],
        overall_confidence=0.90
    )


def _extract_amount(pattern: str, text: str) -> Optional[float]:
    m = re.search(pattern, text, re.IGNORECASE)
    if m:
        try:
            return float(m.group(1).replace(",", ""))
        except ValueError:
            return None
    return None
