# SahiDaam AI — System Architecture

```text
  [ Vue 3 Web App (MVP) ]        [ Flutter Android (Next Phase) ]
             \                               /
              \--- REST JSON (/api/v1) -----/
                            |
                 [ Python Flask Backend ]
      +---------------------+---------------------+
      |                     |                     |
  Auth (JWT+OTP)     Bills & Analysis     Prices & Admin
      |                     |                     |
      +----+----------------+---------------+-----+
           |                |               |
    [OCR Service]   [Calculation Engine] [Price Engine]
   (Pluggable:       (Deterministic       (IBJA snapshot
    Gemini Vision /   Python Decimal)      + live feed
    local editable)                        adapter)
           |                |               |
           +--------[AI Explanation & Q&A]--+
               (Grounded Gemini or local
                multilingual templates)
                            |
         [SQLite (dev) / PostgreSQL (prod)] + Uploads Store
```

## Key Design Decisions
1. **Deterministic Money Math:** All monetary values, weights, taxes, and differences use Python `Decimal` and DB `NUMERIC`. LLMs explain verified calculations and never compute totals independently.
2. **Purity & Unit Integrity:** Market prices store exact `purity` and `unit` (`10g`, `kg`, `g`). Silver 925 is never compared silently against Silver 999 — it uses an explicitly flagged purity-adjusted estimate (`0.925 × Silver 999`).
3. **Honest Freshness Disclosure:** Seeded/cached rates are explicitly labeled `is_live: false` (`snapshot`).
4. **Offline-ready Pattern:** Web UI caches last viewed rates & reports in `localStorage` with clear timestamps; mobile roadmap uses encrypted local queue for offline capture.
