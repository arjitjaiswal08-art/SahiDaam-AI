import base64
import hashlib
import hmac
import io
import json
import secrets
import zlib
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


def _encode_signed_share_token(inv_dict: dict, expires_days: int = 30) -> str:
    """
    Create an ultra-compact, tamper-proof, stateless verification token (s2.*)
    storing only primary inputs and deterministically recomputing totals on decode
    (~160 chars vs ~420 chars) so QR codes stay crisp and low-density.
    """
    exp_days = int((datetime.now(timezone.utc) + timedelta(days=expires_days)).timestamp()) // 60
    items_arr = [
        [
            "s" if (it.get("category") == "silver") else ("o" if it.get("category") == "other" else "g"),
            it.get("product_name") or "",
            it.get("purity") or "",
            it.get("weight_g") or 0,
            it.get("rate_per_g") or 0,
            it.get("making_charge") or 0,
            it.get("other_charge") or 0,
            it.get("discount") or 0,
        ]
        for it in (inv_dict.get("items") or [])
    ]
    arr = [
        exp_days,
        inv_dict.get("invoice_number") or "",
        inv_dict.get("invoice_date") or "",
        1 if inv_dict.get("is_gst_invoice") else 0,
        inv_dict.get("shop_name") or "",
        inv_dict.get("shop_phone") or "",
        inv_dict.get("shop_address") or "",
        inv_dict.get("seller_gstin") or "",
        inv_dict.get("customer_name") or "",
        inv_dict.get("customer_phone") or "",
        inv_dict.get("gst_rate_pct") or 0,
        inv_dict.get("payment_status") or "paid",
        inv_dict.get("payment_method") or "upi",
        items_arr,
    ]
    raw = json.dumps(arr, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    compressed = zlib.compress(raw, level=9)
    b64 = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
    secret = current_app.config["JWT_SECRET_KEY"].encode("utf-8")
    sig = hmac.new(secret, b64.encode("ascii"), hashlib.sha256).digest()[:12]
    sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"s2.{b64}.{sig_b64}"


def _decode_signed_share_token(token: str) -> dict | None:
    if not token or not (token.startswith("s2.") or token.startswith("s1.")):
        return None
    parts = token.split(".")
    if len(parts) != 3:
        return None
    ver, b64, sig_b64 = parts
    secret = current_app.config["JWT_SECRET_KEY"].encode("utf-8")
    sig_len = 12 if ver == "s2" else 16
    expected_sig = hmac.new(secret, b64.encode("ascii"), hashlib.sha256).digest()[:sig_len]
    expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
    if not hmac.compare_digest(sig_b64, expected_b64):
        return None
    try:
        padded = b64 + "=" * ((4 - len(b64) % 4) % 4)
        raw = zlib.decompress(base64.urlsafe_b64decode(padded))
        parsed = json.loads(raw.decode("utf-8"))
        now_ts = int(datetime.now(timezone.utc).timestamp())
        if ver == "s1":
            exp_ts = int(parsed.get("exp", 0))
            return parsed if exp_ts >= now_ts else None

        exp_ts = int(parsed[0]) * 60
        if exp_ts < now_ts:
            return None
        is_gst = bool(parsed[3])
        cat_map = {"g": "gold", "s": "silver", "o": "other"}
        items = []
        metal_tot = Decimal("0.00")
        making_tot = Decimal("0.00")
        other_tot = Decimal("0.00")
        disc_tot = Decimal("0.00")
        for row in (parsed[13] or []):
            wt = to_decimal(row[3], Decimal("0"))
            rate = q2(to_decimal(row[4], Decimal("0")))
            mk = q2(to_decimal(row[5], Decimal("0")))
            oth = q2(to_decimal(row[6], Decimal("0")))
            dsc = q2(to_decimal(row[7], Decimal("0")))
            mval = q2(wt * rate)
            lsub = q2(mval + mk + oth - dsc)
            metal_tot += mval
            making_tot += mk
            other_tot += oth
            disc_tot += dsc
            items.append({
                "category": cat_map.get(row[0], "gold"),
                "product_name": row[1],
                "purity": row[2] or None,
                "hsn_code": "7113",
                "weight_g": float(wt),
                "rate_per_g": float(rate),
                "metal_value": float(mval),
                "making_charge": float(mk),
                "other_charge": float(oth),
                "discount": float(dsc),
                "line_subtotal": float(lsub),
            })

        gst_pct = q2(to_decimal(parsed[10], Decimal("0")))
        taxable = max(Decimal("0.00"), q2(metal_tot + making_tot + other_tot - disc_tot))
        tax_tot = q2((taxable * gst_pct) / Decimal("100"))
        grand_tot = q2(taxable + tax_tot)

        return {
            "exp": exp_ts,
            "inv": {
                "invoice_number": parsed[1],
                "invoice_date": parsed[2],
                "document_label": "gst_tax_invoice" if is_gst else "retail_receipt",
                "is_gst_invoice": is_gst,
                "shop_name": parsed[4],
                "shop_phone": parsed[5] or None,
                "shop_address": parsed[6] or None,
                "seller_gstin": parsed[7] or None,
                "customer_name": parsed[8],
                "customer_phone": parsed[9] or None,
                "metal_value_total": float(q2(metal_tot)),
                "making_total": float(q2(making_tot)),
                "other_total": float(q2(other_tot)),
                "discount_total": float(q2(disc_tot)),
                "taxable_amount": float(taxable),
                "gst_rate_pct": float(gst_pct),
                "tax_total": float(tax_tot),
                "grand_total": float(grand_tot),
                "currency": "INR",
                "payment_status": parsed[11],
                "payment_method": parsed[12],
                "items": items,
            },
        }
    except Exception:
        return None


def _build_verify_url(share_token: str) -> str:
    origin = (request.headers.get("Origin") or "").strip().rstrip("/")
    if not origin:
        fwd_host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip()
        fwd_proto = (request.headers.get("X-Forwarded-Proto") or "https").split(",")[0].strip()
        if fwd_host:
            origin = f"{fwd_proto}://{fwd_host}"
    if not origin:
        origin = request.host_url.rstrip("/")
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

    # Create default time-limited stateless verification share token (30 days)
    inv_dict = invoice.to_dict(include_details=True)
    share_token = _encode_signed_share_token(inv_dict, expires_days=30)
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

    inv_dict = inv.to_dict(include_details=True)
    share = InvoiceShare(
        invoice_id=inv.id,
        channel=channel,
        share_token=_encode_signed_share_token(inv_dict, expires_days=days),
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
    db.session.flush()
    share_payload = None
    if inv.shares:
        s = inv.shares[0]
        s.share_token = _encode_signed_share_token(inv.to_dict(include_details=True), expires_days=30)
        db.session.commit()
        share_payload = {**s.to_dict(), **_build_share_messages(inv, _build_verify_url(s.share_token))}
    else:
        db.session.commit()
    return jsonify({"success": True, "invoice": inv.to_dict(include_details=True), "share": share_payload}), 200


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

def _resolve_public_invoice(token: str) -> tuple[dict | None, str | None]:
    """
    Resolve a public share token from the database first (for live payment status),
    and fall back to the cryptographically signed stateless token so verification
    links ALWAYS work across serverless cold starts.
    """
    share = InvoiceShare.query.filter_by(share_token=token).first()
    if share and share.invoice:
        exp = share.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp >= datetime.now(timezone.utc):
            return share.invoice.to_dict(include_details=True), exp.isoformat()
        return None, None

    decoded = _decode_signed_share_token(token)
    if decoded and decoded.get("inv"):
        exp_iso = datetime.fromtimestamp(int(decoded["exp"]), tz=timezone.utc).isoformat()
        return decoded["inv"], exp_iso

    return None, None


@invoices_bp.get("/public/<token>")
def public_verify_invoice(token: str):
    inv_dict, expires_at = _resolve_public_invoice(token)
    if not inv_dict:
        return error_response("SHARE_EXPIRED_OR_INVALID", "This invoice verification link is invalid or expired.", 404)
    return jsonify({
        "success": True,
        "verified": True,
        "invoice": inv_dict,
        "expires_at": expires_at,
    }), 200


@invoices_bp.get("/public/<token>/qr")
def public_invoice_qr(token: str):
    inv_dict, _ = _resolve_public_invoice(token)
    if not inv_dict:
        return error_response("SHARE_EXPIRED_OR_INVALID", "This invoice verification link is invalid or expired.", 404)
    import qrcode

    verify_url = _build_verify_url(token)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=5,
        border=2,
    )
    qr.add_data(verify_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1c1917", back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")


@invoices_bp.get("/public/<token>/pdf")
def public_download_invoice_pdf(token: str):
    inv_dict, _ = _resolve_public_invoice(token)
    if not inv_dict:
        return error_response("SHARE_EXPIRED_OR_INVALID", "This invoice verification link is invalid or expired.", 404)
    verify_url = _build_verify_url(token)
    pdf_bytes = generate_invoice_pdf_bytes(inv_dict, verify_url)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{inv_dict.get('invoice_number') or 'SahiDaam-Invoice'}.pdf",
    )
