import base64
import json
import mimetypes
import re
from pathlib import Path

import requests
from flask import current_app, has_request_context, request
from pypdf import PdfReader

PROMPTS_DIR = Path(__file__).resolve().parents[3] / "ai" / "prompts"

# Built-in illustrative sample bills so anyone can experience the full MVP journey immediately.
# Figures align with the December 2026 IBJA benchmark snapshot (excl. 3% GST & making charges).
SAMPLE_BILLS = {
    "silver_anklet_verified": {
        "id": "silver_anklet_verified",
        "title_en": "Silver 925 Anklet (Verified Bill)",
        "title_hi": "चांदी की पायल 925 (सही हिसाब)",
        "badge_en": "Arithmetic Verified",
        "badge_hi": "हिसाब सही है",
        "shop_name": "श्री गणेश ज्वैलर्स (Illustrative Sample)",
        "bill_number": "SGJ-2026-0412",
        "bill_date": "2026-12-22",
        "document_type": "jewellery_invoice",
        "subtotal": 34100.0,
        "tax_total": 1023.0,
        "discount_total": 0.0,
        "grand_total": 35123.0,
        "items": [
            {
                "description": "Silver Anklet (चांदी की पायल - Payal)",
                "metal": "silver",
                "purity": "925",
                "gross_weight": 250.0,
                "net_weight": 240.0,
                "unit": "g",
                "billed_rate": 140.0,
                "billed_rate_unit": "g",
                "making_charge": 500.0,
                "wastage_charge": 0.0,
                "stone_charge": 0.0,
                "other_charge": 0.0,
                "discount": 0.0,
                "tax_amount": 1023.0,
                "line_total": 35123.0,
                "extraction_confidence": 0.96,
            }
        ],
    },
    "gold_22k_necklace": {
        "id": "gold_22k_necklace",
        "title_en": "Gold 22K Wedding Necklace (Higher Rate)",
        "title_hi": "सोने का हार 22K (शादी बिल)",
        "badge_en": "Rate Needs Review",
        "badge_hi": "भाव की जांच करें",
        "shop_name": "लक्ष्मी आभूषण भंडार (Illustrative Sample)",
        "bill_number": "LAB-2026-1189",
        "bill_date": "2026-12-22",
        "document_type": "jewellery_invoice",
        "subtotal": 161250.0,
        "tax_total": 4837.5,
        "discount_total": 1000.0,
        "grand_total": 165088.0,
        "items": [
            {
                "description": "22K Hallmarked Gold Haar (सोने का हार)",
                "metal": "gold",
                "purity": "22K",
                "gross_weight": 13.0,
                "net_weight": 12.5,
                "unit": "g",
                "billed_rate": 122000.0,
                "billed_rate_unit": "10g",
                "making_charge": 8250.0,
                "wastage_charge": 1500.0,
                "stone_charge": 0.0,
                "other_charge": 0.0,
                "discount": 1000.0,
                "tax_amount": 4837.5,
                "line_total": 165088.0,
                "extraction_confidence": 0.94,
            }
        ],
    },
    "gold_18k_calc_error": {
        "id": "gold_18k_calc_error",
        "title_en": "Gold 18K Ring (Calculation Error)",
        "title_hi": "सोने की अंगूठी 18K (जोड़ में अंतर)",
        "badge_en": "Calculation Error",
        "badge_hi": "जोड़ में गलती",
        "shop_name": "राजश्री ज्वैलर्स (Illustrative Sample)",
        "bill_number": "RSJ-2026-0774",
        "bill_date": "2026-12-22",
        "document_type": "jewellery_invoice",
        "subtotal": 52900.0,
        "tax_total": 1587.0,
        "discount_total": 0.0,
        "grand_total": 56987.0,  # Intentionally ₹2,500 higher than 49,400 + 3,500 + 1,587 = 54,487
        "items": [
            {
                "description": "18K Gold Finger Ring (सोने की अंगूठी)",
                "metal": "gold",
                "purity": "18K",
                "gross_weight": 5.5,
                "net_weight": 5.2,
                "unit": "g",
                "billed_rate": 95000.0,
                "billed_rate_unit": "10g",
                "making_charge": 3500.0,
                "wastage_charge": 0.0,
                "stone_charge": 0.0,
                "other_charge": 0.0,
                "discount": 0.0,
                "tax_amount": 1587.0,
                "line_total": 56987.0,
                "extraction_confidence": 0.91,
            }
        ],
    },
    "incomplete_handwritten": {
        "id": "incomplete_handwritten",
        "title_en": "Incomplete Bill (Missing Purity & Rate)",
        "title_hi": "अधूरा कच्चा बिल (शुद्धता व भाव गायब)",
        "badge_en": "Insufficient Data",
        "badge_hi": "जानकारी अधूरी",
        "shop_name": "स्थानीय सर्राफा (Illustrative Sample)",
        "bill_number": None,
        "bill_date": "2026-12-22",
        "document_type": "general_receipt",
        "subtotal": None,
        "tax_total": 0.0,
        "discount_total": 0.0,
        "grand_total": 120000.0,
        "items": [
            {
                "description": "Gold Ornament (कच्ची पर्ची / Unspecified)",
                "metal": "gold",
                "purity": None,
                "gross_weight": 10.0,
                "net_weight": None,
                "unit": "g",
                "billed_rate": None,
                "billed_rate_unit": "10g",
                "making_charge": 0.0,
                "wastage_charge": 0.0,
                "stone_charge": 0.0,
                "other_charge": 0.0,
                "discount": 0.0,
                "tax_amount": 0.0,
                "line_total": 120000.0,
                "extraction_confidence": 0.45,
            }
        ],
    },
}


