"""Part 2 Local / GitHub DuckDB Pipeline for CMS-0057-F APIs.

Demonstrates all three data-exchange APIs in CMS-0057-F:
  1. Patient Access API   (OAuth 2.0 + OIDC; claims + non-drug PA status)
  2. Provider Access API  (Opt-out + attribution; excludes drug PAs, remittances, cost-sharing)
  3. Payer-to-Payer API   (Opt-in; 5-year lookback; excludes drug PAs, denied PAs, remittances, cost-sharing)

Plus:
  4. Epic on FHIR R4 Provider-Side Reconciliation (joins EHR Bundle vs. payer claims/PAs)

Usage:
  python run_local_duckdb.py                         # Default: reads data/*.ndjson + sample Epic bundle
  python run_local_duckdb.py --source hapi           # Reads from local Docker HAPI FHIR R4 (port 8080)
  python run_local_duckdb.py --live-epic             # Attempts Epic R4 JWT auth; falls back gracefully
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

import duckdb
import requests

from epic_client import fetch_epic_provider_bundle, load_sample_epic_bundle

LAB_DIR = Path(__file__).resolve().parent
DATA_DIR = LAB_DIR / "data"
RESOURCE_TYPES = (
    "Patient",
    "Coverage",
    "Condition",
    "ExplanationOfBenefit",
    "ClaimResponse",
)


def _ext_map(resource: dict[str, Any]) -> dict[str, Any]:
    """Flatten FHIR extensions into {tail_name: value}."""
    out: dict[str, Any] = {}
    for ext in resource.get("extension", []):
        key = ext.get("url", "").rsplit("/", 1)[-1]
        for val_key in ("valueBoolean", "valueString", "valueDate", "valueCode"):
            if val_key in ext:
                out[key] = ext[val_key]
                break
    return out


def _ref_id(ref: str | None) -> str | None:
    if not ref:
        return None
    return ref.rsplit("/", 1)[-1]


def _read_ndjson(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def _fetch_from_hapi(base_url: str) -> dict[str, list[dict[str, Any]]]:
    """Fetch FHIR R4 resources from a local Docker HAPI FHIR server."""
    base = base_url.rstrip("/")
    collected: dict[str, list[dict[str, Any]]] = {rt: [] for rt in RESOURCE_TYPES}

    for rt in RESOURCE_TYPES:
        url: str | None = f"{base}/{rt}?_count=200"
        while url:
            resp = requests.get(url, headers={"Accept": "application/fhir+json"}, timeout=10)
            resp.raise_for_status()
            bundle = resp.json()
            for entry in bundle.get("entry", []):
                res = entry.get("resource")
                if res:
                    collected[rt].append(res)
            next_url = None
            for link in bundle.get("link", []):
                if link.get("relation") == "next":
                    next_url = link.get("url")
                    break
            url = next_url
    return collected


def load_payer_resources(
    source: str, fhir_base: str
) -> tuple[list[dict[str, Any]], list[tuple[str, dict[str, Any]]]]:
    """Return (patients, tagged_payer_resources) from NDJSON or HAPI FHIR R4."""
    if source == "hapi":
        print(f"[Source] Querying local HAPI FHIR R4 server: {fhir_base}")
        try:
            by_type = _fetch_from_hapi(fhir_base)
            patients = by_type["Patient"]
            tagged: list[tuple[str, dict[str, Any]]] = []
            for rt in ("Coverage", "Condition", "ExplanationOfBenefit", "ClaimResponse"):
                for res in by_type[rt]:
                    # Infer payer from payor/insurer display if available
                    payer_tag = "HAPI_FHIR"
                    if rt == "Coverage" and res.get("payor"):
                        payer_tag = res["payor"][0].get("display", payer_tag)
                    elif rt == "ClaimResponse" and res.get("insurer"):
                        payer_tag = res["insurer"].get("display", payer_tag)
                    elif res.get("id", "").startswith(("eob-a-", "cond-a-")):
                        payer_tag = "Payer A"
                    elif res.get("id", "").startswith(("eob-b-", "cond-b-")):
                        payer_tag = "Payer B"
                    tagged.append((payer_tag, res))
            if not patients:
                print(
                    "[Source] HAPI FHIR returned 0 Patient resources. "
                    "Falling back to data/*.ndjson."
                )
                return load_payer_resources("ndjson", fhir_base)
            return patients, tagged
        except Exception as exc:
            print(
                f"[Source] Could not reach HAPI FHIR at {fhir_base} ({exc}). "
                "Start it with `docker compose up -d` or use `--source ndjson`. "
                "Falling back to data/*.ndjson."
            )

    print(f"[Source] Loading synthetic Bulk FHIR NDJSON files from: {DATA_DIR}")
    patients = _read_ndjson(DATA_DIR / "patients.ndjson")
    tagged = [("Payer A", r) for r in _read_ndjson(DATA_DIR / "payer_a_history.ndjson")]
    tagged += [("Payer B", r) for r in _read_ndjson(DATA_DIR / "payer_b_current.ndjson")]
    return patients, tagged


def build_duckdb_tables(
    con: duckdb.DuckDBPyConnection,
    patients: list[dict[str, Any]],
    tagged_resources: list[tuple[str, dict[str, Any]]],
    epic_bundle: dict[str, Any],
) -> None:
    """Normalize FHIR R4 JSON payloads into clean relational DuckDB tables."""
    patient_rows = []
    for p in patients:
        ext = _ext_map(p)
        name_obj = (p.get("name") or [{}])[0]
        full_name = " ".join(name_obj.get("given", []) + [name_obj.get("family", "")]).strip()
        mbi = next(
            (
                ident.get("value")
                for ident in p.get("identifier", [])
                if ident.get("system") == "http://example.org/sid/syn-mbi"
            ),
            None,
        )
        patient_rows.append(
            (
                p.get("id"),
                mbi,
                full_name,
                bool(ext.get("provider-access-attributed", False)),
                bool(ext.get("provider-access-opt-out", False)),
                bool(ext.get("p2p-opt-in", False)),
                ext.get("p2p-opt-in-offered-date"),
                ext.get("p2p-opt-in-date"),
                bool(ext.get("concurrent-coverage", False)),
                ext.get("prior-payer"),
                ext.get("current-payer"),
                ext.get("scenario-label", ""),
            )
        )

    con.execute(
        """
        CREATE TABLE patients (
            patient_id VARCHAR,
            syn_mbi VARCHAR,
            full_name VARCHAR,
            is_attributed BOOLEAN,
            provider_opt_out BOOLEAN,
            p2p_opt_in BOOLEAN,
            p2p_offered_date DATE,
            p2p_opt_in_date DATE,
            concurrent_coverage BOOLEAN,
            prior_payer VARCHAR,
            current_payer VARCHAR,
            scenario_label VARCHAR
        )
        """
    )
    con.executemany(
        "INSERT INTO patients VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        patient_rows,
    )

    cov_rows, cond_rows, eob_rows, pa_rows = [], [], [], []
    for payer, r in tagged_resources:
        rtype = r.get("resourceType")
        if rtype == "Coverage":
            period = r.get("period") or {}
            cov_rows.append(
                (
                    r.get("id"),
                    payer,
                    _ref_id((r.get("beneficiary") or {}).get("reference")),
                    r.get("status"),
                    period.get("start"),
                    period.get("end"),
                )
            )
        elif rtype == "Condition":
            coding = ((r.get("code") or {}).get("coding") or [{}])[0]
            cond_rows.append(
                (
                    r.get("id"),
                    payer,
                    _ref_id((r.get("subject") or {}).get("reference")),
                    coding.get("code"),
                    coding.get("display"),
                    r.get("recordedDate"),
                )
            )
        elif rtype == "ExplanationOfBenefit":
            claim_type = ((r.get("type") or {}).get("coding") or [{}])[0].get("code")
            diag_list = r.get("diagnosis") or [{}]
            diag_coding = (
                (diag_list[0].get("diagnosisCodeableConcept") or {}).get("coding") or [{}]
            )[0]
            totals = {
                ((t.get("category") or {}).get("coding") or [{}])[0].get("code"): (
                    (t.get("amount") or {}).get("value")
                )
                for t in r.get("total", [])
            }
            cost_sharing = (
                (totals.get("copay") or 0.0)
                + (totals.get("deductible") or 0.0)
                + (totals.get("coinsurance") or 0.0)
            )
            remittance = ((r.get("payment") or {}).get("amount") or {}).get("value")
            eob_rows.append(
                (
                    r.get("id"),
                    payer,
                    _ref_id((r.get("patient") or {}).get("reference")),
                    claim_type,
                    (r.get("billablePeriod") or {}).get("start"),
                    (r.get("provider") or {}).get("display"),
                    diag_coding.get("code"),
                    diag_coding.get("display"),
                    remittance,
                    cost_sharing,
                )
            )
        elif rtype == "ClaimResponse" and r.get("use") == "preauthorization":
            claim_type = ((r.get("type") or {}).get("coding") or [{}])[0].get("code")
            ext = _ext_map(r)
            pa_rows.append(
                (
                    r.get("id"),
                    payer,
                    _ref_id((r.get("patient") or {}).get("reference")),
                    claim_type,
                    r.get("created"),
                    r.get("preAuthRef"),
                    ext.get("pa-status"),
                    ext.get("service-code"),
                    r.get("disposition"),
                )
            )

    con.execute(
        """
        CREATE TABLE coverages (
            coverage_id VARCHAR, payer VARCHAR, patient_id VARCHAR,
            status VARCHAR, period_start DATE, period_end DATE
        )
        """
    )
    con.executemany("INSERT INTO coverages VALUES (?, ?, ?, ?, ?, ?)", cov_rows)

    con.execute(
        """
        CREATE TABLE conditions (
            condition_id VARCHAR, payer VARCHAR, patient_id VARCHAR,
            icd10_code VARCHAR, display VARCHAR, recorded_date DATE
        )
        """
    )
    con.executemany("INSERT INTO conditions VALUES (?, ?, ?, ?, ?, ?)", cond_rows)

    con.execute(
        """
        CREATE TABLE eobs (
            eob_id VARCHAR, payer VARCHAR, patient_id VARCHAR,
            claim_type VARCHAR, service_date DATE, provider_name VARCHAR,
            icd10_code VARCHAR, dx_display VARCHAR,
            provider_remittance DOUBLE, enrollee_cost_sharing DOUBLE
        )
        """
    )
    con.executemany("INSERT INTO eobs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", eob_rows)

    con.execute(
        """
        CREATE TABLE prior_auths (
            pa_id VARCHAR, payer VARCHAR, patient_id VARCHAR,
            claim_type VARCHAR, created_date DATE, pre_auth_ref VARCHAR,
            pa_status VARCHAR, service_code VARCHAR, disposition VARCHAR
        )
        """
    )
    con.executemany("INSERT INTO prior_auths VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", pa_rows)

    # Epic R4 provider bundle tables
    epic_mbi_by_id: dict[str, str | None] = {}
    epic_rows = []
    for entry in epic_bundle.get("entry", []):
        res = entry.get("resource") or {}
        rt = res.get("resourceType")
        if rt == "Patient":
            mbi = next(
                (
                    ident.get("value")
                    for ident in res.get("identifier", [])
                    if ident.get("system") == "http://example.org/sid/syn-mbi"
                ),
                None,
            )
            epic_mbi_by_id[res.get("id", "")] = mbi

    for entry in epic_bundle.get("entry", []):
        res = entry.get("resource") or {}
        rt = res.get("resourceType")
        if rt not in ("Condition", "MedicationRequest", "Encounter"):
            continue
        subj_id = _ref_id((res.get("subject") or {}).get("reference")) or ""
        syn_mbi = epic_mbi_by_id.get(subj_id)

        code_val, code_display, event_date = None, None, None
        if rt == "Condition":
            codings = (res.get("code") or {}).get("coding") or []
            icd = next((c for c in codings if "icd-10" in c.get("system", "")), codings[0] if codings else {})
            code_val, code_display = icd.get("code"), icd.get("display")
            event_date = res.get("recordedDate") or res.get("onsetDateTime")
        elif rt == "MedicationRequest":
            codings = (res.get("medicationCodeableConcept") or {}).get("coding") or [{}]
            reasons = ((res.get("reasonCode") or [{}])[0].get("coding") or [{}])[0]
            code_val = reasons.get("code")
            code_display = f"{codings[0].get('display')} (RxNorm {codings[0].get('code')})"
            event_date = res.get("authoredOn")
        elif rt == "Encounter":
            reasons = ((res.get("reasonCode") or [{}])[0].get("coding") or [{}])[0]
            enc_types = (res.get("type") or [{}])[0]
            code_val = reasons.get("code")
            code_display = enc_types.get("text")
            event_date = ((res.get("period") or {}).get("start") or "")[:10]

        epic_rows.append((res.get("id"), syn_mbi, rt, code_val, code_display, event_date))

    con.execute(
        """
        CREATE TABLE epic_provider_records (
            epic_resource_id VARCHAR, syn_mbi VARCHAR, resource_type VARCHAR,
            icd10_code VARCHAR, description VARCHAR, event_date DATE
        )
        """
    )
    con.executemany(
        "INSERT INTO epic_provider_records VALUES (?, ?, ?, ?, ?, ?)", epic_rows
    )


def _print_section(title: str, query_result: duckdb.DuckDBPyRelation) -> None:
    print(f"\n{'=' * 78}\n{title}\n{'=' * 78}")
    query_result.show(max_width=140, max_rows=50)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run Part 2 CMS-0057-F DuckDB verification & Epic R4 reconciliation."
    )
    parser.add_argument(
        "--source",
        choices=("ndjson", "hapi"),
        default="ndjson",
        help="Load payer data from local NDJSON files (default) or HAPI FHIR R4.",
    )
    parser.add_argument(
        "--fhir-base",
        default="http://localhost:8080/fhir",
        help="Base URL for local Docker HAPI FHIR R4 server.",
    )
    parser.add_argument(
        "--as-of",
        default="2027-01-01",
        help="Reference date (YYYY-MM-DD) for the 5-year Payer-to-Payer lookback.",
    )
    parser.add_argument(
        "--live-epic",
        action="store_true",
        help="Attempt live Epic on FHIR R4 JWT auth (falls back to sample JSON if unset).",
    )
    args = parser.parse_args()

    as_of_date = date.fromisoformat(args.as_of)
    lookback_start = date(as_of_date.year - 5, as_of_date.month, as_of_date.day)

    patients, tagged_resources = load_payer_resources(args.source, args.fhir_base)

    if args.live_epic:
        epic_bundle, epic_source = fetch_epic_provider_bundle()
    else:
        epic_bundle = load_sample_epic_bundle()
        epic_source = "data/epic_r4_provider_sample.json"

    print(f"[Epic Bundle] Loaded from: {epic_source}")
    print(f"[Window] Payer-to-Payer 5-year lookback: {lookback_start} -> {as_of_date}")

    con = duckdb.connect(":memory:")
    build_duckdb_tables(con, patients, tagged_resources, epic_bundle)

    # 1. Patient Access API (pat-001: claims + non-drug PA status/decisions)
    _print_section(
        "1) PATIENT ACCESS API — pat-001 (Medical PAs Included, Drug PAs Excluded)",
        con.sql(
            """
            SELECT
                pa_id,
                payer,
                claim_type,
                created_date,
                service_code,
                pa_status,
                disposition,
                CASE
                    WHEN claim_type = 'pharmacy' THEN 'EXCLUDED (Drug PA)'
                    ELSE 'INCLUDED (Non-Drug PA)'
                END AS cms_0057_decision
            FROM prior_auths
            WHERE patient_id = 'pat-001'
            ORDER BY created_date
            """
        ),
    )

    # 2. Provider Access API Eligibility & Consent Matrix
    _print_section(
        "2) PROVIDER ACCESS API — Consent & Attribution Gate (Opt-Out Model)",
        con.sql(
            """
            SELECT
                patient_id,
                full_name,
                is_attributed,
                provider_opt_out,
                CASE
                    WHEN NOT is_attributed THEN 'BLOCKED: Not Attributed'
                    WHEN provider_opt_out THEN 'BLOCKED: Patient Opted Out'
                    ELSE 'ELIGIBLE (Bulk FHIR $export)'
                END AS provider_access_status
            FROM patients
            ORDER BY patient_id
            """
        ),
    )

    # 2b. Provider Access Redacted Claims (strips remittances, cost-sharing, pharmacy)
    _print_section(
        "2b) PROVIDER ACCESS PAYLOAD — Redacted EOBs (No Remittances / Cost-Share / Rx)",
        con.sql(
            """
            SELECT
                e.eob_id,
                e.patient_id,
                e.payer,
                e.claim_type,
                e.service_date,
                e.icd10_code,
                NULL::DOUBLE AS provider_remittance_redacted,
                NULL::DOUBLE AS enrollee_cost_sharing_redacted
            FROM eobs e
            JOIN patients p ON e.patient_id = p.patient_id
            WHERE p.is_attributed = TRUE
              AND p.provider_opt_out = FALSE
              AND e.claim_type <> 'pharmacy'
            ORDER BY e.patient_id, e.service_date
            """
        ),
    )

    # 3a. Payer-to-Payer Consent & SLA Gate
    _print_section(
        "3a) PAYER-TO-PAYER API — Opt-In, 1-Week Offer & Concurrent Sync Status",
        con.sql(
            """
            SELECT
                patient_id,
                full_name,
                p2p_opt_in,
                p2p_offered_date,
                p2p_opt_in_date,
                concurrent_coverage,
                CASE
                    WHEN p2p_opt_in AND concurrent_coverage
                        THEN 'ELIGIBLE (Quarterly Concurrent Sync)'
                    WHEN p2p_opt_in
                        THEN 'ELIGIBLE (1-Day SLA, 5-Yr Lookback)'
                    ELSE 'BLOCKED: Awaiting Opt-In'
                END AS p2p_status
            FROM patients
            ORDER BY patient_id
            """
        ),
    )

    # 3b. Payer-to-Payer 5-Year Lookback Audit for pat-003 (Elena Brooks)
    _print_section(
        f"3b) PAYER-TO-PAYER LOOKBACK AUDIT — pat-003 ({lookback_start} to {as_of_date})",
        con.sql(
            f"""
            SELECT
                'ExplanationOfBenefit' AS resource_type,
                e.eob_id AS resource_id,
                e.service_date AS event_date,
                e.claim_type AS category,
                e.dx_display AS summary,
                CASE
                    WHEN e.service_date < DATE '{lookback_start}' THEN 'EXCLUDED (Outside 5-Yr Window)'
                    WHEN e.claim_type = 'pharmacy' THEN 'EXCLUDED (Pharmacy Claim)'
                    ELSE 'INCLUDED (Remittance & Cost-Share Stripped)'
                END AS p2p_filter_result
            FROM eobs e
            JOIN patients p ON e.patient_id = p.patient_id
            WHERE e.patient_id = 'pat-003' AND e.payer LIKE 'Payer A%' AND p.p2p_opt_in = TRUE
            UNION ALL
            SELECT
                'ClaimResponse (PA)' AS resource_type,
                pa.pa_id AS resource_id,
                pa.created_date AS event_date,
                pa.claim_type || ' / ' || pa.pa_status AS category,
                pa.service_code AS summary,
                CASE
                    WHEN pa.created_date < DATE '{lookback_start}' THEN 'EXCLUDED (Outside 5-Yr Window)'
                    WHEN pa.claim_type = 'pharmacy' THEN 'EXCLUDED (Drug PA)'
                    WHEN pa.pa_status = 'denied' THEN 'EXCLUDED (Denied PA)'
                    ELSE 'INCLUDED (Non-Drug Approved/Pending PA)'
                END AS p2p_filter_result
            FROM prior_auths pa
            JOIN patients p ON pa.patient_id = p.patient_id
            WHERE pa.patient_id = 'pat-003' AND pa.payer LIKE 'Payer A%' AND p.p2p_opt_in = TRUE
            ORDER BY resource_type, event_date
            """
        ),
    )

    # 4. Epic on FHIR R4 Provider-Side Reconciliation for pat-001
    _print_section(
        "4) EPIC ON FHIR R4 <-> PAYER CLAIMS & PA RECONCILIATION (pat-001 / SYN-MBI-1001)",
        con.sql(
            """
            SELECT
                e.resource_type AS epic_resource,
                e.icd10_code,
                e.description AS epic_ehr_detail,
                e.event_date AS ehr_date,
                COALESCE(c.payer_claim_count, 0) AS payer_claims_matched,
                c.latest_payer_service_date,
                CASE
                    WHEN e.resource_type = 'MedicationRequest'
                        THEN 'EHR drug order context (Drug PAs excluded by CMS-0057-F)'
                    WHEN COALESCE(c.payer_claim_count, 0) > 0
                        THEN 'RECONCILED (EHR + Payer match)'
                    ELSE 'EHR-ONLY (No payer claim matched)'
                END AS reconciliation_note
            FROM epic_provider_records e
            JOIN patients p ON e.syn_mbi = p.syn_mbi
            LEFT JOIN (
                SELECT
                    patient_id,
                    icd10_code,
                    COUNT(*) AS payer_claim_count,
                    MAX(service_date) AS latest_payer_service_date
                FROM eobs
                WHERE claim_type <> 'pharmacy'
                GROUP BY patient_id, icd10_code
            ) c
              ON p.patient_id = c.patient_id
             AND e.icd10_code = c.icd10_code
            ORDER BY e.event_date, e.resource_type
            """
        ),
    )

    print("\n[Done] Zero-PHI CMS-0057-F verification complete.\n")


if __name__ == "__main__":
    main()
