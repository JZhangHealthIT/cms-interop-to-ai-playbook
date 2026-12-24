# Lab 02: Patient Access, Provider Access & Payer-to-Payer APIs (`CMS-0057-F`)

This zero-PHI lab demonstrates the three data-exchange APIs landing on **January 1, 2027** under **CMS-0057-F**—plus how provider-side **Epic on FHIR R4** clinical records reconcile against payer-side claims and prior authorization data using **DuckDB**.

## What Is Included

| File | Purpose |
| :--- | :--- |
| `data/patients.ndjson` | 5 synthetic patients covering active attributed access, **opt-out**, **opt-in Payer-to-Payer**, non-opted-in/unattributed, and concurrent coverage. |
| `data/payer_a_history.ndjson` | 6+ years (`2019`–`2026`) of prior payer `Coverage`, `Condition`, `ExplanationOfBenefit`, and `ClaimResponse` (medical + excluded drug + denied PAs). |
| `data/payer_b_current.ndjson` | Current payer (`2025`–`2026`) resources with remittances, cost-sharing, and medical vs. drug PAs. |
| `data/epic_r4_provider_sample.json` | Sanitized synthetic Epic on FHIR R4 `Bundle` (`Patient`, `Encounter`, `Condition`, `MedicationRequest`) for zero-login reconciliation. |
| `epic_client.py` | Optional live **Epic on FHIR R4** Backend Services connector (`requests` + `PyJWT`). Falls back cleanly to `data/epic_r4_provider_sample.json` when `.env` is unset. |
| `.env.example` | Placeholder environment template (`.env` and `*.pem` are gitignored at repo root). |
| `run_local_duckdb.py` | Runnable DuckDB pipeline verifying consent gates, exclusions, the **5-year lookback window**, and Epic-to-payer reconciliation. |

## Quick Start (Local / GitHub Mode)

From the repository root:

```bash
# Default: reads data/*.ndjson + synthetic Epic R4 sample bundle
python labs/02_fhir_access_p2p/run_local_duckdb.py

# Optional: query a local Docker HAPI FHIR R4 server (docker compose up -d)
python labs/02_fhir_access_p2p/run_local_duckdb.py --source hapi --fhir-base http://localhost:8080/fhir

# Optional: attempt live Epic on FHIR R4 sandbox auth (graceful fallback if unconfigured)
python labs/02_fhir_access_p2p/run_local_duckdb.py --live-epic
```

## Optional Live Epic Sandbox Setup

1. Copy `.env.example` to `.env`:
   ```bash
   cp labs/02_fhir_access_p2p/.env.example labs/02_fhir_access_p2p/.env
   ```
2. Set `EPIC_CLIENT_ID`, `EPIC_PRIVATE_KEY_PATH`, and `EPIC_FHIR_BASE_URL` to your non-production Epic sandbox values.
3. Keep all `.env` and `*.pem` files out of Git (both are ignored in the root `.gitignore`).
