# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Read-only, transport-independent bootstrap for a single-export v9 static review."""
from base64 import b64decode
from copy import deepcopy
from hashlib import sha256
import json
import re

CORE = "hepta.hia.program.v9"
PROFILE = "validation_scalar_v9"
TARGET = "x86_64-unknown-linux-gnu"
SERVICE = "hia.agent.safe-core.scalar-v9-supplied-elf.x86_64.v3"
READ = {"hia_describe", "hia_read"}
BUILD = READ | {"hia_artifact", "hia_context", "hia_candidate", "hia_emit", "hia_verify"}
LIMIT = 1 << 20


class Refused(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Refused(reason)


def pairs(items):
    obj = dict(items)
    check(len(obj) == len(items), "duplicate key")
    return obj


def decode(data):
    try:
        result = json.loads(data.decode("utf-8"), object_pairs_hook=pairs,
                            parse_constant=lambda _: check(False, "nonfinite number"))
        check(isinstance(result, dict), "expected object")
        return result
    except (ValueError, RecursionError) as exc:
        raise Refused("invalid JSON object") from exc


def pin(value):
    check(type(value) is str and re.fullmatch("[a-f0-9]{64}", value), "invalid digest")
    return value


def invoke(call, tool, args):
    check(tool in READ, "not a discovery tool")
    reply = call(tool, deepcopy(args))
    check(reply["status"] == "completed" and type(reply["result"]) is dict,
          "need completed response from the same operation")
    return reply["result"]


def read(call, catalog, ref, limit=65536):
    pin(ref["sha256"])
    check(set(ref) == {"id", "uri", "sha256"} and type(ref["id"]) is str and
          ref["id"] and ref["uri"].startswith("hia://artifacts/"), "artifact reference")
    out = bytearray()
    args = dict(catalog_sha256=catalog, artifact=ref, max_bytes=limit)
    seen = set()
    for _ in range(128):
        page = invoke(call, "hia_read", args)
        check(page["artifact"] == ref, "artifact changed")
        text = page["content"]
        check(type(text) is str and len(text) <= 90000, "page too large")
        check(page["encoding"] in ("utf8", "base64"), "page encoding")
        part = text.encode() if page["encoding"] == "utf8" else b64decode(text, validate=True)
        check(0 < len(part) <= args["max_bytes"] and len(out)+len(part) <= LIMIT, "byte budget")
        out.extend(part)
        cursor = page["next_cursor"]
        if cursor is None:
            check(sha256(out).hexdigest() == ref["sha256"], "digest mismatch")
            return decode(out)
        check(type(cursor) is str and 0 < len(cursor) <= 256 and cursor not in seen, "cursor")
        seen.add(cursor)
        args["cursor"] = cursor
    raise Refused("page budget")


def discover(call, visible, *, expected_worker, expected_catalog):
    """Return a redacted decision, the exact opcode catalog and optional verify fragment.

    The caller supplies installation pins and the authenticated transport's own tool list.
    No Agent-written code, verification request or artifact is submitted here.
    """
    try:
        return _discover(call, set(visible), pin(expected_worker), pin(expected_catalog))
    except Refused:
        raise
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError) as exc:
        raise Refused("malformed discovery response") from exc


