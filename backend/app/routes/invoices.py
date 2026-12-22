import io
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from flask import Blueprint, current_app, g, jsonify, request, send_file

from app.extensions import db
from app.models import (
    AuditLog,
    Customer,
    Invoice,
    InvoiceCharge,
    InvoiceItem,
    InvoicePayment,
    InvoiceShare,
    Merchant,
)
from app.services.calculation_service import q2, to_decimal
from app.services.pdf_service import generate_invoice_pdf_bytes
from app.utils.auth import error_response, jwt_required
from app.utils.formatting import format_inr

invoices_bp = Blueprint("invoices", __name__, url_prefix="/api/v1/invoices")


def _next_invoice_number() -> str:
    count = Invoice.query.count() + 1
    suffix = secrets.token_hex(2).upper()
    return f"SAHIDAAM-INV-{count:04d}-{suffix}"


def _build_verify_url(share_token: str) -> str:
    origin = request.headers.get("Origin") or request.host_url.rstrip("/")
    return f"{origin}/#/invoices/verify/{share_token}"


def _build_share_messages(inv: Invoice, verify_url: str) -> dict:
    total_txt = format_inr(inv.grand_total)
    doc_type = "GST Tax Invoice" if inv.document_label == "gst_tax_invoice" else "Digital Bill"
    wa_msg = (
        f"नमस्ते {inv.customer_name} जी,\n"
        f"{inv.shop_name} की ओर से आपका {doc_type} तैयार है।\n"
        f"बिल नं: {inv.invoice_number}\n"
        f"कुल राशि: {total_txt}\n"
        f"PDF व QR जांच लिंक: {verify_url}"
    )
    sms_msg = (
        f"{inv.shop_name}: Your {doc_type} #{inv.invoice_number} for {total_txt} is ready. "
        f"View/Verify: {verify_url}"
    )
    return {"whatsapp_message": wa_msg, "sms_message": sms_msg, "verify_url": verify_url}


@invoices_bp.get("/merchant")
@jwt_required
def get_merchant_profile():
    m = Merchant.query.filter_by(user_id=g.current_user.id).first()
    return jsonify({"success": True, "merchant": m.to_dict() if m else None}), 200


