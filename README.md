# CMS Interoperability to Healthcare AI Playbook

A 6-part engineering and policy series breaking down recent **CMS and ONC healthcare IT rules** (CMS-0057-F, CMS-1848-F, Price Transparency, and HTI-5)—paired with **free, open-source, hands-on labs** built on public HAPI FHIR R4, Synthea, DuckDB, and modern AI/MCP patterns.

> **Core Thesis:** Healthcare AI rarely fails because models are weak—it fails because clinical, claims, and pricing data sit in incompatible silos. Federal interoperability mandates are quietly building the exact structured rails that safe, auditable healthcare AI requires.

## 6-Part Series & Hands-On Labs

| Part | Topic & Rule | Status | Lab Folder |
| :--- | :--- | :--- | :--- |
| **1** | **The 2027 Healthcare IT Regulatory Map** *(CMS-0057-F, CMS-1848-F, HTI-5)* | In Progress | `labs/01_standards_matrix/` |
| **2** | **Patient & Provider Access APIs** *(Bulk FHIR, Attribution & Opt-Out)* | Planned | `labs/02_bulk_fhir_duckdb/` |
| **3** | **Payer-to-Payer API** *(5-Year Longitudinal Merge in 24 Hours)* | Planned | `labs/03_payer_to_payer/` |
| **4** | **Prior Authorization API Simulator** *(Live 9-Step CRD / DTR / PAS)* | Planned | `labs/04_prior_auth_crd_pas/` |
| **5** | **ACO Digital Quality Measures (dQMs)** *(CMS-1848-F & Care-Gap Extraction)* | Planned | `labs/05_aco_dqm_care_gaps/` |
| **6** | **Price Transparency & Post-HTI-5 AI** *(MRF JSON + FHIR via MCP)* | Planned | `labs/06_mrf_pricing_mcp/` |

## Stack & Data Hygiene

* **100% Open & Free Stack:** Public HAPI FHIR R4, Synthea synthetic patients, CMS public MRF/LCD schemas, Python, DuckDB, FastMCP, and React/Vite hosted on GitHub Pages.
* **Zero PHI / Zero Proprietary Data:** Every lab runs exclusively on synthetic or publicly published federal datasets.
