# SahiDaam AI — REST API Specification (`/api/v1`)

## Health
- `GET /api/v1/health` — Service status, DB connectivity, configured providers (no secrets).

## Authentication
- `POST /api/v1/auth/send-otp` — Body: `{ phone_number }`. Returns OTP confirmation (includes `dev_otp` only when `DEV_OTP_ECHO=true`).
- `POST /api/v1/auth/verify-otp` — Body: `{ phone_number, otp, full_name?, preferred_language? }`. Returns JWT access + refresh tokens and user profile.
- `POST /api/v1/auth/demo` — Instant guest/demo session for trying the MVP without SMS setup.
- `POST /api/v1/auth/refresh` — Exchange refresh token for a new access token.
- `POST /api/v1/auth/logout` — Revoke/logout current session.
- `GET /api/v1/users/me` — Fetch current user profile.
- `PATCH /api/v1/users/me` — Update `full_name`, `preferred_language`, `state`, `district`.

## Bills & Analysis
- `POST /api/v1/bills/upload` — Multipart upload (`file`) or JSON metadata. Saves file, creates bill + extracted items (`manual_review_required` or `gemini_vision`).
- `POST /api/v1/bills/sample` — Body: `{ sample_id }`. Creates a pre-populated illustrative gold/silver bill for instant testing.
- `GET /api/v1/bills` — Paginated list of authenticated user's bills.
- `GET /api/v1/bills/<id>` — Full bill details, items, charges, and latest analysis.
- `GET /api/v1/bills/<id>/file` — Authenticated download/preview of uploaded bill image/PDF.
- `PATCH /api/v1/bills/<id>/items` — Update bill header & extracted item fields after user review.
- `POST /api/v1/bills/<id>/analyze` — Body: `{ language? }`. Runs deterministic calculation + market price comparison + grounded AI explanation.
- `GET /api/v1/bills/<id>/analysis` — Retrieve latest analysis record.
- `DELETE /api/v1/bills/<id>` — Delete bill, analysis, AI chats, and uploaded file.

## Market Prices
- `GET /api/v1/prices/latest` — Optional query params: `product`, `purity`, `unit`.
- `GET /api/v1/prices/history` — Query params: `product`, `purity`, `days`.
- `GET /api/v1/prices/sources` — Configured benchmark price sources & freshness status.
- `GET /api/v1/prices/compare` — Query params: `product`, `purity`, `billed_rate`, `unit`.

## AI Assistant & Voice
- `POST /api/v1/ai/explain` — Body: `{ bill_id, language }`. Regenerate explanation in another language.
- `POST /api/v1/ai/chat` — Body: `{ bill_id?, message, language }`. Grounded Q&A response.
- `GET /api/v1/ai/conversations` — Fetch chat messages (optional `?bill_id=<id>`).
- `POST /api/v1/ai/voice/transcribe` — Server STT hook (returns Web Speech API guidance if no cloud STT configured).
- `POST /api/v1/ai/voice/speak` — Server TTS hook (returns client TTS guidance if no cloud TTS configured).
- `POST /api/v1/ai/translate` — Translate explanation text to a supported language.

## Admin
- `GET /api/v1/admin/overview` — Aggregate counts, source freshness, processing stats.
- `PATCH /api/v1/admin/sources/<id>` — Activate/deactivate a price source or update priority.
