"""Bind the complete retained compiler embedding and its sidecar import.

The prior toolchain/source-builder authors and historical receipts are unchanged.
The new compiler is already the admitted leaf; this explicit successor propagates
its actual bytes through the original native code/sidecar construction. Only 12
digest/extent literals change. Every capture, native call, comparison, publication
and original budget remains present. This author is outside release execution.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_source_builder_binding as prior

PROFILE_PATH = "docs/HIA_NATIVE_GENERATION_COMPOSITE_BINDING_V1.json"
PROFILE_SHA256 = "588df388598bd732b4696583bf98342c3860c86d278bcc355091df4a49c108a8"
STAGES = ("generation_sidecar", "generation_root")
ROLE_HANDLES = {
    "generation_sidecar": {"code_packet": 687, "code_image": 692,
        "sidecar_packet": 831, "sidecar_object": 836, "sidecar_image": 841},
    "generation_root": {"sidecar_import": 310},
}
LEGACY_FILES = {
    "tools/hia_native_source_builder_binding.py": {"bytes": 10373,
        "sha256": "42bf61c147b044e69973da7d3127220f738e9d10668cf8f2e14402f1f22ef3ec"},
    "tests/test_hia_native_source_builder_binding.py": {"bytes": 10872,
        "sha256": "8dae427a7d11856a72c0e91640ae1e9f98a7288225ce87a0a737490c9085783c"},
    "tools/hia_native_toolchain_binding.py": {"bytes": 14359,
        "sha256": "06dda1c502257a6728d8fb56a9fcc3ed48c0f85e8eafebe2b18220616593af76"},
    "tests/test_hia_native_toolchain_binding.py": {"bytes": 5017,
        "sha256": "069bf8840c439a78d997e2921ff061575e6d0cdeab47b9a15897c9d70d817f3f"},
    "docs/HIA_NATIVE_SOURCE_BUILDER_BINDING_V1.json": {"bytes": 8204,
        "sha256": "2f78dab029bda3f6971ac53613a4545af1a9c907f08fd20d3b53e188c57c746f"},
    "docs/HIA_NATIVE_TOOLCHAIN_BINDING_V3.json": {"bytes": 51231,
        "sha256": "1f55d9d4430905c210cdcb88f9606d237f5ace826b710157e57c11f663b1229d"},
    "docs/HIA_NATIVE_GENERATION_CANONICAL_SIDECAR_RELEASE_BUILD.json": {"bytes": 252158,
        "sha256": "cad8a06f55d68600f37eb544923f104b317bbb5832ca2167a3ca5a6dfde3b33b"},
    "docs/HIA_NATIVE_GENERATION_ROOT_RELEASE_BUILD.json": {"bytes": 127611,
        "sha256": "d5810cb3f51e4849a798df2d898a073b0a7717b9c7c16cc93c34064c7c837fe8"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def load_profile(root=ROOT):
    root = Path(root)
    for relative, expected in LEGACY_FILES.items():
        require(pin((root / relative).read_bytes()) == expected,
                "complete prior author, control or historical declaration changed: " + relative)
    prior.load_profile(root)
    raw = (root / PROFILE_PATH).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256,
            "unreviewed complete generation composite profile")
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.native-generation-composite-binding.v1"
            and tuple(value["stages"]) == STAGES and set(value["graphs"]) == set(STAGES)
            and value["legacy_files"] == LEGACY_FILES
            and value["whole_release_qualified"] is False
            and value["original_business_sources_changed"] is False
            and value["native_protocol_changed"] is False and value["budgets_changed"] is False,
            "composite profile domain differs")
    require(value["toolchain"]["source_builder"] == prior.CURRENT
            and value["toolchain"]["selfhost_flat"] == {
                "bytes": 645560,
                "sha256": "0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2"},
            "actual compiler/source-builder pair differs")
    sidecar = value["graphs"]["generation_sidecar"]["subjects"]["sidecar_image"]
    imported = value["graphs"]["generation_root"]["subjects"]["sidecar_import"]
    require(all(sidecar[field] == imported[field] for field in ("previous", "current")),
            "complete sidecar publication/import transition differs")
    require(sum(len(row["edits"]) for row in value["graphs"].values()) == 12
            and sum(row["comparison_sites"] for row in value["graphs"].values()) == 17,
            "complete composite literal/comparison inventory differs")
    return value


def rewrite(raw, stage, record, *, inverse=False):
    """Apply only the typed comparison literals of the complete fixed relation.

    Complete input/output graph authentication is additionally enforced by
    bind_graph/inverse_graph. This helper rejects extra consumers and role
    confusion even when exercised on deliberately altered negative fixtures.
    """
    require(type(raw) is bytes and stage in STAGES and type(inverse) is bool,
            "registered immutable composite graph required")
    published, nodes = prior.prior.parse_graph(raw)
    require(prior.prior.encode_graph(published, nodes) == raw,
            "noncanonical composite graph")
    require(len(nodes) == record["nodes"] and published == record["published"],
            "original composite node/publication inventory differs")
    definitions, users = {}, {}
    for i, (op, handle, args, payload) in enumerate(nodes):
        if handle:
            require(handle not in definitions, "duplicate composite handle")
            definitions[handle] = (i, op, args, payload)
        for reference in prior._operands(op, args):
            if reference:
                require(reference in definitions and definitions[reference][0] < i,
                        "undefined or forward composite handle")
                users.setdefault(reference, []).append(i)
    subjects = record["subjects"]
    require(set(subjects) == set(ROLE_HANDLES[stage]), "complete composite subject inventory differs")
    for role, subject in subjects.items():
        handle = subject["handle"]
        require(handle == ROLE_HANDLES[stage][role]
                and definitions.get(handle) == (subject["producer_node"], subject["operation"],
                    tuple(subject["args"]), bytes.fromhex(subject["payload_hex"])),
                "composite subject producer or role differs")
        require(set(subject["previous"]) == {"bytes", "sha256"}
                and set(subject["current"]) == {"bytes", "sha256"},
                "complete composite subject identities required")
    result, changed, seen, count = list(nodes), set(), set(), 0
    for edit in record["edits"]:
        index, handle, role, field = edit["node"], edit["handle"], edit["role"], edit["field"]
        require(role in subjects and field in ("sha256", "bytes")
                and (role, field) not in seen and index not in changed,
                "missing, duplicate or unknown composite literal role")
        subject = subjects[role]
        require(edit["subject"] == subject["handle"], "composite literal selects a different subject")
        before = subject["previous"][field]
        after = subject["current"][field]
        old = bytes.fromhex(before) if field == "sha256" else struct.pack("<Q", before)
        new = bytes.fromhex(after) if field == "sha256" else struct.pack("<Q", after)
        require(old != new and len(old) == len(new)
                and edit["before_hex"] == old.hex() and edit["after_hex"] == new.hex(),
                "composite literal does not bind the complete actual transition")
        current, replacement = (new, old) if inverse else (old, new)
        require(definitions.get(handle) == (index, 12, (), current),
                "composite identity literal differs")
        consumers = users.get(handle, [])
        require(consumers and consumers == edit["consumers"],
                "composite identity has a missing, extra or non-comparison consumer")
        for consumer in consumers:
            op, identity, args, payload = nodes[consumer]
            require(identity == 0 and index < consumer, "original comparison order differs")
            if op == 8:
                require(payload == b"" and len(args) == 2 and args.count(handle) == 1,
                        "original composite byte comparison required")
                other = args[1 - args.index(handle)]
                definition = definitions.get(other)
                require(definition is not None and definition[1:] == (
                    13 if field == "sha256" else 17, (subject["handle"],), b""),
                    "composite digest/extent comparison selects another role")
                require(definition[0] < consumer, "original comparison view order differs")
            elif op == 7:
                require(role == "sidecar_image" and field == "sha256"
                        and args == (subject["handle"], handle)
                        and payload == b"hia-generation-sidecar-component.so",
                        "only the original sidecar publication may consume its digest")
            else:
                raise ValueError("composite identity literal has a non-comparison consumer")
        result[index] = (12, handle, (), replacement)
        changed.add(index)
        seen.add((role, field))
        count += len(consumers)
    require(seen == {(role, field) for role in subjects for field in ("sha256", "bytes")}
            and count == record["comparison_sites"],
            "complete transitive composite comparison inventory differs")
    encoded = prior.prior.encode_graph(published, result)
    require(len(encoded) == len(raw), "composite binding changed original byte budget")
    for i, (before, after) in enumerate(zip(nodes, result, strict=True)):
        require(before[:3] == after[:3] and (i in changed or before == after),
                "composite binding changed an execution, source or comparison node")
    return encoded


def _record(stage, root):
    require(type(stage) is str and stage in STAGES, "unregistered composite release stage")
    return load_profile(root)["graphs"][stage]


def bind_graph(raw, stage, *, root=ROOT):
    record = _record(stage, root)
    require(type(raw) is bytes, "complete immutable composite graph required")
    if pin(raw) == record["current"]:
        inverse_graph(raw, stage, root=root)
        return raw
    require(pin(raw) == record["previous"], "complete predecessor composite graph differs")
    require(prior.bind_graph(raw, stage, root=root) == raw,
            "predecessor is not the complete original source-builder graph")
    current = rewrite(raw, stage, record)
    require(pin(current) == record["current"]
            and rewrite(current, stage, record, inverse=True) == raw,
            "complete current composite graph or inverse differs")
    return current


def inverse_graph(raw, stage, *, root=ROOT):
    record = _record(stage, root)
    require(type(raw) is bytes and pin(raw) == record["current"],
            "complete current composite graph differs")
    previous = rewrite(raw, stage, record, inverse=True)
    require(pin(previous) == record["previous"] and rewrite(previous, stage, record) == raw,
            "complete original composite graph or forward replay differs")
    require(prior.bind_graph(previous, stage, root=root) == previous,
            "inverse is not the exact original source-builder domain")
    return previous


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    profile = load_profile(root)
    prepared = []
    for stage in prior.STAGES:
        path = root / prior.prior.BOOT / ("release_stage_" + stage + ".hiastd")
        before = path.read_bytes()
        legacy = before
        if stage in STAGES and pin(before) == profile["graphs"][stage]["current"]:
            legacy = inverse_graph(before, stage, root=root)
        selected = prior.bind_graph(legacy, stage, root=root)
        after = bind_graph(selected, stage, root=root) if stage in STAGES else selected
        prepared.append((path, before, after))
    require(write or all(before == after for _, before, after in prepared),
            "retained graphs require explicit generation composite binding")
    if write:
        for path, before, _ in prepared:
            require(path.read_bytes() == before, "composite input changed before publication")
        for path, before, after in prepared:
            if before != after:
                path.write_bytes(after)
    return {"schema": "hepta.hia.generation-composite-binding-preparation.v1",
        "source_builder_graphs": len(prepared), "composite_graphs": len(STAGES),
        "composite_edited_literals": 12, "comparison_sites": 17,
        "profile_sha256": PROFILE_SHA256, "all_current": True,
        "native_execution_claimed": False, "whole_release_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == "__main__":
    main()
