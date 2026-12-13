"""Author selected-producer Discovery without widening the default protocol.

The selected capsule carries the producer's exact backend identity preimage.
This owner reads that captured data through a separate closed packet; the
ordinary seven-field Discovery protocol and its existing callers are unchanged.
The current selected publication is canonical object Emit. Shared delivery,
execution and selected reemission proofs remain separate qualification gates.
"""
from __future__ import annotations

from pathlib import Path
import re
import types

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_agent_discovery as normal
from tools import generate_hia_discovery_bootstrap_plan as plan
from tools import generate_hia_discovery_bootstrap_assemble as assemble
from tools import generate_hia_worker_bootstrap_flow as flow
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_worker_inspection_effect import function

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP_MAGIC = b"HIADBQ02"
PROFILE_MAGIC = b"HIADISQ2"
PREIMAGE_HEAD = b'{"producer":'
PREIMAGE_TAIL = b',"worker_source_sha256":"'
SOURCES = {
    "discovery": "examples/hia_bootstrap/worker_compiler_discovery.hepta",
    "plan": "examples/hia_bootstrap/worker_compiler_discovery_plan.hepta",
    "assemble": "examples/hia_bootstrap/worker_compiler_discovery_assemble.hepta",
    "bootstrap": "examples/hia_bootstrap/worker_compiler_bootstrap_flow.hepta",
}


def substitute(source, old, new, *, count=1):
    if source.count(old) != count:
        raise ValueError("selected Discovery source changed: " + old[:100])
    return source.replace(old, new)


def cloned(function, **overrides):
    """Use a private author namespace; never mutate a shared source author."""
    return types.FunctionType(function.__code__, {**function.__globals__, **overrides},
                              function.__name__, function.__defaults__, function.__closure__)()


def profile_documents(identity, catalog, roots_count, roots_sha, producer):
    documents = normal._profile_documents(identity, catalog, roots_count, roots_sha)
    common = {"implementation": identity, "catalog_sha256": catalog}
    documents["compiler"].update(backend="hia-selfhost", producer=producer)
    documents["backend"] = {
        **common, "schema": "hepta.hia.agent.backend-profile.v1",
        "profile": "hepta.hia.program.selfhost-elf-linux-x86_64.v1",
        "target": "x86_64-unknown-linux-gnu", "producer": producer,
        "core_schemas": ["hepta.hia.program.v8"], "structured_inputs": False,
        "output_kinds": ["object"], "codegen_kinds": ["canonical"],
        "external_abi": "0..16 non-unit scalar parameters; zero or one scalar/unit result",
        "max_exports": 128, "runtime_imports": ["calloc", "free"],
        "foreign_buffer_exports": False, "machine_plans": False,
        "object_emission_external_tool": True,
        "object_emission_tool": "operator-pinned HIA selfhost compiler",
        "external_assembler_used": False, "shared_linker": None,
        "hosted_admission_and_publication": False,
        "native_admission_and_publication": True, "self_hosted": True,
        "whole_native_delivery_qualified": False, "whole_worker_self_hosted": False,
        "universal_backend_refinement_proved": False,
        "evaluate_supported": False, "adopt_supported": False,
    }
    documents["lowering"].update(
        rules="explicit operator-pinned bounded selfhost compiler; canonical object only",
        producer=producer, inspection="unsupported")
    documents["plan"].update(supported_schemas=[], choices="unsupported by the selected selfhost producer")
    documents["validation"]["machine_plan_refinement"] = "unsupported by the selected selfhost producer"
    documents["validation"]["encoding_check"] = (
        "unsupported for selected objects until the separate native reemission owner is qualified")
    documents["validation"]["independent_native_refinement"].update(
        available=False, reason="the selected producer emits objects; this proof profile requires shared images")
    return documents


