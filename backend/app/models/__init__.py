import uuid
from datetime import datetime, timezone
from decimal import Decimal

from app.extensions import db


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _dec(val):
    if val is None:
        return None
    return str(Decimal(val))


def _num(val):
    if val is None:
        return None
    return float(Decimal(val))


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    full_name = db.Column(db.String(120), nullable=False, default="Guest User")
    phone_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    email = db.Column(db.String(160), nullable=True)
    preferred_language = db.Column(db.String(12), nullable=False, default="hi")
    state = db.Column(db.String(80), nullable=True, default="Uttar Pradesh")
    district = db.Column(db.String(80), nullable=True)
    role = db.Column(db.String(20), nullable=False, default="user")
    is_demo = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    bills = db.relationship("Bill", back_populates="user", cascade="all, delete-orphan")
    conversations = db.relationship("AiConversation", back_populates="user", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "phone_number": self.phone_number,
            "email": self.email,
            "preferred_language": self.preferred_language,
            "state": self.state,
            "district": self.district,
            "role": self.role,
            "is_demo": self.is_demo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class OtpCode(db.Model):
    __tablename__ = "otp_codes"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    phone_number = db.Column(db.String(20), nullable=False, index=True)
    code_hash = db.Column(db.String(256), nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used = db.Column(db.Boolean, nullable=False, default=False)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    slug = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    name_hi = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    purity_supported = db.Column(db.JSON, nullable=False, default=list)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "name_hi": self.name_hi,
            "category": self.category,
            "unit": self.unit,
            "purity_supported": self.purity_supported,
            "is_active": self.is_active,
        }


class PriceSource(db.Model):
    __tablename__ = "price_sources"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    source_url = db.Column(db.Text, nullable=True)
    priority = db.Column(db.Integer, nullable=False, default=1)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_live = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.Text, nullable=True)
    last_updated_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "source_url": self.source_url,
            "priority": self.priority,
            "is_active": self.is_active,
            "is_live": self.is_live,
            "notes": self.notes,
            "last_updated_at": self.last_updated_at.isoformat() if self.last_updated_at else None,
        }


class MarketPrice(db.Model):
    __tablename__ = "market_prices"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    product_id = db.Column(db.String(36), db.ForeignKey("products.id"), nullable=False, index=True)
    source_id = db.Column(db.String(36), db.ForeignKey("price_sources.id"), nullable=False, index=True)
    source_name = db.Column(db.String(160), nullable=False)
    purity = db.Column(db.String(20), nullable=False, index=True)
    purity_label = db.Column(db.String(60), nullable=True)
    reference_price = db.Column(db.Numeric(14, 2), nullable=False)
    currency = db.Column(db.String(8), nullable=False, default="INR")
    unit = db.Column(db.String(20), nullable=False)
    location = db.Column(db.String(80), nullable=False, default="India (National Benchmark)")
    observed_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    fetched_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    source_url = db.Column(db.Text, nullable=True)
    is_live = db.Column(db.Boolean, nullable=False, default=False)
    is_verified = db.Column(db.Boolean, nullable=False, default=True)
    notes = db.Column(db.Text, nullable=True)

    product = db.relationship("Product")
    source = db.relationship("PriceSource")

    def to_dict(self):
        return {
            "id": self.id,
            "product": self.product.slug if self.product else None,
            "product_name": self.product.name if self.product else None,
            "product_name_hi": self.product.name_hi if self.product else None,
            "source_id": self.source_id,
            "source_name": self.source_name,
            "purity": self.purity,
            "purity_label": self.purity_label,
            "reference_price": _num(self.reference_price),
            "reference_price_str": _dec(self.reference_price),
            "currency": self.currency,
            "unit": self.unit,
            "location": self.location,
            "observed_at": self.observed_at.isoformat() if self.observed_at else None,
            "fetched_at": self.fetched_at.isoformat() if self.fetched_at else None,
            "source_url": self.source_url,
            "is_live": self.is_live,
            "is_verified": self.is_verified,
            "notes": self.notes,
        }


