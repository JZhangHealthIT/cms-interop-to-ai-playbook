"""Optional Live Epic on FHIR R4 Backend Services Connector.

Uses JWT-signed OAuth 2.0 (SMART Backend Services / client_credentials) with
`requests` and `PyJWT` against the Epic non-production R4 sandbox.

If environment variables or the private key are not configured, this module
prints a clear message and falls back cleanly to the sanitized synthetic bundle
at `data/epic_r4_provider_sample.json` (zero PHI, zero login required).
"""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

import jwt
import requests
from dotenv import load_dotenv

LAB_DIR = Path(__file__).resolve().parent
DEFAULT_EPIC_BASE_URL = (
    "https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4/"
)
DEFAULT_TOKEN_URL = (
    "https://fhir.epic.com/interconnect-fhir-oauth/oauth2/token"
)
DEFAULT_SAMPLE_BUNDLE = LAB_DIR / "data" / "epic_r4_provider_sample.json"


def _load_env() -> None:
    """Load `.env` from the lab directory or repository root if present."""
    for candidate in (LAB_DIR / ".env", LAB_DIR.parents[1] / ".env"):
        if candidate.exists():
            load_dotenv(candidate, override=False)
            return
    load_dotenv(override=False)


def _discover_token_url(fhir_base_url: str) -> str:
    """Resolve the OAuth 2.0 token endpoint from SMART configuration."""
    well_known = fhir_base_url.rstrip("/") + "/.well-known/smart-configuration"
    try:
        resp = requests.get(well_known, timeout=10)
        resp.raise_for_status()
        token_endpoint = resp.json().get("token_endpoint")
        if token_endpoint:
            return token_endpoint
    except Exception:
        pass
    return DEFAULT_TOKEN_URL


def _request_access_token(
    client_id: str,
    private_key_path: Path,
    token_url: str,
    scope: str = "system/Patient.read system/Encounter.read system/Condition.read system/MedicationRequest.read",
) -> str:
    """Mint an RS384 client assertion JWT and exchange it for an access token."""
    private_key = private_key_path.read_text(encoding="utf-8")
    now = int(time.time())
    claims = {
        "iss": client_id,
        "sub": client_id,
        "aud": token_url,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + 300,  # 5-minute max lifetime per SMART Backend Services
    }
    assertion = jwt.encode(claims, private_key, algorithm="RS384")

    resp = requests.post(
        token_url,
        data={
            "grant_type": "client_credentials",
            "client_assertion_type": (
                "urn:ietf:params:oauth:client-assertion-type:jwt-bearer"
            ),
            "client_assertion": assertion,
            "scope": scope,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def load_sample_epic_bundle(
    sample_path: Path = DEFAULT_SAMPLE_BUNDLE,
) -> dict[str, Any]:
    """Load the sanitized synthetic Epic on FHIR R4 Bundle from disk."""
    with sample_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def fetch_epic_provider_bundle(
    patient_id: str | None = None,
    sample_path: Path = DEFAULT_SAMPLE_BUNDLE,
) -> tuple[dict[str, Any], str]:
    """Fetch a provider-side R4 Bundle from Epic, or fall back to sample JSON.

    Returns:
        (fhir_bundle_dict, source_label)
    """
    _load_env()

    client_id = os.getenv("EPIC_CLIENT_ID", "").strip()
    key_path_raw = os.getenv("EPIC_PRIVATE_KEY_PATH", "").strip()
    fhir_base_url = (
        os.getenv("EPIC_FHIR_BASE_URL", DEFAULT_EPIC_BASE_URL).strip()
        or DEFAULT_EPIC_BASE_URL
    )
    target_patient = (
        patient_id
        or os.getenv("EPIC_SAMPLE_PATIENT_ID", "").strip()
    )

    placeholder_values = {
        "",
        "your-non-production-client-id-here",
        "./keys/epic_private_key.pem",
    }

    if not client_id or client_id in placeholder_values or not key_path_raw:
        print(
            "[Epic Client] .env not configured (missing EPIC_CLIENT_ID or "
            "EPIC_PRIVATE_KEY_PATH). Falling back to synthetic sample bundle: "
            f"{sample_path.relative_to(LAB_DIR)}"
        )
        return load_sample_epic_bundle(sample_path), "synthetic_sample_fallback"

    key_path = Path(key_path_raw)
    if not key_path.is_absolute():
        key_path = (LAB_DIR / key_path).resolve()

    if not key_path.exists():
        print(
            f"[Epic Client] Private key file not found at '{key_path}'. "
            "Falling back to synthetic sample bundle: "
            f"{sample_path.relative_to(LAB_DIR)}"
        )
        return load_sample_epic_bundle(sample_path), "synthetic_sample_fallback"

    if not target_patient:
        print(
            "[Epic Client] EPIC_SAMPLE_PATIENT_ID is not set. "
            "Falling back to synthetic sample bundle: "
            f"{sample_path.relative_to(LAB_DIR)}"
        )
        return load_sample_epic_bundle(sample_path), "synthetic_sample_fallback"

    token_url = _discover_token_url(fhir_base_url)
    try:
        access_token = _request_access_token(
            client_id=client_id,
            private_key_path=key_path,
            token_url=token_url,
        )
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/fhir+json",
        }
        base = fhir_base_url.rstrip("/")
        entries: list[dict[str, Any]] = []

        # Patient resource
        pat_resp = requests.get(
            f"{base}/Patient/{target_patient}", headers=headers, timeout=15
        )
        pat_resp.raise_for_status()
        pat_res = pat_resp.json()
        entries.append(
            {"fullUrl": f"{base}/Patient/{target_patient}", "resource": pat_res}
        )

        # Related clinical resources (Encounter, Condition, MedicationRequest)
        for resource_type in ("Encounter", "Condition", "MedicationRequest"):
            resp = requests.get(
                f"{base}/{resource_type}",
                params={"patient": target_patient},
                headers=headers,
                timeout=15,
            )
            resp.raise_for_status()
            bundle = resp.json()
            entries.extend(bundle.get("entry", []))

        live_bundle = {
            "resourceType": "Bundle",
            "id": f"epic-live-{target_patient}",
            "type": "searchset",
            "total": len(entries),
            "entry": entries,
        }
        print(
            f"[Epic Client] Connected to {fhir_base_url} and fetched "
            f"{len(entries)} resources for Patient/{target_patient}."
        )
        return live_bundle, "epic_live_r4"

    except Exception as exc:
        print(
            f"[Epic Client] Live Epic request failed ({exc}). "
            "Falling back to synthetic sample bundle: "
            f"{sample_path.relative_to(LAB_DIR)}"
        )
        return load_sample_epic_bundle(sample_path), "synthetic_sample_fallback"


def main() -> None:
    bundle, source = fetch_epic_provider_bundle()
    counts: dict[str, int] = {}
    for entry in bundle.get("entry", []):
        rtype = entry.get("resource", {}).get("resourceType", "Unknown")
        counts[rtype] = counts.get(rtype, 0) + 1

    print(f"Source : {source}")
    print(f"Total  : {len(bundle.get('entry', []))} FHIR R4 resources")
    print(f"Types  : {counts}")


if __name__ == "__main__":
    main()
