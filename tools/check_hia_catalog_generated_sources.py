"""Check current HIA owners specialized to the exact Agent catalog.

This source equality gate grants no native execution or release qualification.
Retained catalogs are never accepted for current owners; the original native
wrong-catalog and source-custody gates remain mandatory.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))


def generated_sources():
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_agent_journal as journal
    from tools import generate_hia_agent_schema as schema
    from tools import generate_hia_mcp_input_diagnostic as diagnostic
    from tools import generate_hia_mcp_service as service
    from tools import generate_hia_mcp_service_bootstrap as bootstrap
    from tools import generate_hia_slot_result as slot
    from tools import generate_hia_agent_describe as describe

    sources = {
        "examples/hia_bootstrap/agent_describe.hepta":
            render_assembly(describe.document()),
        "examples/hia_bootstrap/agent_journal.hepta":
            render_assembly(journal.document()),
        "examples/hia_bootstrap/slot_status_result.hepta":
            render_assembly(slot.document()),
        "examples/hia_bootstrap/mcp_input_diagnostic.hepta":
            render_assembly(diagnostic.document(
                diagnostic.source_program(), "mcp_input_diagnostic")),
        "examples/hia_bootstrap/mcp_service_bootstrap.hepta":
            render_assembly(service.document(
                bootstrap.source(), "mcp_service_bootstrap")),
    }
    for profile, path in (
            ("input", schema.SOURCE),
            ("response", schema.RESPONSE_SOURCE),
            ("verify", schema.VERIFY_RESPONSE_SOURCE)):
        sources[path.relative_to(ROOT).as_posix()] = render_assembly(
            schema.document(profile=profile))
    return {path: text.encode("utf-8") for path, text in sources.items()}


def check():
    catalog_path = ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
    catalog = catalog_path.read_bytes()
    rows = []
    for path, raw in sorted(generated_sources().items()):
        actual = (ROOT / path).read_bytes()
        rows.append({
            "path": path,
            "actual_sha256": sha256(actual).hexdigest(),
            "expected_sha256": sha256(raw).hexdigest(),
            "equal": actual == raw,
        })
    if catalog_path.read_bytes() != catalog:
        raise ValueError("Agent catalog changed during generated source check")
    stale = [row["path"] for row in rows if not row["equal"]]
    return {
        "schema": "hepta.hia.catalog-generated-source-check.v1",
        "status": "FAIL" if stale else "PASS",
        "catalog_sha256": sha256(catalog).hexdigest(),
        "source_count": len(rows),
        "stale_sources": stale,
        "sources": rows,
        "native_target_entries": 0,
    }


def main():
    result = check()
    print(json.dumps(result, sort_keys=True))
    return 1 if result["stale_sources"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