class Bill(db.Model):
    __tablename__ = "bills"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    shop_name = db.Column(db.String(200), nullable=True)
    bill_number = db.Column(db.String(100), nullable=True)
    bill_date = db.Column(db.String(20), nullable=True, index=True)
    document_type = db.Column(db.String(40), nullable=False, default="jewellery_invoice")
    original_filename = db.Column(db.String(255), nullable=True)
    stored_filename = db.Column(db.String(255), nullable=True)
    mime_type = db.Column(db.String(80), nullable=True)
    extraction_mode = db.Column(db.String(60), nullable=False, default="manual_review_required")
    extraction_notes = db.Column(db.Text, nullable=True)
    is_sample = db.Column(db.Boolean, nullable=False, default=False)
    sample_id = db.Column(db.String(60), nullable=True)
    subtotal = db.Column(db.Numeric(14, 2), nullable=True)
    tax_total = db.Column(db.Numeric(14, 2), nullable=True)
    discount_total = db.Column(db.Numeric(14, 2), nullable=True)
    grand_total = db.Column(db.Numeric(14, 2), nullable=True)
    currency = db.Column(db.String(8), nullable=False, default="INR")
    processing_status = db.Column(db.String(30), nullable=False, default="extracted")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)

    user = db.relationship("User", back_populates="bills")
    items = db.relationship("BillItem", back_populates="bill", cascade="all, delete-orphan")
    analyses = db.relationship(
        "BillAnalysis",
        back_populates="bill",
        cascade="all, delete-orphan",
        order_by="desc(BillAnalysis.analyzed_at)",
    )
    conversations = db.relationship("AiConversation", back_populates="bill", cascade="all, delete-orphan")
    jobs = db.relationship("ProcessingJob", back_populates="bill", cascade="all, delete-orphan")

    def to_dict(self, include_details=True):
        latest_analysis = self.analyses[0].to_dict() if self.analyses else None
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "shop_name": self.shop_name,
            "bill_number": self.bill_number,
            "bill_date": self.bill_date,
            "document_type": self.document_type,
            "original_filename": self.original_filename,
            "has_file": bool(self.stored_filename),
            "mime_type": self.mime_type,
            "extraction_mode": self.extraction_mode,
            "extraction_notes": self.extraction_notes,
            "is_sample": self.is_sample,
            "sample_id": self.sample_id,
            "subtotal": _num(self.subtotal),
            "tax_total": _num(self.tax_total),
            "discount_total": _num(self.discount_total),
            "grand_total": _num(self.grand_total),
            "currency": self.currency,
            "processing_status": self.processing_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "item_count": len(self.items),
            "latest_analysis": latest_analysis,
        }
        if include_details:
            data["items"] = [item.to_dict() for item in self.items]
        return data


class BillItem(db.Model):
    __tablename__ = "bill_items"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    bill_id = db.Column(db.String(36), db.ForeignKey("bills.id"), nullable=False, index=True)
    product_id = db.Column(db.String(36), db.ForeignKey("products.id"), nullable=True)
    description = db.Column(db.String(255), nullable=False, default="Jewellery Item")
    metal = db.Column(db.String(20), nullable=False, default="gold")
    purity = db.Column(db.String(20), nullable=True)
    gross_weight = db.Column(db.Numeric(12, 4), nullable=True)
    net_weight = db.Column(db.Numeric(12, 4), nullable=True)
    unit = db.Column(db.String(10), nullable=False, default="g")
    billed_rate = db.Column(db.Numeric(14, 2), nullable=True)
    billed_rate_unit = db.Column(db.String(10), nullable=False, default="g")
    metal_value = db.Column(db.Numeric(14, 2), nullable=True)
    making_charge = db.Column(db.Numeric(14, 2), nullable=True, default=Decimal("0.00"))
    wastage_charge = db.Column(db.Numeric(14, 2), nullable=True, default=Decimal("0.00"))
    stone_charge = db.Column(db.Numeric(14, 2), nullable=True, default=Decimal("0.00"))
    other_charge = db.Column(db.Numeric(14, 2), nullable=True, default=Decimal("0.00"))
    discount = db.Column(db.Numeric(14, 2), nullable=True, default=Decimal("0.00"))
    tax_amount = db.Column(db.Numeric(14, 2), nullable=True, default=Decimal("0.00"))
    line_total = db.Column(db.Numeric(14, 2), nullable=True)
    extraction_confidence = db.Column(db.Numeric(4, 2), nullable=True)

    bill = db.relationship("Bill", back_populates="items")
    charges = db.relationship("BillCharge", back_populates="item", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "bill_id": self.bill_id,
            "description": self.description,
            "metal": self.metal,
            "purity": self.purity,
            "gross_weight": _num(self.gross_weight),
            "net_weight": _num(self.net_weight),
            "unit": self.unit,
            "billed_rate": _num(self.billed_rate),
            "billed_rate_unit": self.billed_rate_unit,
            "metal_value": _num(self.metal_value),
            "making_charge": _num(self.making_charge),
            "wastage_charge": _num(self.wastage_charge),
            "stone_charge": _num(self.stone_charge),
            "other_charge": _num(self.other_charge),
            "discount": _num(self.discount),
            "tax_amount": _num(self.tax_amount),
            "line_total": _num(self.line_total),
            "extraction_confidence": _num(self.extraction_confidence),
            "charges": [c.to_dict() for c in self.charges],
        }


