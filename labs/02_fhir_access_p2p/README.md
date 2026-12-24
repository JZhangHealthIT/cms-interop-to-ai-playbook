# Lab 02: Patient Access, Provider Access & Payer-to-Payer APIs (`CMS-0057-F`)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/JZhangHealthIT/cms-interop-to-ai-playbook/blob/main/labs/02_fhir_access_p2p/part2_colab_demo.ipynb)

No local installation, Docker, or credentials are required—open **[`part2_colab_demo.ipynb`](part2_colab_demo.ipynb)** in Google Colab and click **`Runtime -> Run all`**.

## What This Notebook Demonstrates

- **Provider Access API (Opt-Out + Attribution):** Uses DuckDB SQL to enforce attribution and opt-out rules while stripping prescription drug PAs, provider remittances, and enrollee cost-sharing.
- **Payer-to-Payer API (Opt-In + 5-Year Merge):** Merges 6+ years of synthetic prior-plan and current-plan FHIR R4 data (`2019`–`2026`), enforces the 5-year lookback window, excludes denied/drug PAs, deduplicates overlapping conditions, and plots a visual timeline.
- **Epic on FHIR R4 Provider Reconciliation:** Joins payer claims and PAs against a sanitized synthetic Epic on FHIR R4 `Bundle` (`epic_r4_provider_sample.json`) to surface medical vs. pharmacy benefit splits and EHR-only clinical gaps, with an optional guarded snippet for testing a live `fhir.epic.com` sandbox via Colab Secrets.