def _discover(call, visible, worker, catalog):
    check(READ <= visible, "missing discovery tools")
    first = invoke(call, "hia_describe", {"section": "manifest"})
    check(first["catalog_sha256"] == catalog and first["next_cursor"] is None, "catalog changed")
    manifest = read(call, catalog, first["manifest"], 16384)
    install = manifest["installation"]
    check(manifest["schema"] == "hepta.hia.agent.manifest.v1" and
          install["worker_sha256"] == worker and install["catalog_sha256"] ==
          manifest["catalog_sha256"] == catalog, "installation changed")
    ref = manifest["resources"]["tool_catalog"]
    check(ref["sha256"] == catalog and ref in first["resources"], "tool catalog identity")
    tools = read(call, catalog, ref)["tools"]
    names = {tool["name"] for tool in tools}
    check(READ <= names and len(names) == len(tools), "tool catalog")
    available = visible & names
    caps = manifest["selected_capabilities"]
    back = caps["backend"]
    profiles = manifest["profiles"]
    check(CORE in back["core_schemas"] and back["target"] == TARGET and
          "shared" in back["output_kinds"] and back["profile"] == profiles["backend"],
          "v9 shared backend unavailable")
    explicit = invoke(call, "hia_describe", {"section": "language", "language_schema": CORE})
    for key in ("catalog_sha256", "manifest", "artifact_profiles", "backend_profiles"):
        check(explicit[key] == first[key], "changed discovery binding")
    check(explicit["next_cursor"] is None and explicit["backend_profiles"] == [profiles["backend"]]
          and explicit["artifact_profiles"] == [profiles["artifact"]], "backend binding")
    language, = explicit["language_catalogs"]
    check(language["id"] == CORE, "wrong language")
    op_ref, = [r for r in explicit["resources"] if r["sha256"] == language["sha256"]]
    opcodes = read(call, catalog, op_ref, 16384)
    check(opcodes["schema"] == "hepta.hia.opcode-catalog.v1" and opcodes["core_schema"] == CORE
          and type(opcodes["instructions"]) is list and opcodes["instructions"], "opcode catalog")
    proofs, refs = caps["proof"], manifest["profile_manifests"]
    present = [PROFILE in table for table in (profiles, proofs, refs)]
    check(all(present) or not any(present), "inconsistent proof advertisement")
    fragment = None
    if all(present):
        profile, item, ref = profiles[PROFILE], proofs[PROFILE], refs[PROFILE]
        check(item["profile"] == profile and item["manifest"] == ref and
              ref["sha256"] == profile["sha256"] and profile["id"] == "hia-validation_scalar_v9-v1",
              "validation identity")
        declaration = item["declaration"]
        issued = read(call, catalog, ref)
        check(issued == dict(declaration, implementation=install, catalog_sha256=catalog)
              and issued["schema"] == "hepta.hia.agent.scalar-v9-validation-profile.v1"
              and issued["service_profile"] == SERVICE and issued["core_schema"] == CORE
              and issued["method"] == "independent_safe_core_machine_validation"
              and issued["claims"] == ["lowering_refinement"] and issued["base_program"] is None
              and issued["codegen"] == "canonical" and issued["subject_kind"] == "native_artifact"
              and issued["output_kind"] == "shared" and issued["true_explicit_export_required"] is True
              and all(issued[key] is False for key in ("execution_authority_granted",
                      "evaluation_or_adoption_accepted", "default_validation_profile_changed",
                      "producer_reemission_used")), "unexpected v9 profile")
        if BUILD <= available:
            fragment = dict(validation_profile=profile, claims=["lowering_refinement"], base_program=None)
    default, = first["language_catalogs"]
    check(default["id"] in back["core_schemas"], "unexpected default")
    report = dict(schema="hia.discovery.v9-preflight.v1", worker_sha256=worker, catalog_sha256=catalog,
                  manifest_sha256=first["manifest"]["sha256"], default_language=default["id"],
                  explicit_language=CORE, opcode_sha256=op_ref["sha256"], instructions=len(opcodes["instructions"]),
                  target=TARGET, tool_count=len(names), visible_count=len(available),
                  missing_build_tools=sorted(BUILD-available), slot_status_visible="hia_slot_status" in available,
                  profile_sha256=profiles[PROFILE]["sha256"] if all(present) else None,
                  outcome="explicit_static_review_available" if fragment else
                  ("missing_build_tools" if all(present) else "missing_v9_validation_profile"),
                  proof_performed=False, execution_authority=False, release_authority=False)
    return report, opcodes, fragment
