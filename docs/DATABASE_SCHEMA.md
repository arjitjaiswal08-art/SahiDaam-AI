# SahiDaam AI — Database Schema Overview

All primary keys are UUID strings. Monetary fields use `Numeric(14, 2)` and weights use `Numeric(12, 4)` (never floating point). All timestamps are stored in UTC and formatted to IST (`Asia/Kolkata`) on display.

| Table | Purpose |
| --- | --- |
| `users` | Consumers & admins (`phone_number`, `preferred_language`, `state`, `district`, `role`) |
| `otp_codes` | Short-lived hashed OTP verification challenges |
| `products` | Commodity catalogue (`gold`, `silver`, future `cement`, `steel`, `fertiliser`, etc.) |
| `price_sources` | Source registry (IBJA benchmark snapshot, optional live API) with priority & freshness |
| `market_prices` | Timestamped reference prices (`purity`, `unit`, `reference_price`, `observed_at`, `is_live`) |
| `bills` | Uploaded/sample invoices (`shop_name`, `bill_date`, `subtotal`, `tax_total`, `grand_total`) |
| `bill_items` | Individual extracted line items with gross/net weight, purity, rate, charges, confidence |
| `bill_charges` | Normalized itemized charges (`making_charge`, `wastage`, `stone_charge`, `gst`, `discount`) |
| `bill_analysis` | Versioned deterministic verification results, price comparisons, and grounded explanations |
| `ai_conversations` | Chat threads linked to a user and optional bill |
| `ai_messages` | Individual user/assistant messages with language & voice flag |
| `processing_jobs` | Async/tracked OCR and analysis pipeline status |
| `audit_logs` | Key user and admin actions (upload, edit, delete, source toggle) |