@invoices_bp.post("")
@jwt_required
def create_invoice():
    data = request.get_json(silent=True) or {}
    shop_name = (data.get("shop_name") or "").strip()
    customer_name = (data.get("customer_name") or "").strip()
    raw_items = data.get("items") or []

    if not shop_name:
        return error_response("MISSING_SHOP_NAME", "Shop / seller name is required.", 400)
    if not customer_name:
        return error_response("MISSING_CUSTOMER_NAME", "Customer name is required.", 400)
    if not raw_items or not isinstance(raw_items, list):
        return error_response("MISSING_ITEMS", "Please add at least one product item.", 400)

    mode = data.get("mode") if data.get("mode") in ("merchant", "consumer") else "merchant"
    seller_gstin = (data.get("seller_gstin") or "").strip().upper() or None
    requested_gst_label = bool(data.get("is_gst_invoice", False))

    # Statutory safety rule from blueprint:
    # Do not label a generic receipt as a GST tax invoice unless seller GSTIN is supplied.
    if requested_gst_label and not seller_gstin:
        return error_response(
            "GSTIN_REQUIRED",
            "Seller GSTIN is required to issue a GST Tax Invoice. Uncheck GST Tax Invoice to generate a retail receipt instead.",
            400,
        )
    document_label = "gst_tax_invoice" if (requested_gst_label and seller_gstin) else "retail_receipt"

    # Upsert merchant profile for convenience on future invoices
    merchant = Merchant.query.filter_by(user_id=g.current_user.id).first()
    if not merchant:
        merchant = Merchant(
            user_id=g.current_user.id,
            shop_name=shop_name,
            phone=(data.get("shop_phone") or "").strip() or None,
            address=(data.get("shop_address") or "").strip() or None,
            gstin=seller_gstin,
        )
        db.session.add(merchant)
        db.session.flush()
    else:
        merchant.shop_name = shop_name
        if data.get("shop_phone") is not None:
            merchant.phone = (data.get("shop_phone") or "").strip() or None
        if data.get("shop_address") is not None:
            merchant.address = (data.get("shop_address") or "").strip() or None
        if seller_gstin:
            merchant.gstin = seller_gstin

    customer = Customer(
        merchant_id=merchant.id,
        user_id=g.current_user.id,
        full_name=customer_name,
        phone=(data.get("customer_phone") or "").strip() or None,
    )
    db.session.add(customer)
    db.session.flush()

    # Deterministic Python Decimal calculations across all items
    metal_total = Decimal("0.00")
    making_total = Decimal("0.00")
    other_total = Decimal("0.00")
    discount_total = Decimal("0.00")
    computed_items = []

    for raw in raw_items:
        wt = to_decimal(raw.get("weight_g"), Decimal("0"))
        rate = to_decimal(raw.get("rate_per_g"), Decimal("0"))
        if wt <= Decimal("0") or rate <= Decimal("0"):
            return error_response(
                "INVALID_ITEM_VALUES",
                "Each item must have a positive weight (grams) and rate per gram.",
                400,
            )
        making = q2(to_decimal(raw.get("making_charge"), Decimal("0.00")))
        other = q2(to_decimal(raw.get("other_charge"), Decimal("0.00")))
        disc = q2(to_decimal(raw.get("discount"), Decimal("0.00")))
        metal_val = q2(wt * rate)
        line_sub = q2(metal_val + making + other - disc)

        metal_total += metal_val
        making_total += making
        other_total += other
        discount_total += disc

        computed_items.append({
            "category": (raw.get("category") or "gold").lower()[:20],
            "product_name": (raw.get("product_name") or "Jewellery Item").strip()[:200],
            "purity": (raw.get("purity") or None),
            "hsn_code": (raw.get("hsn_code") or "7113").strip()[:20],
            "weight_g": wt,
            "rate_per_g": q2(rate),
            "metal_value": metal_val,
            "making_charge": making,
            "other_charge": other,
            "discount": disc,
            "line_subtotal": line_sub,
        })

    gst_rate_pct = q2(to_decimal(data.get("gst_rate_pct"), Decimal("3.00" if data.get("apply_gst", True) else "0.00")))
    if gst_rate_pct < Decimal("0"):
        gst_rate_pct = Decimal("0.00")

    taxable_amount = q2(metal_total + making_total + other_total - discount_total)
    if taxable_amount < Decimal("0"):
        taxable_amount = Decimal("0.00")
    tax_total = q2((taxable_amount * gst_rate_pct) / Decimal("100"))
    grand_total = q2(taxable_amount + tax_total)

    payment_status = data.get("payment_status") if data.get("payment_status") in ("paid", "pending", "partial") else "paid"
    payment_method = (data.get("payment_method") or "upi")[:30]
    invoice_date = (data.get("invoice_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d"))[:20]

    invoice = Invoice(
        user_id=g.current_user.id,
        merchant_id=merchant.id,
        customer_id=customer.id,
        invoice_number=_next_invoice_number(),
        invoice_date=invoice_date,
        mode=mode,
        document_label=document_label,
        shop_name=shop_name,
        shop_phone=(data.get("shop_phone") or "").strip() or None,
        shop_address=(data.get("shop_address") or "").strip() or None,
        seller_gstin=seller_gstin,
        customer_name=customer_name,
        customer_phone=(data.get("customer_phone") or "").strip() or None,
        metal_value_total=q2(metal_total),
        making_total=q2(making_total),
        other_total=q2(other_total),
        discount_total=q2(discount_total),
        taxable_amount=taxable_amount,
        gst_rate_pct=gst_rate_pct,
        tax_total=tax_total,
        grand_total=grand_total,
        payment_status=payment_status,
        payment_method=payment_method,
        terms_and_conditions=(data.get("terms_and_conditions") or "").strip() or None,
    )
    db.session.add(invoice)
    db.session.flush()

    for ci in computed_items:
        db.session.add(InvoiceItem(invoice_id=invoice.id, **ci))

    # Normalized invoice_charges table
    if making_total > 0:
        db.session.add(InvoiceCharge(invoice_id=invoice.id, charge_type="making", label="Making Charges", amount=q2(making_total)))
    if other_total > 0:
        db.session.add(InvoiceCharge(invoice_id=invoice.id, charge_type="other", label="Other Charges", amount=q2(other_total)))
    if discount_total > 0:
        db.session.add(InvoiceCharge(invoice_id=invoice.id, charge_type="discount", label="Discount", amount=q2(discount_total)))
    if tax_total > 0:
        if document_label == "gst_tax_invoice":
            half = q2(tax_total / Decimal("2"))
            db.session.add(InvoiceCharge(invoice_id=invoice.id, charge_type="cgst", label="CGST", amount=half, percentage=q2(gst_rate_pct / Decimal("2"))))
            db.session.add(InvoiceCharge(invoice_id=invoice.id, charge_type="sgst", label="SGST", amount=q2(tax_total - half), percentage=q2(gst_rate_pct / Decimal("2"))))
        else:
            db.session.add(InvoiceCharge(invoice_id=invoice.id, charge_type="gst", label="Tax / GST", amount=tax_total, percentage=gst_rate_pct))

    # Initial payment record
    amount_paid = grand_total if payment_status == "paid" else Decimal("0.00")
    db.session.add(InvoicePayment(
        invoice_id=invoice.id,
        status=payment_status,
        method=payment_method,
        amount_paid=amount_paid,
    ))

    # Create default time-limited verification share token (30 days)
    share_token = secrets.token_urlsafe(18)
    share = InvoiceShare(
        invoice_id=invoice.id,
        channel="link",
        share_token=share_token,
        recipient_phone=invoice.customer_phone,
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db.session.add(share)
    db.session.add(AuditLog(user_id=g.current_user.id, action="invoice.created", resource_type="invoice", resource_id=invoice.id))
    db.session.commit()

    verify_url = _build_verify_url(share_token)
    share_info = _build_share_messages(invoice, verify_url)

    return jsonify({
        "success": True,
        "invoice": invoice.to_dict(include_details=True),
        "share": {**share.to_dict(), **share_info},
    }), 201


@invoices_bp.get("")
@jwt_required
def list_invoices():
    rows = Invoice.query.filter_by(user_id=g.current_user.id).order_by(Invoice.created_at.desc()).all()
    return jsonify({"success": True, "invoices": [r.to_dict(include_details=True) for r in rows]}), 200


@invoices_bp.get("/<invoice_id>")
@jwt_required
def get_invoice(invoice_id: str):
    inv = Invoice.query.filter_by(id=invoice_id, user_id=g.current_user.id).first()
    if not inv:
        return error_response("INVOICE_NOT_FOUND", "Invoice not found.", 404)
    share_payload = None
    if inv.shares:
        s = inv.shares[0]
        share_payload = {**s.to_dict(), **_build_share_messages(inv, _build_verify_url(s.share_token))}
    return jsonify({"success": True, "invoice": inv.to_dict(include_details=True), "share": share_payload}), 200


@invoices_bp.get("/<invoice_id>/pdf")
@jwt_required
def download_invoice_pdf(invoice_id: str):
    inv = Invoice.query.filter_by(id=invoice_id, user_id=g.current_user.id).first()
    if not inv:
        return error_response("INVOICE_NOT_FOUND", "Invoice not found.", 404)
    token = inv.shares[0].share_token if inv.shares else secrets.token_urlsafe(12)
    verify_url = _build_verify_url(token)
    pdf_bytes = generate_invoice_pdf_bytes(inv.to_dict(include_details=True), verify_url)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{inv.invoice_number}.pdf",
    )