class BillCharge(db.Model):
    __tablename__ = "bill_charges"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    bill_item_id = db.Column(db.String(36), db.ForeignKey("bill_items.id"), nullable=False, index=True)
    charge_type = db.Column(db.String(40), nullable=False)
    description = db.Column(db.String(200), nullable=True)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    percentage = db.Column(db.Numeric(6, 2), nullable=True)
    tax_category = db.Column(db.String(40), nullable=True)

    item = db.relationship("BillItem", back_populates="charges")

    def to_dict(self):
        return {
            "id": self.id,
            "charge_type": self.charge_type,
            "description": self.description,
            "amount": _num(self.amount),
            "percentage": _num(self.percentage),
            "tax_category": self.tax_category,
        }


class BillAnalysis(db.Model):
    __tablename__ = "bill_analysis"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    bill_id = db.Column(db.String(36), db.ForeignKey("bills.id"), nullable=False, index=True)
    arithmetic_status = db.Column(db.String(30), nullable=False)
    price_status = db.Column(db.String(30), nullable=False)
    expected_amount = db.Column(db.Numeric(14, 2), nullable=True)
    billed_amount = db.Column(db.Numeric(14, 2), nullable=True)
    difference = db.Column(db.Numeric(14, 2), nullable=True)
    breakdown_json = db.Column(db.JSON, nullable=False, default=dict)
    comparisons_json = db.Column(db.JSON, nullable=False, default=list)
    explanations_json = db.Column(db.JSON, nullable=False, default=dict)
    explanation = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(12), nullable=False, default="hi")
    model_version = db.Column(db.String(80), nullable=False, default="deterministic-template-v1")
    analyzed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    bill = db.relationship("Bill", back_populates="analyses")

    def to_dict(self):
        return {
            "id": self.id,
            "bill_id": self.bill_id,
            "arithmetic_status": self.arithmetic_status,
            "price_status": self.price_status,
            "expected_amount": _num(self.expected_amount),
            "billed_amount": _num(self.billed_amount),
            "difference": _num(self.difference),
            "breakdown": self.breakdown_json,
            "comparisons": self.comparisons_json,
            "explanations": self.explanations_json,
            "explanation": self.explanation,
            "language": self.language,
            "model_version": self.model_version,
            "analyzed_at": self.analyzed_at.isoformat() if self.analyzed_at else None,
        }


class AiConversation(db.Model):
    __tablename__ = "ai_conversations"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    bill_id = db.Column(db.String(36), db.ForeignKey("bills.id"), nullable=True, index=True)
    title = db.Column(db.String(160), nullable=False, default="SahiDaam AI Chat")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    user = db.relationship("User", back_populates="conversations")
    bill = db.relationship("Bill", back_populates="conversations")
    messages = db.relationship(
        "AiMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="AiMessage.created_at",
    )


