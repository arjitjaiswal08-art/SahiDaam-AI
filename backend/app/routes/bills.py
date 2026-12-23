import uuid
from decimal import Decimal
from pathlib import Path

from flask import Blueprint, current_app, g, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import AuditLog, Bill, BillAnalysis, BillCharge, BillItem, ProcessingJob, Product
from app.services.ai_service import SUPPORTED_LANGUAGES, generate_bill_explanation
from app.services.calculation_service import to_decimal, verify_bill_arithmetic
from app.services.ocr_service import extract_bill_document, get_sample_bill, list_sample_bills
from app.services.price_service import compare_rate_with_benchmark
from app.utils.auth import error_response, jwt_required

bills_bp = Blueprint("bills", __name__, url_prefix="/api/v1/bills")


def _allowed_file(filename: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def _sync_charges(item: BillItem):
    BillCharge.query.filter_by(bill_item_id=item.id).delete()
    mapping = [
        ("making_charge", "Making Charge (मजदूरी)", item.making_charge),
        ("wastage_charge", "Wastage Charge (वेस्टेज)", item.wastage_charge),
        ("stone_charge", "Stone Charge (नग/स्टोन)", item.stone_charge),
        ("other_charge", "Other Charge (अन्य)", item.other_charge),
        ("gst", "Tax / GST", item.tax_amount),
        ("discount", "Discount (छूट)", item.discount),
    ]
    for ctype, desc, amt in mapping:
        if amt is not None and Decimal(amt) > Decimal("0"):
            db.session.add(BillCharge(
                bill_item_id=item.id,
                charge_type=ctype,
                description=desc,
                amount=Decimal(amt),
            ))


def _create_item_from_dict(bill_id: str, raw: dict) -> BillItem:
    metal = (raw.get("metal") or "gold").lower()
    if metal not in ("gold", "silver", "other"):
        metal = "other"
    product = Product.query.filter_by(slug=metal).first()

    item = BillItem(
        bill_id=bill_id,
        product_id=product.id if product else None,
        description=(raw.get("description") or "Jewellery Item")[:255],
        metal=metal,
        purity=(raw.get("purity") or None),
        gross_weight=to_decimal(raw.get("gross_weight")),
        net_weight=to_decimal(raw.get("net_weight")),
        unit=(raw.get("unit") or "g")[:10],
        billed_rate=to_decimal(raw.get("billed_rate")),
        billed_rate_unit=(raw.get("billed_rate_unit") or ("10g" if metal == "gold" else "g"))[:10],
        metal_value=to_decimal(raw.get("metal_value")),
        making_charge=to_decimal(raw.get("making_charge"), Decimal("0.00")),
        wastage_charge=to_decimal(raw.get("wastage_charge"), Decimal("0.00")),
        stone_charge=to_decimal(raw.get("stone_charge"), Decimal("0.00")),
        other_charge=to_decimal(raw.get("other_charge"), Decimal("0.00")),
        discount=to_decimal(raw.get("discount"), Decimal("0.00")),
        tax_amount=to_decimal(raw.get("tax_amount"), Decimal("0.00")),
        line_total=to_decimal(raw.get("line_total")),
        extraction_confidence=to_decimal(raw.get("extraction_confidence")),
    )
    db.session.add(item)
    db.session.flush()
    _sync_charges(item)
    return item


def _run_analysis(bill: Bill, language: str = "hi") -> BillAnalysis:
    items_dicts = [it.to_dict() for it in bill.items]
    calc = verify_bill_arithmetic(
        items=items_dicts,
        bill_grand_total=bill.grand_total,
        bill_tax_total=bill.tax_total,
        bill_discount_total=bill.discount_total,
        rounding_tolerance=current_app.config.get("ROUNDING_TOLERANCE_INR", "1.00"),
    )

    user_state = bill.user.state if bill.user else None
    user_city = bill.user.district if bill.user else None
    comparisons = []
    for it in bill.items:
        cmp_res = compare_rate_with_benchmark(
            product_slug=it.metal,
            purity=it.purity,
            billed_rate=it.billed_rate,
            billed_rate_unit=it.billed_rate_unit,
            review_threshold_pct=current_app.config.get("RATE_REVIEW_THRESHOLD_PCT", "5.0"),
            state=user_state,
            city=user_city,
        )
        comparisons.append({
            "item_id": it.id,
            "description": it.description,
            **cmp_res,
        })

    # Overall price status from all items
    statuses = [c.get("price_status") for c in comparisons]
    if not statuses or all(s == "insufficient_data" for s in statuses):
        overall_price_status = "insufficient_data"
    elif "needs_review" in statuses:
        overall_price_status = "needs_review"
    else:
        overall_price_status = "verified"

    bill_dict = bill.to_dict(include_details=False)
    explanations_map = {}
    primary_lang = language if language in SUPPORTED_LANGUAGES else "hi"
    primary_text, model_version = generate_bill_explanation(bill_dict, calc, comparisons, primary_lang)
    explanations_map[primary_lang] = primary_text

    # Pre-generate English or Hindi companion explanation for instant switcher UX (only when using local templates)
    if model_version.startswith("deterministic"):
        for other_lang in ("hi", "en"):
            if other_lang != primary_lang:
                txt, _ = generate_bill_explanation(bill_dict, calc, comparisons, other_lang)
                explanations_map[other_lang] = txt

    # Persist calculated metal_value back to items for display
    for idx, it in enumerate(bill.items):
        if idx < len(calc.get("items", [])) and calc["items"][idx].get("metal_value") is not None:
            it.metal_value = Decimal(str(calc["items"][idx]["metal_value"]))

    analysis = BillAnalysis(
        bill_id=bill.id,
        arithmetic_status=calc["arithmetic_status"],
        price_status=overall_price_status,
        expected_amount=to_decimal(calc.get("expected_amount")),
        billed_amount=to_decimal(calc.get("billed_amount")),
        difference=to_decimal(calc.get("difference")),
        breakdown_json=calc,
        comparisons_json=comparisons,
        explanations_json=explanations_map,
        explanation=primary_text,
        language=primary_lang,
        model_version=model_version,
    )
    db.session.add(analysis)
    bill.processing_status = "analyzed"
    db.session.add(ProcessingJob(bill_id=bill.id, stage="analysis", status="completed", detail=f"arith={calc['arithmetic_status']}, price={overall_price_status}"))
    db.session.add(AuditLog(user_id=bill.user_id, action="bill.analyzed", resource_type="bill", resource_id=bill.id))
    db.session.commit()
    return analysis


@bills_bp.get("/samples")
def get_samples():
    return jsonify({"success": True, "samples": list_sample_bills()}), 200


@bills_bp.post("/sample")
@jwt_required
def create_sample_bill():
    data = request.get_json(silent=True) or {}
    sample_id = data.get("sample_id") or "silver_anklet_verified"
    sample = get_sample_bill(sample_id)
    if not sample:
        return error_response("SAMPLE_NOT_FOUND", "Requested sample bill does not exist.", 404)

    bill = Bill(
        user_id=g.current_user.id,
        shop_name=sample["shop_name"],
        bill_number=sample["bill_number"],
        bill_date=sample["bill_date"],
        document_type=sample["document_type"],
        extraction_mode="demo_sample",
        extraction_notes="Illustrative sample bill for demonstrating extraction, deterministic calculation, and market comparison.",
        is_sample=True,
        sample_id=sample["id"],
        subtotal=to_decimal(sample.get("subtotal")),
        tax_total=to_decimal(sample.get("tax_total")),
        discount_total=to_decimal(sample.get("discount_total")),
        grand_total=to_decimal(sample.get("grand_total")),
        processing_status="extracted",
    )
    db.session.add(bill)
    db.session.flush()

    for raw_item in sample["items"]:
        _create_item_from_dict(bill.id, raw_item)

    db.session.add(ProcessingJob(bill_id=bill.id, stage="sample_load", status="completed", detail=sample_id))
    db.session.commit()

    if data.get("auto_analyze", False):
        lang = data.get("language") or g.current_user.preferred_language or "hi"
        _run_analysis(bill, lang)

    return jsonify({"success": True, "bill": bill.to_dict(include_details=True)}), 201


@bills_bp.post("/upload")
@jwt_required
def upload_bill():
    upload_dir: Path = current_app.config["UPLOAD_FOLDER"]
    upload_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = None
    original_filename = None
    mime_type = None
    saved_path = None

    if "file" in request.files and request.files["file"].filename:
        file = request.files["file"]
        original_filename = secure_filename(file.filename)
        if not _allowed_file(original_filename):
            return error_response(
                "UNSUPPORTED_FILE_TYPE",
                "Please upload a PNG, JPG, WEBP image or PDF invoice.",
                400,
            )
        ext = original_filename.rsplit(".", 1)[-1].lower()
        stored_filename = f"{uuid.uuid4().hex}.{ext}"
        saved_path = upload_dir / stored_filename
        file.save(str(saved_path))
        mime_type = file.mimetype or "application/octet-stream"

    extracted = extract_bill_document(saved_path)

    bill = Bill(
        user_id=g.current_user.id,
        shop_name=extracted.get("shop_name") or "",
        bill_number=extracted.get("bill_number") or "",
        bill_date=extracted.get("bill_date") or "",
        document_type=extracted.get("document_type") or "jewellery_invoice",
        original_filename=original_filename,
        stored_filename=stored_filename,
        mime_type=mime_type,
        extraction_mode=extracted.get("extraction_mode", "manual_review_required"),
        extraction_notes=extracted.get("extraction_notes"),
        subtotal=to_decimal(extracted.get("subtotal")),
        tax_total=to_decimal(extracted.get("tax_total")),
        discount_total=to_decimal(extracted.get("discount_total")),
        grand_total=to_decimal(extracted.get("grand_total")),
        processing_status="extracted",
    )
    db.session.add(bill)
    db.session.flush()

    for raw_item in extracted.get("items") or []:
        _create_item_from_dict(bill.id, raw_item)

    db.session.add(ProcessingJob(bill_id=bill.id, stage="ocr_extraction", status="completed", detail=bill.extraction_mode))
    db.session.add(AuditLog(user_id=g.current_user.id, action="bill.uploaded", resource_type="bill", resource_id=bill.id))
    db.session.commit()

    return jsonify({"success": True, "bill": bill.to_dict(include_details=True)}), 201


@bills_bp.get("")
@jwt_required
def list_bills():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = min(max(int(request.args.get("per_page", 20)), 1), 100)
    status_filter = request.args.get("status")

    query = Bill.query.filter_by(user_id=g.current_user.id).order_by(Bill.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    bills = [b.to_dict(include_details=True) for b in pagination.items]
    if status_filter:
        bills = [
            b for b in bills
            if b.get("latest_analysis") and (
                b["latest_analysis"]["arithmetic_status"] == status_filter
                or b["latest_analysis"]["price_status"] == status_filter
            )
        ]

    return jsonify({
        "success": True,
        "bills": bills,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        },
    }), 200


@bills_bp.get("/<bill_id>")
@jwt_required
def get_bill(bill_id: str):
    bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
    if not bill:
        return error_response("BILL_NOT_FOUND", "Bill not found.", 404)
    return jsonify({"success": True, "bill": bill.to_dict(include_details=True)}), 200


@bills_bp.get("/<bill_id>/file")
@jwt_required
def get_bill_file(bill_id: str):
    bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
    if not bill or not bill.stored_filename:
        return error_response("FILE_NOT_FOUND", "No uploaded file found for this bill.", 404)
    return send_from_directory(
        str(current_app.config["UPLOAD_FOLDER"]),
        bill.stored_filename,
        mimetype=bill.mime_type,
    )


@bills_bp.patch("/<bill_id>/items")
@jwt_required
def update_bill_items(bill_id: str):
    bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
    if not bill:
        return error_response("BILL_NOT_FOUND", "Bill not found.", 404)

    data = request.get_json(silent=True) or {}
    for field in ("shop_name", "bill_number", "bill_date", "document_type"):
        if field in data and data[field] is not None:
            setattr(bill, field, str(data[field]).strip()[:200])

    for num_field in ("subtotal", "tax_total", "discount_total", "grand_total"):
        if num_field in data:
            setattr(bill, num_field, to_decimal(data[num_field]))

    if "items" in data and isinstance(data["items"], list):
        BillItem.query.filter_by(bill_id=bill.id).delete()
        db.session.flush()
        for raw_item in data["items"]:
            _create_item_from_dict(bill.id, raw_item)

    bill.processing_status = "reviewed"
    db.session.add(AuditLog(user_id=g.current_user.id, action="bill.updated", resource_type="bill", resource_id=bill.id))
    db.session.commit()
    return jsonify({"success": True, "bill": bill.to_dict(include_details=True)}), 200


@bills_bp.post("/<bill_id>/analyze")
@jwt_required
def analyze_bill(bill_id: str):
    bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
    if not bill:
        return error_response("BILL_NOT_FOUND", "Bill not found.", 404)

    data = request.get_json(silent=True) or {}
    language = data.get("language") or g.current_user.preferred_language or "hi"
    analysis = _run_analysis(bill, language)

    return jsonify({
        "success": True,
        "analysis": analysis.to_dict(),
        "bill": bill.to_dict(include_details=True),
    }), 200


@bills_bp.get("/<bill_id>/analysis")
@jwt_required
def get_bill_analysis(bill_id: str):
    bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
    if not bill:
        return error_response("BILL_NOT_FOUND", "Bill not found.", 404)
    if not bill.analyses:
        return error_response("ANALYSIS_NOT_FOUND", "This bill has not been analyzed yet.", 404)
    return jsonify({"success": True, "analysis": bill.analyses[0].to_dict()}), 200


@bills_bp.delete("/<bill_id>")
@jwt_required
def delete_bill(bill_id: str):
    bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
    if not bill:
        return error_response("BILL_NOT_FOUND", "Bill not found.", 404)

    if bill.stored_filename:
        fp = Path(current_app.config["UPLOAD_FOLDER"]) / bill.stored_filename
        if fp.exists():
            fp.unlink(missing_ok=True)

    db.session.add(AuditLog(user_id=g.current_user.id, action="bill.deleted", resource_type="bill", resource_id=bill.id))
    db.session.delete(bill)
    db.session.commit()
    return jsonify({"success": True, "message": "Bill and associated data deleted permanently."}), 200