def manifest_document(identity, catalog, profiles, artifacts, resources):
    result = normal._manifest_document(identity, catalog, profiles, artifacts, resources)
    result["cold_start"] = [
        "read tool_catalog for complete inputSchema/outputSchema; its exact bytes hash to catalog_sha256",
        "read backend and lowering profiles and their exact selected producer identity",
        "read assembly_grammar/core_language and the primitive v8 opcode catalog",
        "retain workload, objective and cost-policy JSON as artifacts",
        "freeze context using discovered profiles",
        "import an explicit primitive v8 Core candidate with scalar exports",
        "emit a canonical object through the selected immutable HIA compiler",
        "retain the exact object and producer-bound build receipt",
        "shared delivery, execution, adoption and selected reemission proofs are unavailable in this profile",
    ]
    return result


def profile_templates():
    identity = {"__hia_profile_identity__": True}
    catalog, roots = "c" * 64, "d" * 64
    root_count = (1 << 64) - 1
    profiles = {"__hia_profile_refs__": True}
    artifacts = {"__hia_profile_manifests__": True}
    resources = {"__hia_resource_refs__": True}
    producer = {"__hia_selected_producer__": True}
    fields = (normal.wire(identity), catalog.encode(), normal.wire(root_count), roots.encode(),
              normal.wire(profiles), normal.wire(artifacts), normal.wire(resources), normal.wire(producer))
    sentinel = {field: bytes((0, marker)) for marker, field in enumerate(fields, 1)}
    expected = {"compiler": (1, 2, 8), "target": (), "backend": (1, 2, 8), "artifact": (3, 4),
                "validation": (1, 2), "lowering": (1, 2, 8), "plan": (1, 2),
                "manifest": (1, 2, 5, 6, 7), "macro_policy": (1, 1)}
    documents = profile_documents(identity, catalog, root_count, roots, producer)
    if tuple(documents) != normal.PROFILE_NAMES:
        raise ValueError("ordinary profile inventory changed")
    documents["manifest"] = manifest_document(identity, catalog, profiles, artifacts, resources)
    documents["macro_policy"] = normal.macro_policy_guidance(identity)
    pattern = re.compile(b"|".join(re.escape(key) for key in sentinel))
    for name, document_value in documents.items():
        raw = normal.wire(document_value)
        if tuple(sorted(sentinel[key][1] for key in pattern.findall(raw))) != expected[name]:
            raise ValueError("selected profile sentinel changed: " + name)
        yield (pattern.sub(lambda match: sentinel[match[0]], raw),)
    # These are request-shape examples. Actual admitted proof support is given
    # by the selected validation/backend documents, not by an example request.
    yield normal.verification_template()


class SelectedResources:
    @staticmethod
    def _reference_resource_documents():
        values = normal.HIAAgentService._reference_resource_documents()
        values["examples"] = normal.HIAAgentService._examples("hepta.hia.program.v8")
        return values


def discovery_program():
    profile = function(normal.ENTRY, "render_profile")
    profile = re.sub(r"\b72\b", "80", profile).replace("marker > 7", "marker > 8")
    entry = substitute(normal.ENTRY, function(normal.ENTRY, "render_profile"), profile)
    return cloned(normal.source_program, ENTRY=entry, PROFILE_MAGIC=int.from_bytes(PROFILE_MAGIC, "little"),
                  profile_templates=profile_templates, HIAAgentService=SelectedResources)


PREIMAGE = r'''
def producer_shape(s:readbuf, at:u64, size:u64) -> u64:
    if size < PREIMAGE_OVERHEAD + 2 or size > 3072 or at > length(s) or size > length(s) - at:
        return 0
    count = size - PREIMAGE_OVERHEAD
    if selected_head(s, at) == False or selected_tail(s, at + HEAD_BYTES + count) == False:
        return 0
    if byte(s, at + HEAD_BYTES) != 123 or byte(s, at + HEAD_BYTES + count - 1) != 125:
        return 0
    worker = at + HEAD_BYTES + count + TAIL_BYTES
    if hex_pin(s, worker) == False or byte(s, worker + 64) != 34 or byte(s, worker + 65) != 125:
        return 0
    return count
'''


