# Lab 02: Patient Access, Provider Access & Payer-to-Payer APIs (`CMS-0057-F`)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/JZhangHealthIT/cms-interop-to-ai-playbook/blob/main/labs/02_fhir_access_p2p/part2_colab_demo.ipynb)

No local installation, Docker, or credentials are required—open **[`part2_colab_demo.ipynb`](part2_colab_demo.ipynb)** in Google Colab and click **`Runtime -> Run all`**.

## Data Sources & Attribution

This lab uses **open, zero-login, non-PHI external FHIR R4 sources** (no fabricated EHR mock fixtures):

- **Source 1 — HAPI FHIR Public R4 Test Server (Live Endpoint):** `https://hapi.fhir.org/baseR4` — queried live via HTTP GET/search for `Patient`, `Condition`, `MedicationRequest`, and `Encounter` resources.
- **Source 2 — MITRE Synthea™ Synthetic FHIR R4 Patient Bundle (Fallback Fixture):** Open-source, non-PHI synthetic patient record saved verbatim at [`data/synthea_r4_patient_sample.json`](data/synthea_r4_patient_sample.json) so the notebook runs reliably even if the public HAPI server resets or times out.
  - **Official Download URL:** `https://raw.githubusercontent.com/synthetichealth/synthea-sample-data/main/downloads/latest/synthea_sample_data_fhir_latest.zip`
  - **Source Bundle:** `Roger751_Nienow652_cd7efc21-7ec8-8335-2df2-26aa31b12e71.json` (Patient ID `cd7efc21-7ec8-8335-2df2-26aa31b12e71`)
  - **Date Fetched:** `2026-12-24`
- **CMS-0057-F Governance Fixtures:** Lightweight payer-side rule tables (`data/patients.ndjson`, `data/payer_a_history.ndjson`, `data/payer_b_current.ndjson`) encode consent flags (`opt-out` vs. `opt-in`), 5-year lookback dates, and medical-vs-drug PA exclusions that public FHIR sandboxes do not publish natively.

> **Production EHR Note (e.g., Epic on FHIR):** Connecting to a production EHR (such as Epic on FHIR R4) uses the same RESTful FHIR R4 resource patterns demonstrated here, but adds **SMART Backend Services OAuth 2.0** (RS384-signed JWT assertions), a hosted **JWKS URL** for public-key discovery, **vendor-specific extensions/OIDs** (e.g., internal MRN systems and proprietary extensions), and **payer-specific API rules under CMS-0057-F** (attribution verification, member matching via PDex `$member-match`, and rate/audit controls).

## What This Notebook Demonstrates

- **Provider Access API (Opt-Out + Attribution):** DuckDB SQL enforces attribution and opt-out rules while stripping prescription drug PAs, provider remittances, and enrollee cost-sharing.
- **Payer-to-Payer API (Opt-In + 5-Year Merge):** Merges 6+ years of prior-plan and current-plan FHIR R4 data (`2019`–`2026`), enforces the 5-year lookback window, excludes denied/drug PAs, deduplicates overlapping conditions, and plots a visual timeline.
- **Open Provider FHIR R4 Reconciliation:** Fetches real `Patient`, `Condition`, `MedicationRequest`, and `Encounter` records from `https://hapi.fhir.org/baseR4` (automatic fallback to the verbatim MITRE Synthea™ R4 bundle) and reconciles them via an explicit member-match crosswalk against payer claims and prior authorizations.
