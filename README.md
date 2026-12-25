# CMS Interoperability to Healthcare AI Playbook

A 4-part **visual-first, case-study series** breaking down recent **CMS and ONC healthcare IT rules** (CMS-0057-F, CMS-1848-F, Price Transparency, and HTI-5)—paired with **free, open-source, hands-on labs** built on Docker HAPI FHIR R4, Synthea, DuckDB, and Python.

> **Core Thesis:** Healthcare AI rarely fails because models are weak—it fails because clinical, claims, and pricing data sit in incompatible silos. Federal interoperability mandates are quietly building the exact structured rails that safe, auditable healthcare AI requires.

## Why This Playbook Matters

**CMS-0057-F** (the CMS Interoperability and Prior Authorization Final Rule) is reshaping clinical and payer IT operations from the ground up. Preparing for the **January 1, 2027** API deadline isn't just about exposing endpoints to check a compliance box—it moves healthcare away from manual faxes, payer portals, and fragmented records toward **standardized, governed FHIR exchange**.

That forces organizations to standardize clinical data, verify identities, govern access, and embed real-time data exchange directly into clinical workflows. It is also the exact operational foundation needed for safe, auditable healthcare AI—aligning directly with CMS's broader **Clinical Super Intelligence Roadmap**.

## How Every Part Is Structured (4-Pillar Format)

Every part in this series follows the same lightweight, practical blueprint—no bloated frontend frameworks, just clear visuals, plain-English policy walkthroughs, primary sources, and runnable code:

1. **Visual First:** High-clarity diagrams contrasting **what happens today** vs. **what changes by 2027**.
2. **Simple Case Study:** Plain-English breakdown of each federal rule paired with how the free, open-source stack works end-to-end (**Docker HAPI FHIR R4**, **Synthea**, **DuckDB**, and **Python**).
3. **Official References:** Direct citations and links to **CMS fact sheets**, **Federal Register final rules**, and **HL7 / Da Vinci Implementation Guides**.
4. **Hands-On Code:** Runnable Python scripts and notebooks inside each lab folder—**zero PHI**, **100% synthetic or publicly published federal data**.

## 4-Part Series & Hands-On Labs

| Part | Topic & Rule | Status | Lab | Article |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **The 2027 Healthcare IT Regulatory Map** *(CMS-0057-F, CMS-1848-F, HTI-5)* | Published | [Lab 01: Standards Matrix](labs/01_standards_matrix/README.md) | [Part 1 LinkedIn Post (Published)](articles/part1_linkedin_post.md) |
| **2** | **The Data Exchange Rails: Patient, Provider & Payer-to-Payer APIs** *(Bulk FHIR, Attribution, Opt-Out vs. Opt-In & 5-Year Longitudinal Merge)* | In Progress | [Lab 02: Colab Notebook](labs/02_fhir_access_p2p/) | [Part 2 LinkedIn Article (Draft)](labs/02_fhir_access_p2p/part2_linkedin_post.md) |
| **3** | **Automating Prior Authorization** *(Live 9-Step CRD / DTR / PAS Simulator)* | Planned | `labs/03_prior_auth_crd_pas/` | Part 3 LinkedIn Article (Planned) |
| **4** | **Beyond Compliance: dQMs, Price Transparency & Clinical AI** *(CMS-1848-F Care-Gap Extraction, MRF JSON + Post-HTI-5 FHIR via MCP)* | Planned | `labs/04_dqm_pricing_ai_mcp/` | Part 4 LinkedIn Article (Planned) |

## Repository Structure

```text
cms-interop-to-ai-playbook/
├── articles/                  # Visual-first case-study writeups & LinkedIn posts
├── labs/
│   ├── 01_standards_matrix/   # Part 1 standards matrix, diagrams, and LinkedIn visual
│   └── 02_fhir_access_p2p/    # Part 2 Colab-first notebook & zero-PHI synthetic FHIR R4 data
├── data/
│   ├── policies/              # Public CMS/LCD policy artifacts (zero PHI)
│   └── synthea_r4/            # Synthetic FHIR R4 patient bundles
├── docker-compose.yml         # Local HAPI FHIR R4 server (port 8080)
└── requirements.txt           # Python dependencies (DuckDB, FastAPI, MCP, etc.)
```

## Quick Start (100% Free & Open-Source Stack)

1. **Start the local HAPI FHIR R4 server:**
   ```bash
   docker compose up -d
   ```
   The FHIR R4 endpoint will be available at `http://localhost:8080/fhir`.

2. **Install Python dependencies:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Run a lab:**
   Start with [Part 1 (`labs/01_standards_matrix/README.md`)](labs/01_standards_matrix/README.md) and read the accompanying writeup in [articles/part1_linkedin_post.md](articles/part1_linkedin_post.md).

## Stack & Data Hygiene

* **100% Open & Free Stack:** Local Docker **HAPI FHIR R4**, **Synthea** synthetic patients, CMS public MRF/LCD schemas, **DuckDB**, **Python**, FastAPI, and MCP.
* **Zero PHI / Zero Proprietary Data:** Every lab runs exclusively on synthetic or publicly published federal datasets.