@invoices_bp.post("/<invoice_id>/share")
@jwt_required
def create_share_link(invoice_id: str):
    inv = Invoice.query.filter_by(id=invoice_id, user_id=g.current_user.id).first()
    if not inv:
        return error_response("INVOICE_NOT_FOUND", "Invoice not found.", 404)
    data = request.get_json(silent=True) or {}
    channel = data.get("channel") if data.get("channel") in ("whatsapp", "sms", "link") else "whatsapp"
    days = min(max(int(data.get("expires_days", 30)), 1), 365)

    share = InvoiceShare(
        invoice_id=inv.id,
        channel=channel,
        share_token=secrets.token_urlsafe(18),
        recipient_phone=(data.get("recipient_phone") or inv.customer_phone or None),
        expires_at=datetime.now(timezone.utc) + timedelta(days=days),
    )
    db.session.add(share)
    db.session.add(AuditLog(user_id=g.current_user.id, action=f"invoice.shared.{channel}", resource_type="invoice", resource_id=inv.id))
    db.session.commit()

    verify_url = _build_verify_url(share.share_token)
    return jsonify({
        "success": True,
        "share": {**share.to_dict(), **_build_share_messages(inv, verify_url)},
    }), 201


@invoices_bp.patch("/<invoice_id>/payment")
@jwt_required
def update_payment_status(invoice_id: str):
    inv = Invoice.query.filter_by(id=invoice_id, user_id=g.current_user.id).first()
    if not inv:
        return error_response("INVOICE_NOT_FOUND", "Invoice not found.", 404)
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in ("paid", "pending", "partial"):
        return error_response("INVALID_STATUS", "Payment status must be paid, pending, or partial.", 400)
    inv.payment_status = status
    if data.get("method"):
        inv.payment_method = str(data["method"])[:30]
    db.session.add(InvoicePayment(
        invoice_id=inv.id,
        status=status,
        method=inv.payment_method,
        amount_paid=inv.grand_total if status == "paid" else q2(to_decimal(data.get("amount_paid"), Decimal("0.00"))),
        reference_note=(data.get("reference_note") or None),
    ))
    db.session.commit()
    return jsonify({"success": True, "invoice": inv.to_dict(include_details=True)}), 200


