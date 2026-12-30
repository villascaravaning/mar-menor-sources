"""Offline, fail-closed source-register gate. Does not fetch or publish data."""
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


class ValidationError(ValueError):
    """Invalid or incompletely verified source."""


STATUSES = {"approved", "conditional", "pending", "link_only"}
RESOURCE_TYPES = {"dataset", "collection", "service", "portal", "document"}
KINDS = {"observation", "quality_controlled_observation", "interpolated",
         "derived_l4", "model", "reanalysis", "sediment_core", "remote_sensing",
         "bibliographic_metadata", "taxonomic_metadata", "species_occurrence",
         "administrative_record", "geospatial_reference"}
RIGHTS = ("automated_access", "redistribution", "modification")
LICENSE_FIELDS = ("license", "license_url", "attribution", *RIGHTS)
REQUIRED_EVIDENCE_CHECKS = (
    "payload_integrity", "runtime_access", "schema", "temporal_coverage",
    "geographic_scope", "units_or_not_applicable", "data_kind", "quality",
    "privacy_and_sensitive_locations", "rights_and_attribution",
    "public_repository_scope",
)


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def nonempty(x):
    return isinstance(x, str) and bool(x.strip())


def url(value):
    if not nonempty(value):
        return False
    try:
        parsed = urlsplit(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password
    except ValueError:
        return False


def full_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def index(records, name):
    require(isinstance(records, list), f"{name}: expected list")
    result = {}
    for entry in records:
        require(isinstance(entry, dict), f"{name}: row is not an object")
        sid = entry.get("source_id")
        require(isinstance(sid, str) and bool(re.fullmatch(r"[a-z0-9][a-z0-9-]*", sid)),
                f"{name}: invalid source_id {sid!r}")
        require(sid not in result, f"{name}: duplicate source ID {sid}")
        result[sid] = entry
    return result


def approval(s, diagnostic, license_entry):
    sid = s["source_id"]
    def need(ok, message):
        require(ok, f"{sid}: {message}")
    need(s.get("resource_type") in {"dataset", "service"}, "approval requires a concrete dataset or service endpoint")
    need(diagnostic is not None and license_entry is not None, "approval requires matching diagnostic and license entries")
    for field in ("source_url", "api_url", "license_url"):
        need(url(s.get(field)), f"approved {field} missing or not HTTPS")
    for field in ("license", "attribution", "geographic_scope", "personal_data", "units"):
        value = s.get(field)
        need(nonempty(value) or (field == "units" and isinstance(value, dict) and bool(value)
             and all(nonempty(k) and nonempty(v) for k, v in value.items())), f"approved {field} missing")
    for field in RIGHTS:
        need(s.get(field) is True, f"unconfirmed {field}")
    need(s.get("technical_status") == "payload_validated", "technical status must be payload_validated")
    need(s.get("data_kind") in KINDS, "explicit recognized data kind required")
    for field in ("last_verified", "payload_checked_on", "coverage_start", "coverage_end"):
        need(full_date(s.get(field)), f"approved {field} must be a full ISO date")
    need(s["coverage_start"] <= s["coverage_end"] <= s["last_verified"], "invalid date coverage")
    need(s["payload_checked_on"] <= s["last_verified"] <= s["reviewed_on"], "invalid verification chronology")
    need(diagnostic.get("blockers") == [], "unresolved blockers")
    evidence = s.get("validation_evidence")
    need(isinstance(evidence, dict), "missing validation_evidence")
    need(evidence.get("payload_url") == s["api_url"], "payload URL differs from approved endpoint")
    need(isinstance(evidence.get("sha256"), str) and bool(re.fullmatch(r"[0-9a-f]{64}", evidence["sha256"])),
         "missing valid payload SHA-256")
    need(type(evidence.get("payload_bytes")) is int and evidence["payload_bytes"] > 0, "missing payload size")
    need(type(evidence.get("record_count")) is int and evidence["record_count"] > 0, "no verified records")
    need(nonempty(evidence.get("approved_scope")), "missing exact approved scope")
    need(nonempty(evidence.get("quality_policy")), "missing documented quality/missing/duplicate policy")
    need(evidence.get("display_mode") in {"historical_only", "current_eligible", "reference_only"}, "unknown display mode")
    if evidence.get("approval_scope_type") == "manual_reference_snapshot":
        need(evidence["display_mode"] == "reference_only", "manual reference snapshot cannot be a measurement")
        need(evidence.get("scheduled_collection_allowed") is False, "manual reference snapshot cannot enable scheduling")
        need(evidence.get("production_runtime_verified") is False, "manual reference snapshot cannot claim production runtime")
        fields = evidence.get("allowed_fields")
        need(isinstance(fields, list) and bool(fields) and all(nonempty(f) for f in fields)
             and len(set(fields)) == len(fields), "explicit field allowlist required")
        need(s["data_kind"] in {"bibliographic_metadata", "administrative_record", "taxonomic_metadata"},
             "manual reference snapshot requires a reference data kind")
    if evidence["display_mode"] == "current_eligible":
        need(type(evidence.get("max_age_days")) is int and evidence["max_age_days"] >= 0,
             "missing freshness limit")
        age = (date.fromisoformat(s["last_verified"]) - date.fromisoformat(s["coverage_end"])).days
        need(age <= evidence["max_age_days"], "stale for current display")
    checks = evidence.get("checks")
    need(isinstance(checks, dict), "missing evidence checks")
    for key in REQUIRED_EVIDENCE_CHECKS:
        check = checks.get(key)
        need(isinstance(check, dict) and check.get("status") == "passed"
             and nonempty(check.get("reference")) and full_date(check.get("checked_on")),
             f"missing passing documented evidence for {key}")
        need(check["checked_on"] <= s["last_verified"], f"future-dated evidence: {key}")
    need(diagnostic.get("validation_evidence") == evidence, "diagnostic evidence does not match register")


def validate(sources, licenses=None, diagnostics=None, *, expected_count=None):
    """Validate register, cross-check manifests, and require evidence for approval."""
    by_id = index(sources, "register")
    if expected_count is not None:
        require(type(expected_count) is int and expected_count == len(by_id),
                "register count does not match diagnostic manifest")
    lic = index(licenses, "licenses") if licenses is not None else None
    diag = index(diagnostics, "diagnostics") if diagnostics is not None else None
    require((lic is None) == (diag is None), "provide both companion manifests or neither")
    for entries, name in ((lic, "licenses"), (diag, "diagnostics")):
        if entries is not None:
            require(set(entries) == set(by_id), f"{name}: missing or extra source IDs")
    for sid, s in by_id.items():
        for key in ("category", "name", "institution", "access_type", "geographic_scope", "technical_status"):
            require(nonempty(s.get(key)), f"{sid}: missing {key}")
        require(s.get("approval_status") in STATUSES, f"{sid}: invalid approval status")
        require(s.get("resource_type") in RESOURCE_TYPES, f"{sid}: invalid resource type")
        require(url(s.get("source_url")), f"{sid}: invalid source URL")
        for key in ("api_url", "license_url", "documentation_url"):
            require(s.get(key) is None or url(s.get(key)), f"{sid}: invalid {key}")
        require(full_date(s.get("reviewed_on")), f"{sid}: invalid reviewed_on")
        for key in ("last_verified", "payload_checked_on", "metadata_verified_on"):
            require(s.get(key) is None or (full_date(s[key]) and s[key] <= s["reviewed_on"]),
                    f"{sid}: invalid {key}")
        for key in RIGHTS:
            value = s.get(key)
            require(value is None or type(value) is bool, f"{sid}: invalid {key}")
        parent = s.get("parent_source_id")
        if parent is not None:
            require(parent in by_id and parent != sid, f"{sid}: invalid parent reference")
        seen = {sid}
        while parent is not None:
            require(parent in by_id and parent not in seen, f"{sid}: invalid parent chain")
            seen.add(parent)
            parent = by_id[parent].get("parent_source_id")
        l, d = (lic[sid], diag[sid]) if lic is not None else (None, None)
        if l is not None:
            require(l.get("status") == s["approval_status"], f"{sid}: license status mismatch")
            require(l.get("reviewed_on") == s["reviewed_on"], f"{sid}: license review date mismatch")
            for key in LICENSE_FIELDS:
                require(l.get(key) == s.get(key), f"{sid}: license {key} mismatch")
            for key in ("approval_status", "technical_status", "category", "source_url", "api_url", "payload_checked_on"):
                require(d.get(key) == s.get(key), f"{sid}: diagnostic {key} mismatch")
            blockers = d.get("blockers")
            require(isinstance(blockers, list) and all(nonempty(b) for b in blockers)
                    and len(set(blockers)) == len(blockers), f"{sid}: invalid blocker list")
            if s["approval_status"] != "approved":
                require(bool(blockers), f"{sid}: non-approved source missing blocker")
        if s["approval_status"] == "approved":
            approval(s, d, l)
    return len(by_id)


def validate_automation_permission(status, sources):
    """Separate an approved manual reference from authorization to schedule production collection."""
    require(type(status.get("automation_enabled")) is bool, "automation flag must be boolean")
    selected = status.get("production_source_ids", [])
    require(isinstance(selected, list) and all(nonempty(x) for x in selected)
            and len(set(selected)) == len(selected), "invalid production source list")
    if not status["automation_enabled"]:
        require(not selected, "production source list must be empty while automation is disabled")
        return
    require(bool(selected), "automation requires an explicit production source list")
    by_id = index(sources, "register")
    for sid in selected:
        row = by_id.get(sid, {})
        ev = row.get("validation_evidence", {})
        require(row.get("approval_status") == "approved"
                and ev.get("approval_scope_type") != "manual_reference_snapshot"
                and ev.get("scheduled_collection_allowed") is True
                and ev.get("production_runtime_verified") is True,
                f"{sid}: approval does not authorize scheduled production collection")


def validate_repository(root):
    root = Path(root)
    def read(rel):
        with (root / rel).open(encoding="utf-8") as file:
            return json.load(file)
    register = read("data/kilderegister.json")
    licenses = read("metadata/source-licenses.json")
    diagnostics = read("metadata/source-diagnostics.json")
    status = read("metadata/update-status.json")
    sources = register["sources"]
    total = validate(sources, licenses["licenses"], diagnostics["source_results"],
                     expected_count=diagnostics["register_count"])
    require(status.get("source_count") == total, "update-status count mismatch")
    for state in STATUSES:
        require(status.get(state + "_sources") == sum(s["approval_status"] == state for s in sources),
                f"update-status {state} count mismatch")
    validate_automation_permission(status, sources)
    return total


if __name__ == "__main__":
    try:
        count = validate_repository(Path(__file__).resolve().parents[2])
    except (ValidationError, KeyError, TypeError, OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"FAILED: {error}")
    print(f"PASS: {count} source records and matching manifests (not an ingestion approval)")
