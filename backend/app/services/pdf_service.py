import io
import tempfile
from pathlib import Path

import qrcode
from fpdf import FPDF
from fpdf.enums import XPos, YPos


def _safe_text(val) -> str:
    """Keep text safe for built-in PDF Helvetica font (Latin-1)."""
    if val is None:
        return ""
    s = str(val).replace("₹", "Rs. ").replace("—", "-").replace("–", "-")
    return s.encode("latin-1", "replace").decode("latin-1")


def _fmt_rs(amount) -> str:
    if amount is None:
        return "Rs. 0.00"
    try:
        val = float(amount)
    except (TypeError, ValueError):
        return _safe_text(amount)
    neg = val < 0
    val = abs(val)
    rounded = f"{val:.2f}"
    int_part, dec_part = rounded.split(".")
    if len(int_part) > 3:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last3
    else:
        formatted = int_part
    return f"{'-' if neg else ''}Rs. {formatted}.{dec_part}"


def generate_invoice_pdf_bytes(invoice_dict: dict, verify_url: str) -> bytes:
    """
    Generate a professional PDF invoice containing shop & customer details,
    itemized weights/purity/rates, making & other charges, optional GST breakdown,
    payment status, terms & conditions, and a QR code for invoice verification.
    """
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    is_gst = bool(invoice_dict.get("is_gst_invoice") and invoice_dict.get("seller_gstin"))
    doc_heading = "TAX INVOICE (GST)" if is_gst else "DIGITAL RETAIL BILL / PURCHASE RECORD"

    # Top brand band
    pdf.set_fill_color(180, 83, 9)  # warm gold-amber
    pdf.rect(0, 0, 210, 26, style="F")

    pdf.set_xy(14, 7)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(120, 7, "SahiDaam AI", new_x=XPos.RIGHT, new_y=YPos.TOP)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(62, 7, doc_heading, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_xy(14, 15)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(120, 5, "Transparent Digital Jewellery Billing & Verification", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(62, 5, f"Invoice #: {_safe_text(invoice_dict.get('invoice_number'))}", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_text_color(28, 25, 23)
    pdf.ln(10)

    # Shop & Customer boxes
    y_start = pdf.get_y()
    pdf.set_fill_color(250, 247, 242)
    pdf.set_draw_color(220, 208, 188)
    pdf.rect(14, y_start, 88, 34, style="DF")
    pdf.rect(108, y_start, 88, 34, style="DF")

    pdf.set_xy(17, y_start + 3)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(120, 53, 15)
    pdf.cell(82, 4, "SELLER / SHOP DETAILS", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(17)
    pdf.set_text_color(28, 25, 23)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(82, 6, _safe_text(invoice_dict.get("shop_name") or "Shop"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(17)
    pdf.set_font("Helvetica", "", 9)
    if invoice_dict.get("shop_phone"):
        pdf.cell(82, 5, f"Phone: {_safe_text(invoice_dict['shop_phone'])}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_x(17)
    if invoice_dict.get("shop_address"):
        pdf.multi_cell(82, 4.5, _safe_text(invoice_dict["shop_address"]))
        pdf.set_x(17)
    if invoice_dict.get("seller_gstin"):
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(82, 5, f"GSTIN: {_safe_text(invoice_dict['seller_gstin'])}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_xy(111, y_start + 3)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(120, 53, 15)
    pdf.cell(82, 4, "CUSTOMER & INVOICE INFO", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(111)
    pdf.set_text_color(28, 25, 23)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(82, 6, _safe_text(invoice_dict.get("customer_name") or "Customer"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(111)
    pdf.set_font("Helvetica", "", 9)
    if invoice_dict.get("customer_phone"):
        pdf.cell(82, 5, f"Phone: {_safe_text(invoice_dict['customer_phone'])}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_x(111)
    pdf.cell(82, 5, f"Date: {_safe_text(invoice_dict.get('invoice_date'))}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(111)
    status_str = str(invoice_dict.get("payment_status") or "paid").upper()
    method_str = str(invoice_dict.get("payment_method") or "upi").upper()
    pdf.cell(82, 5, f"Payment: {status_str} ({method_str})", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_y(y_start + 41)

    # Items Table Header
    pdf.set_fill_color(245, 239, 228)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_text_color(68, 64, 60)
    col_w = [56, 20, 18, 22, 22, 22, 22]
    headers = ["Description", "Purity", "Wt (g)", "Rate/g", "Metal Val", "Making", "Other"]
    for w, h in zip(col_w, headers):
        align = "L" if h in ("Description", "Purity") else "R"
        pdf.cell(w, 8, h, border=1, align=align, fill=True)
    pdf.ln()

    # Item Rows
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(28, 25, 23)
    for it in invoice_dict.get("items") or []:
        desc = _safe_text(it.get("product_name") or it.get("category") or "Item")
        if is_gst and it.get("hsn_code"):
            desc = f"{desc} (HSN {it['hsn_code']})"
        pdf.cell(col_w[0], 8, desc[:34], border=1, align="L")
        pdf.cell(col_w[1], 8, _safe_text(it.get("purity") or "-"), border=1, align="L")
        pdf.cell(col_w[2], 8, f"{float(it.get('weight_g') or 0):.3f}", border=1, align="R")
        pdf.cell(col_w[3], 8, f"{float(it.get('rate_per_g') or 0):,.2f}", border=1, align="R")
        pdf.cell(col_w[4], 8, f"{float(it.get('metal_value') or 0):,.2f}", border=1, align="R")
        pdf.cell(col_w[5], 8, f"{float(it.get('making_charge') or 0):,.2f}", border=1, align="R")
        pdf.cell(col_w[6], 8, f"{float(it.get('other_charge') or 0):,.2f}", border=1, align="R")
        pdf.ln()

    pdf.ln(6)

    # Bottom section: QR verification (left) + Totals box (right)
    y_bot = pdf.get_y()

    # Generate QR code PNG temp file (low error correction keeps dense stateless tokens crisp & scannable)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=5,
        border=2,
    )
    qr.add_data(verify_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1c1917", back_color="#ffffff")
    tmp_qr_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tmp_qr_path = tf.name
            img.save(tmp_qr_path)
        pdf.image(tmp_qr_path, x=14, y=y_bot, w=32, h=32)
    finally:
        if tmp_qr_path and Path(tmp_qr_path).exists():
            Path(tmp_qr_path).unlink(missing_ok=True)

    host_hint = verify_url.split("/#/")[0] if "/#/" in verify_url else "SahiDaam AI"
    pdf.set_xy(49, y_bot + 3)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(120, 53, 15)
    pdf.cell(62, 5, "Scan QR to Verify Invoice", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(49)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(87, 83, 78)
    pdf.multi_cell(
        58,
        4.0,
        _safe_text(
            f"Scan with any phone camera to verify digital invoice #{invoice_dict.get('invoice_number')} "
            f"and download PDF on {host_hint}."
        ),
    )

    # Totals summary
    rows = [
        ("Metal Value", _fmt_rs(invoice_dict.get("metal_value_total"))),
        ("Making Charges", _fmt_rs(invoice_dict.get("making_total"))),
    ]
    if float(invoice_dict.get("other_total") or 0) > 0:
        rows.append(("Other Charges", _fmt_rs(invoice_dict.get("other_total"))))
    if float(invoice_dict.get("discount_total") or 0) > 0:
        rows.append(("Discount", "-" + _fmt_rs(invoice_dict.get("discount_total"))))
    gst_pct = float(invoice_dict.get("gst_rate_pct") or 0)
    tax_total = float(invoice_dict.get("tax_total") or 0)
    if tax_total > 0:
        rows.append((f"Taxable Subtotal", _fmt_rs(invoice_dict.get("taxable_amount"))))
        if is_gst and gst_pct > 0:
            half = round(tax_total / 2.0, 2)
            rows.append((f"CGST ({gst_pct/2:.2f}%)", _fmt_rs(half)))
            rows.append((f"SGST ({gst_pct/2:.2f}%)", _fmt_rs(round(tax_total - half, 2))))
        else:
            rows.append((f"GST / Tax ({gst_pct:.1f}%)", _fmt_rs(tax_total)))

    pdf.set_xy(114, y_bot)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(28, 25, 23)
    for label, val in rows:
        pdf.set_x(114)
        pdf.cell(44, 6.5, label, border="B", align="L")
        pdf.cell(38, 6.5, val, border="B", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_x(114)
    pdf.set_fill_color(254, 243, 199)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(120, 53, 15)
    pdf.cell(44, 9, "TOTAL AMOUNT", border=1, align="L", fill=True)
    pdf.cell(38, 9, _fmt_rs(invoice_dict.get("grand_total")), border=1, align="R", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(14)

    # Terms & Conditions
    pdf.set_text_color(87, 83, 78)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.cell(0, 5, "Terms & Conditions / Disclosure", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 8)
    default_terms = (
        "1. All monetary calculations are deterministically computed from the listed weights, rates, charges, and taxes.\n"
        "2. Physical metal purity should always be verified using BIS Hallmark / HUID.\n"
        + (
            "3. This GST Tax Invoice includes seller GSTIN as provided by the merchant."
            if is_gst
            else "3. Notice: This is a digital retail receipt / purchase record generated via SahiDaam AI. It is NOT a GST tax invoice unless seller GSTIN and statutory particulars are supplied."
        )
    )
    pdf.multi_cell(0, 4.5, _safe_text(invoice_dict.get("terms_and_conditions") or default_terms))

    out = pdf.output()
    if isinstance(out, (bytes, bytearray)):
        return bytes(out)
    return io.BytesIO(out.encode("latin-1")).getvalue()