def list_sample_bills() -> list[dict]:
    return [
        {
            "id": s["id"],
            "title_en": s["title_en"],
            "title_hi": s["title_hi"],
            "badge_en": s["badge_en"],
            "badge_hi": s["badge_hi"],
            "shop_name": s["shop_name"],
            "grand_total": s["grand_total"],
            "metal": s["items"][0]["metal"],
            "purity": s["items"][0]["purity"],
        }
        for s in SAMPLE_BILLS.values()
    ]


def get_sample_bill(sample_id: str) -> dict | None:
    return SAMPLE_BILLS.get(sample_id)


def _get_gemini_key() -> str:
    key = (current_app.config.get("GEMINI_API_KEY") or "").strip()
    if not key and has_request_context():
        key = (request.headers.get("X-Gemini-Key") or "").strip()
    return key


def _extract_with_gemini(file_path: Path) -> dict | None:
    api_key = _get_gemini_key()
    if not api_key:
        return None
    model = current_app.config.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    mime_type, _ = mimetypes.guess_type(str(file_path))
    mime_type = mime_type or "image/jpeg"

    encoded = base64.b64encode(file_path.read_bytes()).decode("utf-8")
    prompt = (
        "Extract this Indian jewellery/bullion invoice into strict JSON only with keys: "
        "document_type, shop_name, bill_number, bill_date (YYYY-MM-DD or null), subtotal, "
        "tax_total, discount_total, grand_total, items (array of {description, metal [gold|silver|other], "
        "purity [24K|995|22K|18K|14K|999|925|null], gross_weight, net_weight, unit [g|10g|kg], "
        "billed_rate, billed_rate_unit [g|10g|kg], making_charge, wastage_charge, stone_charge, "
        "other_charge, discount, tax_amount, line_total, extraction_confidence [0-1]}). "
        "Use null for any unclear or missing field. Never invent numbers."
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": encoded}},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }
    try:
        resp = requests.post(url, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        parsed["extraction_mode"] = "gemini_vision"
        parsed["extraction_notes"] = f"Extracted automatically using {model}. Please review all numbers before verification."
        return parsed
    except Exception as exc:
        current_app.logger.warning("Gemini extraction failed, falling back to manual review: %s", exc)
        return None


def _extract_pdf_text_hints(file_path: Path) -> dict | None:
    if file_path.suffix.lower() != ".pdf":
        return None
    try:
        reader = PdfReader(str(file_path))
        full_text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        return None

    if not full_text.strip():
        return None

    lower = full_text.lower()
    metal = "silver" if "silver" in lower or "चांदी" in full_text else "gold"
    purity_match = re.search(r"\b(24k|22k|18k|14k|999|995|916|925|750|585)\b", lower)
    total_match = re.search(r"(?:grand\s*total|total\s*amount|net\s*payable|total)\s*[:\-₹rs\.]*\s*([0-9,]+(?:\.[0-9]{1,2})?)", lower)
    weight_match = re.search(r"(?:net\s*(?:wt|weight)|weight)\s*[:\-]*\s*([0-9]+(?:\.[0-9]+)?)\s*(g|gm|grams|kg)?", lower)
    rate_match = re.search(r"(?:rate|price)\s*[:\-₹rs\.]*\s*([0-9,]+(?:\.[0-9]{1,2})?)", lower)

    def _clean_num(m, idx=1):
        if not m:
            return None
        try:
            return float(m.group(idx).replace(",", ""))
        except ValueError:
            return None

    purity = purity_match.group(1).upper() if purity_match else None
    grand_total = _clean_num(total_match)
    net_weight = _clean_num(weight_match)
    billed_rate = _clean_num(rate_match)

    return {
        "document_type": "jewellery_invoice",
        "shop_name": None,
        "bill_number": None,
        "bill_date": None,
        "subtotal": None,
        "tax_total": None,
        "discount_total": 0.0,
        "grand_total": grand_total,
        "items": [
            {
                "description": "Extracted PDF Item (Please Verify)",
                "metal": metal,
                "purity": purity,
                "gross_weight": net_weight,
                "net_weight": net_weight,
                "unit": "g",
                "billed_rate": billed_rate,
                "billed_rate_unit": "10g" if metal == "gold" and (billed_rate or 0) > 25000 else "g",
                "making_charge": 0.0,
                "wastage_charge": 0.0,
                "stone_charge": 0.0,
                "other_charge": 0.0,
                "discount": 0.0,
                "tax_amount": 0.0,
                "line_total": grand_total,
                "extraction_confidence": 0.55,
            }
        ],
        "extraction_mode": "pdf_text_hint",
        "extraction_notes": (
            "Partial fields extracted from digital PDF text without an external AI key. "
            "Please carefully verify and fill missing values before running analysis."
        ),
    }


def extract_bill_document(file_path: Path | None) -> dict:
    """
    Hybrid extraction service:
      1. If GEMINI_API_KEY is configured, uses Gemini multimodal vision.
      2. Else if file is a text-embedded PDF, extracts best-effort numeric hints.
      3. Else returns an honest blank draft requesting manual user entry/review.
    """
    if file_path and file_path.exists():
        gemini_result = _extract_with_gemini(file_path)
        if gemini_result:
            return gemini_result

        pdf_hint = _extract_pdf_text_hints(file_path)
        if pdf_hint:
            return pdf_hint

    return {
        "document_type": "jewellery_invoice",
        "shop_name": "",
        "bill_number": "",
        "bill_date": "",
        "subtotal": None,
        "tax_total": 0.0,
        "discount_total": 0.0,
        "grand_total": None,
        "items": [
            {
                "description": "",
                "metal": "gold",
                "purity": "22K",
                "gross_weight": None,
                "net_weight": None,
                "unit": "g",
                "billed_rate": None,
                "billed_rate_unit": "10g",
                "making_charge": 0.0,
                "wastage_charge": 0.0,
                "stone_charge": 0.0,
                "other_charge": 0.0,
                "discount": 0.0,
                "tax_amount": 0.0,
                "line_total": None,
                "extraction_confidence": 0.0,
            }
        ],
        "extraction_mode": "manual_review_required",
        "extraction_notes": (
            "Live Vision OCR is not yet connected (no GEMINI_API_KEY configured). "
            "Your bill image is saved securely — please enter or confirm the values from the photo below so "
            "our deterministic calculation & benchmark engine can verify it accurately."
        ),
    }