class AiMessage(db.Model):
    __tablename__ = "ai_messages"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    conversation_id = db.Column(db.String(36), db.ForeignKey("ai_conversations.id"), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(12), nullable=False, default="hi")
    model_version = db.Column(db.String(80), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    conversation = db.relationship("AiConversation", back_populates="messages")

    def to_dict(self):
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "role": self.role,
            "content": self.content,
            "language": self.language,
            "model_version": self.model_version,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ProcessingJob(db.Model):
    __tablename__ = "processing_jobs"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    bill_id = db.Column(db.String(36), db.ForeignKey("bills.id"), nullable=False, index=True)
    stage = db.Column(db.String(40), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="completed")
    detail = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    bill = db.relationship("Bill", back_populates="jobs")


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(36), nullable=True, index=True)
    action = db.Column(db.String(80), nullable=False)
    resource_type = db.Column(db.String(50), nullable=True)
    resource_id = db.Column(db.String(60), nullable=True)
    metadata_json = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)


# --- Generate Bill / Two-Sided Merchant & Consumer Invoice Models ---

class Merchant(db.Model):
    __tablename__ = "merchants"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    shop_name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(24), nullable=True)
    address = db.Column(db.Text, nullable=True)
    gstin = db.Column(db.String(20), nullable=True)
    state_code = db.Column(db.String(10), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "shop_name": self.shop_name,
            "phone": self.phone,
            "address": self.address,
            "gstin": self.gstin,
            "state_code": self.state_code,
        }


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    merchant_id = db.Column(db.String(36), db.ForeignKey("merchants.id"), nullable=True, index=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    full_name = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(24), nullable=True, index=True)
    address = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "phone": self.phone,
            "address": self.address,
        }


class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    merchant_id = db.Column(db.String(36), db.ForeignKey("merchants.id"), nullable=True, index=True)
    customer_id = db.Column(db.String(36), db.ForeignKey("customers.id"), nullable=True, index=True)
    invoice_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    invoice_date = db.Column(db.String(20), nullable=False)
    mode = db.Column(db.String(20), nullable=False, default="merchant")  # merchant | consumer
    document_label = db.Column(db.String(40), nullable=False, default="retail_receipt")  # retail_receipt | gst_tax_invoice
    shop_name = db.Column(db.String(200), nullable=False)
    shop_phone = db.Column(db.String(24), nullable=True)
    shop_address = db.Column(db.Text, nullable=True)
    seller_gstin = db.Column(db.String(20), nullable=True)
    customer_name = db.Column(db.String(160), nullable=False)
    customer_phone = db.Column(db.String(24), nullable=True)
    metal_value_total = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    making_total = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    other_total = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    discount_total = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    taxable_amount = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    gst_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    tax_total = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    grand_total = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    currency = db.Column(db.String(8), nullable=False, default="INR")
    payment_status = db.Column(db.String(20), nullable=False, default="paid")  # paid | pending | partial
    payment_method = db.Column(db.String(30), nullable=True, default="upi")
    terms_and_conditions = db.Column(db.Text, nullable=True)
    stored_pdf_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    items = db.relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    charges = db.relationship("InvoiceCharge", back_populates="invoice", cascade="all, delete-orphan")
    shares = db.relationship("InvoiceShare", back_populates="invoice", cascade="all, delete-orphan", order_by="desc(InvoiceShare.created_at)")
    payments = db.relationship("InvoicePayment", back_populates="invoice", cascade="all, delete-orphan", order_by="desc(InvoicePayment.created_at)")

    def to_dict(self, include_details=True):
        latest_share = self.shares[0].to_dict() if self.shares else None
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "invoice_number": self.invoice_number,
            "invoice_date": self.invoice_date,
            "mode": self.mode,
            "document_label": self.document_label,
            "is_gst_invoice": self.document_label == "gst_tax_invoice",
            "shop_name": self.shop_name,
            "shop_phone": self.shop_phone,
            "shop_address": self.shop_address,
            "seller_gstin": self.seller_gstin,
            "customer_name": self.customer_name,
            "customer_phone": self.customer_phone,
            "metal_value_total": _num(self.metal_value_total),
            "making_total": _num(self.making_total),
            "other_total": _num(self.other_total),
            "discount_total": _num(self.discount_total),
            "taxable_amount": _num(self.taxable_amount),
            "gst_rate_pct": _num(self.gst_rate_pct),
            "tax_total": _num(self.tax_total),
            "grand_total": _num(self.grand_total),
            "currency": self.currency,
            "payment_status": self.payment_status,
            "payment_method": self.payment_method,
            "terms_and_conditions": self.terms_and_conditions,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "item_count": len(self.items),
            "latest_share": latest_share,
        }
        if include_details:
            data["items"] = [it.to_dict() for it in self.items]
            data["charges"] = [c.to_dict() for c in self.charges]
            data["payments"] = [p.to_dict() for p in self.payments]
        return data


