# SahiDaam AI — Product Requirements Summary

> **Tagline:** सही दाम, सही हिसाब, सही जानकारी।

## Finalized Direction
- **Product Name:** SahiDaam AI
- **Platforms:** Android (Flutter roadmap) + Web (Vue.js 3 MVP live in `web/`)
- **Initial Launch Scope:** Gold (24K/999, 24K/995, 22K/916, 18K/750, 14K/585) and Silver (999, 925)
- **Future Categories:** Cement, steel, fertilisers, groceries, electronics (reusable product & pricing engine)
- **Languages:** Hindi (primary) + English + regional expansion (Bhojpuri, Marathi, Tamil scaffolds included)
- **Independence Principle:** Independent consumer transparency utility. Monetisation must never bias price comparisons.

## MVP Acceptance Journey
1. View gold & silver reference rates with source name, purity, unit, freshness status, and IST timestamp.
2. Photograph/upload a bill image or PDF (or try a built-in illustrative sample bill).
3. Review & edit extracted fields before running verification.
4. Run deterministic Python `Decimal` arithmetic verification (separate from market-rate comparison).
5. Compare the billed rate against a matched purity/unit reference rate.
6. Read and listen to the explanation in simple Hindi / English / regional language.
7. Ask follow-up questions using text or voice.
8. Revisit saved bills in Purchase History or delete uploaded documents & data.

## Four-State Verification Status System
| Status | Meaning |
| --- | --- |
| `verified` | Arithmetic matches within rounding tolerance / billed rate aligns closely with reference. |
| `needs_review` | Unusual charge, noticeable rate gap, or purity-adjusted comparison requires consumer attention. |
| `calculation_error` | Printed invoice total does not match the deterministic sum of extracted values. |
| `insufficient_data` | Critical field (weight, rate, purity) or matching reference rate is missing. |

> Never equate a rate difference with fraud or claim to verify physical metal purity from a bill image.