def preimage_helpers():
    body = PREIMAGE
    for name, value in {"PREIMAGE_OVERHEAD": len(PREIMAGE_HEAD) + len(PREIMAGE_TAIL) + 66,
                        "HEAD_BYTES": len(PREIMAGE_HEAD), "TAIL_BYTES": len(PREIMAGE_TAIL)}.items():
        body = body.replace(name, str(value))
    for name, raw in (("selected_head", PREIMAGE_HEAD), ("selected_tail", PREIMAGE_TAIL)):
        body += f"\ndef {name}(s:readbuf, at:u64) -> bool:\n    return "
        body += " and ".join(f"byte(s, at + {i}) == {c}" for i, c in enumerate(raw)) + "\n"
    return body


def plan_program():
    body = substitute(plan.POLICY,
        "    if word(s, 32) != 0 or word(s, 40) != 0 or length(s) != 176 + identities + digits:",
        "    extra = word(s, 32)\n"
        "    if word(s, 40) != 0 or length(s) != 176 + identities + digits + extra or length(s) > 4274:")
    body = substitute(body, "    put(o, 0, PLAN)",
        "    if producer_shape(s, 176 + identities + digits, extra) == 0:\n"
        "        return 4294967293\n    put(o, 0, PLAN)")
    old = function(body, "profile_packet")
    new = old.replace("index < 104", "index < 112").replace("176, 104, identities", "176, 112, identities")
    new = substitute(new, "    put(o, 24, out - 32)",
        "    extra = word(s, 32)\n"
        "    producer = producer_shape(s, 176 + identities + digits, extra)\n"
        "    put(o, 104, producer)\n"
        f"    out = copy(s, o, 176 + identities + digits + {len(PREIMAGE_HEAD)}, out, producer)\n"
        "    put(o, 24, out - 32)")
    body = substitute(body, old, new)
    result = cloned(plan.source_program, POLICY=body)
    result = substitute(result, str(int.from_bytes(b"HIADBQ01", "little")), str(int.from_bytes(BOOTSTRAP_MAGIC, "little")))
    result = substitute(result, str(int.from_bytes(b"HIADISPF", "little")), str(int.from_bytes(PROFILE_MAGIC, "little")))
    return result + preimage_helpers()


def assemble_program():
    body = assemble.POLICY
    for name, old, new in (
        ("manifest_packet", "    out = copy_value(s, o, 88, 72, identities)", "    put(o, 72, 0)\n    out = copy_value(s, o, 88, 80, identities)"),
        ("verification_packet", "    out = append_ref(s, o, w, 72, CATALOG_SLOT)", "    put(o, 72, 0)\n    out = append_ref(s, o, w, 80, CATALOG_SLOT)"),
    ):
        original = function(body, name)
        body = substitute(body, original, substitute(original, old, new))
    result = cloned(assemble.source_program, POLICY=body)
    return substitute(result, str(int.from_bytes(b"HIADISPF", "little")), str(int.from_bytes(PROFILE_MAGIC, "little")), count=2)


def bootstrap_program():
    body = substitute(flow.POLICY,
        "                or get(w, CONFIG_BYTES) != 176 + identities + digits\n"
        "                or input_word(s, 96) != 0 or input_word(s, 104) != 0):",
        "                or get(w, CONFIG_BYTES) != 176 + identities + digits + input_word(s, 96)\n"
        "                or input_word(s, 96) < 2 or input_word(s, 96) > 3072 or input_word(s, 104) != 0):")
    result = cloned(flow.program, POLICY=body)
    return substitute(result, str(int.from_bytes(b"HIADBQ01", "little")), str(int.from_bytes(BOOTSTRAP_MAGIC, "little")), count=2)


PROGRAMS = {"discovery": discovery_program, "plan": plan_program,
            "assemble": assemble_program, "bootstrap": bootstrap_program}


def render(kind):
    return render_assembly(document(PROGRAMS[kind](), Path(SOURCES[kind]).stem))


if __name__ == "__main__":
    for kind, path in SOURCES.items():
        (ROOT / path).write_text(render(kind), encoding="utf-8")