class InvoiceItem(db.Model):
    __tablename__ = "invoice_items"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    invoice_id = db.Column(db.String(36), db.ForeignKey("invoices.id"), nullable=False, index=True)
    category = db.Column(db.String(20), nullable=False, default="gold")  # gold | silver | other
    product_name = db.Column(db.String(200), nullable=False)
    purity = db.Column(db.String(20), nullable=True)
    hsn_code = db.Column(db.String(20), nullable=True, default="7113")
    weight_g = db.Column(db.Numeric(12, 4), nullable=False)
    rate_per_g = db.Column(db.Numeric(14, 2), nullable=False)
    metal_value = db.Column(db.Numeric(14, 2), nullable=False)
    making_charge = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    other_charge = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    discount = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    line_subtotal = db.Column(db.Numeric(14, 2), nullable=False)

    invoice = db.relationship("Invoice", back_populates="items")

    def to_dict(self):
        return {
            "id": self.id,
            "category": self.category,
            "product_name": self.product_name,
            "purity": self.purity,
            "hsn_code": self.hsn_code,
            "weight_g": _num(self.weight_g),
            "rate_per_g": _num(self.rate_per_g),
            "metal_value": _num(self.metal_value),
            "making_charge": _num(self.making_charge),
            "other_charge": _num(self.other_charge),
            "discount": _num(self.discount),
            "line_subtotal": _num(self.line_subtotal),
        }


class InvoiceCharge(db.Model):
    __tablename__ = "invoice_charges"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    invoice_id = db.Column(db.String(36), db.ForeignKey("invoices.id"), nullable=False, index=True)
    charge_type = db.Column(db.String(40), nullable=False)  # making | other | gst | cgst | sgst | discount
    label = db.Column(db.String(120), nullable=False)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    percentage = db.Column(db.Numeric(6, 2), nullable=True)

    invoice = db.relationship("Invoice", back_populates="charges")

    def to_dict(self):
        return {
            "id": self.id,
            "charge_type": self.charge_type,
            "label": self.label,
            "amount": _num(self.amount),
            "percentage": _num(self.percentage),
        }


class InvoiceShare(db.Model):
    __tablename__ = "invoice_shares"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    invoice_id = db.Column(db.String(36), db.ForeignKey("invoices.id"), nullable=False, index=True)
    channel = db.Column(db.String(30), nullable=False, default="link")  # whatsapp | sms | link
    share_token = db.Column(db.String(80), unique=True, nullable=False, index=True)
    recipient_phone = db.Column(db.String(24), nullable=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    invoice = db.relationship("Invoice", back_populates="shares")

    def to_dict(self):
        return {
            "id": self.id,
            "channel": self.channel,
            "share_token": self.share_token,
            "recipient_phone": self.recipient_phone,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class InvoicePayment(db.Model):
    __tablename__ = "invoice_payments"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    invoice_id = db.Column(db.String(36), db.ForeignKey("invoices.id"), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="paid")  # paid | pending | partial
    method = db.Column(db.String(30), nullable=True, default="upi")
    amount_paid = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    reference_note = db.Column(db.String(120), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    invoice = db.relationship("Invoice", back_populates="payments")

    def to_dict(self):
        return {
            "id": self.id,
            "status": self.status,
            "method": self.method,
            "amount_paid": _num(self.amount_paid),
            "reference_note": self.reference_note,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