@invoices_bp.delete("/<invoice_id>")
@jwt_required
def delete_invoice(invoice_id: str):
    inv = Invoice.query.filter_by(id=invoice_id, user_id=g.current_user.id).first()
    if not inv:
        return error_response("INVOICE_NOT_FOUND", "Invoice not found.", 404)
    db.session.add(AuditLog(user_id=g.current_user.id, action="invoice.deleted", resource_type="invoice", resource_id=inv.id))
    db.session.delete(inv)
    db.session.commit()
    return jsonify({"success": True, "message": "Invoice deleted permanently."}), 200


# --- Public Customer Verification Endpoints (via QR / Time-Limited Share Token) ---

def _get_valid_share(token: str) -> InvoiceShare | None:
    share = InvoiceShare.query.filter_by(share_token=token).first()
    if not share:
        return None
    exp = share.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        return None
    return share


@invoices_bp.get("/public/<token>")
def public_verify_invoice(token: str):
    share = _get_valid_share(token)
    if not share or not share.invoice:
        return error_response("SHARE_EXPIRED_OR_INVALID", "This invoice verification link is invalid or expired.", 404)
    return jsonify({
        "success": True,
        "verified": True,
        "invoice": share.invoice.to_dict(include_details=True),
        "expires_at": share.expires_at.isoformat(),
    }), 200


@invoices_bp.get("/public/<token>/qr")
def public_invoice_qr(token: str):
    share = _get_valid_share(token)
    if not share or not share.invoice:
        return error_response("SHARE_EXPIRED_OR_INVALID", "This invoice verification link is invalid or expired.", 404)
    import qrcode

    verify_url = _build_verify_url(token)
    qr = qrcode.QRCode(version=1, box_size=6, border=2)
    qr.add_data(verify_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1c1917", back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")


@invoices_bp.get("/public/<token>/pdf")
def public_download_invoice_pdf(token: str):
    share = _get_valid_share(token)
    if not share or not share.invoice:
        return error_response("SHARE_EXPIRED_OR_INVALID", "This invoice verification link is invalid or expired.", 404)
    inv = share.invoice
    verify_url = _build_verify_url(token)
    pdf_bytes = generate_invoice_pdf_bytes(inv.to_dict(include_details=True), verify_url)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{inv.invoice_number}.pdf",
    )
