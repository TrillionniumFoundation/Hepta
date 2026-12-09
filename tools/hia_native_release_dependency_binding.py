"""Admit the complete release dependency successor without executing code.

This development binding retains every original graph operation, argument,
publication and comparison. The fixed record describes actual native
construction of both the complete historical graphs and the selected current
graphs. It is component evidence; it grants no cold, installation or whole
language qualification. The previous u64 binding and its receipts stay intact.
"""
from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import hia_borrowed_u64_release_binding as retained
from tools import hia_native_toolchain_binding as graph
from tools.hia_native_worker_source_authority import _capture_source_bytes

PROFILE_PATH = "docs/HIA_NATIVE_RELEASE_DEPENDENCY_BINDING_V1.json"
PROFILE_SHA256 = "cdacc095f1ffcdcc736c5aaf286b4872954f159d14bc6eeea2a5287da40ae504"
RETAINED_SOURCE_PATH = "tools/hia_borrowed_u64_release_binding.py"
RETAINED_SOURCE = {"bytes": 12732,
                   "sha256": "61694eff32b8e4883c5cd194997a126e0721ed1607fd6be05234b6bf6b7afecc"}
BOOT = graph.BOOT
STAGES = retained.STAGES
SELFHOST = BOOT + "selfhost.hepta"
CHANGED_SOURCES = frozenset((
    SELFHOST,
    BOOT + "ndu_rank_native_owner_error.hepta",
    BOOT + "ndu_rank_native_owner_error_packer.hepta",
    BOOT + "background_optimizer_bridge_paths.hepta",
    BOOT + "background_optimizer_bridge_paths_packer.hepta",
))
FALSE_CLAIMS = (
    "full_hiastd_owner_execution", "whole_release_qualified",
    "native_installation_qualified", "whole_current_cold_qualified",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def read_input(path, expected=None, *, maximum=1 << 20):
    """Use the existing bounded descriptor reader for every new source input."""
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid == os.getuid() and 0 < before.st_size <= maximum,
            "dependency input is not one bounded owned regular file")
    if expected is not None:
        require(before.st_size == expected["bytes"], "dependency input extent differs")
    raw = _capture_source_bytes(path, before=before, follow_symlinks=False)
    require(expected is None or pin(raw) == expected, "complete dependency input differs")
    return raw


def operands(operation, args):
    if operation in (1, 11, 12):
        return ()
    if operation in (2, 3, 4, 13, 15, 17):
        return args[:1]
    if operation == 6:
        require(len(args) == 3, "native invocation arity differs")
        return args[0], args[2]
    if operation in (7, 8, 16):
        return tuple(arg for arg in args if arg)
    raise ValueError("operation outside the complete original fourteen-graph domain")


@dataclass(frozen=True)
class Role:
    name: tuple
    sources: frozenset = frozenset()
    kind: str = "bytes"
    names: tuple = ()
    kit_body_bytes: int = 0


def graph_roles(raw, imported_sources, toolchain):
    """Independently recover typed uses and source dependency sets, without code."""
    publications, nodes = graph.parse_graph(raw)
    require(graph.encode_graph(publications, nodes) == raw, "noncanonical complete graph")
    definitions = {handle: (index, operation, args, payload)
                   for index, (operation, handle, args, payload) in enumerate(nodes) if handle}
    require(len(definitions) == sum(bool(row[1]) for row in nodes), "duplicate graph handle")
    users, roles, published = {}, {}, {}
    for index, (operation, handle, args, payload) in enumerate(nodes):
        for ref in operands(operation, args):
            require(ref in definitions and definitions[ref][0] < index,
                    "undefined or forward original graph operand")
            users.setdefault(ref, []).append(index)
        value = None
        if operation == 1:
            require(len(args) == 1, "source capture arity differs")
            names = tuple(graph._capture_names(payload))
            require(names and len({alias for alias, _ in names}) == len(names),
                    "source capture aliases differ")
            value = Role(("capture", names),
                         frozenset(path for _, path in names if path in CHANGED_SOURCES),
                         "capture", names)
        elif operation in (2, 3):
            require(len(args) == 1 and not payload, "native source operation differs")
            source = roles[args[0]]
            require(source.kind == "capture", "native source operation lacks exact capture")
            if operation == 2:
                value = Role(("compiled", source.name), source.sources, "compiled", source.names)
            else:
                expected = (("source_build_policy.hepta", BOOT + "source_native_filter_pack.hepta"),
                            ("selfhost.hepta", SELFHOST))
                require(source.names[:2] == expected and len(source.names) == 3,
                        "native kit source roles differ")
                packer = source.names[2]
                kinds = {
                    ("source_build_packer.hepta", BOOT + "native_filter_packer.hepta"): "small",
                    ("source_build_packer.hepta", BOOT + "native_controller_filter_packer.hepta"): "wide",
                }
                require(packer in kinds, "unregistered original native kit")
                size = toolchain[kinds[packer] + "_body"]["bytes"]
                value = Role(("kit", source.names), source.sources, "kit", source.names, size)
        elif operation == 4:
            require(len(args) == 3 and not payload and args[2] in (0, 1),
                    "captured source/image projection differs")
            parent = roles[args[0]]
            require(parent.kind in ("capture", "compiled", "kit")
                    and args[1] < len(parent.names), "source/image projection escaped")
            require(not args[2] or parent.kind in ("compiled", "kit"),
                    "uncompiled source used as an image")
            _, path = parent.names[args[1]]
            value = Role(("flat" if args[2] else "source", path),
                         frozenset((path,)) if path in CHANGED_SOURCES else frozenset())
        elif operation == 6:
            require(len(args) == 3 and args[1] in (0, 1, 2, 3, 4) and not payload,
                    "native call mode or operands differ")
            executable, wire = roles[args[0]], roles[args[2]]
            value = Role(("native_result", index, executable.name), executable.sources | wire.sources)
        elif operation == 7:
            require(handle == 0 and len(args) == 2 and payload, "publication shape differs")
            name = payload.decode("ascii")
            require(name not in published, "duplicate original publication")
            published[name] = roles[args[0]].sources
        elif operation == 8:
            require(handle == 0 and len(args) == 2 and not payload,
                    "original comparison shape differs")
        elif operation == 11:
            require(not args, "import gained operands")
            name = payload.decode("ascii")
            value = Role(("import", name), imported_sources.get(name, frozenset()))
        elif operation == 12:
            require(not args, "literal gained operands")
            value = Role(("literal", index))
        elif operation in (13, 17):
            require(len(args) == 1 and not payload, "identity view shape differs")
            source = roles[args[0]]
            value = Role(("digest" if operation == 13 else "length", source.name), source.sources)
        elif operation == 15:
            require(len(args) == 3 and not payload, "slice shape differs")
            source = roles[args[0]]
            start, amount = args[1:]
            name = ("slice", source.name, start, amount)
            if source.kind == "kit":
                if (start, amount) == (0, source.kit_body_bytes):
                    name = ("kit_body", source.name)
                elif (start, amount) == (source.kit_body_bytes, 64):
                    name = ("kit_footer", source.name)
                else:
                    raise ValueError("original native kit slice differs")
            value = Role(name, source.sources)
        elif operation == 16:
            require(args and not payload, "concatenation shape differs")
            value = Role(("concat", index), frozenset().union(*(roles[a].sources for a in args)))
        else:
            raise ValueError("unregistered release operation")
        if handle:
            require(value is not None and handle not in roles, "invalid original value definition")
            roles[handle] = value
    require(len(published) == publications, "complete publication inventory differs")
    return nodes, definitions, users, roles, published


def rewrite(raw, stage, *, profile, reverse=False):
    """Apply only fixed, independently typed identity literals to a complete graph."""
    require(stage in STAGES, "unregistered complete release graph")
    record = profile["graphs"][stage]
    require(pin(raw) == record["after" if reverse else "before"],
            "complete dependency binding endpoint differs")
    previous = profile["retained_profile"]
    imports = profile["publication_dependencies"][stage]
    imported_sources = {name: frozenset(paths) for name, paths in imports.items()}
    nodes, definitions, users, roles, _ = graph_roles(raw, imported_sources,
                                                    previous["current_toolchain"])
    result = list(nodes)
    require(len(nodes) == record["nodes"] and sum(row[0] == 8 for row in nodes) == record["guards"],
            "complete original operation or guard count differs")
    edited = set()
    for edit in record["edits"]:
        require(set(edit) == {"node", "operation", "handle", "args", "field", "before_hex",
                             "after_hex", "view_nodes", "comparison_nodes", "roles",
                             "source_dependencies"}, "dependency edit shape differs")
        index, handle = edit["node"], edit["handle"]
        require(type(index) is int and 0 <= index < len(nodes) and index not in edited,
                "duplicate or escaped identity edit")
        edited.add(index)
        operation, actual_handle, args, payload = nodes[index]
        require((operation, actual_handle, args) == (12, handle, ())
                and edit["operation"] == 12 and edit["args"] == [],
                "dependency edit is not an original literal")
        field = edit["field"]
        require(field in ("sha256", "bytes"), "unregistered identity field")
        old, new = (bytes.fromhex(edit[key]) for key in ("before_hex", "after_hex"))
        require(old != new and len(old) == len(new) == (32 if field == "sha256" else 8)
                and payload == (new if reverse else old), "identity literal bytes differ")
        views, comparisons, names, dependencies = set(), set(), set(), set()
        for use in users.get(handle, ()):
            use_op, use_handle, pair, use_payload = nodes[use]
            if use_op == 7:
                require(field == "sha256" and pair[1] == handle,
                        "identity literal used as publication content")
                continue
            require(use_op == 8 and use_handle == 0 and not use_payload
                    and len(pair) == 2 and pair.count(handle) == 1,
                    "identity literal used as program data")
            other = pair[1 - pair.index(handle)]
            view_index, view_op, view_args, view_payload = definitions[other]
            require(view_op == (13 if field == "sha256" else 17)
                    and len(view_args) == 1 and not view_payload,
                    "identity comparison lost its typed view")
            actual = roles[view_args[0]]
            require(actual.sources and actual.sources <= CHANGED_SOURCES,
                    "identity edit escaped the reviewed source dependency closure")
            views.add(view_index)
            comparisons.add(use)
            names.add(json.dumps(actual.name, separators=(",", ":")))
            dependencies.update(actual.sources)
        require(comparisons and sorted(views) == edit["view_nodes"]
                and sorted(comparisons) == edit["comparison_nodes"]
                and sorted(names) == edit["roles"]
                and sorted(dependencies) == edit["source_dependencies"],
                "complete identity use, role or dependency inventory differs")
        result[index] = operation, handle, args, old if reverse else new
    publications, _ = graph.parse_graph(raw)
    encoded = graph.encode_graph(publications, result)
    require(len(encoded) == len(raw) and len(result) == len(nodes)
            and all(a[:3] == b[:3] and (i in edited or a == b)
                    for i, (a, b) in enumerate(zip(nodes, result, strict=True))),
            "dependency binding changed original execution or an unrelated assertion")
    require(pin(encoded) == record["before" if reverse else "after"],
            "complete dependency successor or inverse differs")
    return encoded


def read_record(root, row, *, read=None):
    compressed = (read(row["path"], expected=row["compressed"]) if read is not None
                  else read_input(root / row["path"], row["compressed"]))
    expected = row["uncompressed"]
    require(type(expected["bytes"]) is int and 0 < expected["bytes"] <= 8 << 20,
            "construction record extent exceeds its explicit budget")
    with gzip.GzipFile(fileobj=io.BytesIO(compressed), mode="rb") as stream:
        raw = stream.read(expected["bytes"] + 1)
    require(pin(raw) == expected, "complete native construction record differs")
    return json.loads(raw)


def _retained_from_capture(root, captured, author_raw):
    """Run every original loader guard against already captured immutable bytes.

    The four complete original function ASTs are unchanged. Their Path
    capability can address only the captured inputs, and never reopens a
    physical path. The caller separately rechecks those physical inputs with
    the bounded descriptor reader after the original guards return.
    """
    require(pin(author_raw) == RETAINED_SOURCE, "complete original u64 loader source differs")
    require(type(captured) is dict and captured
            and all(type(name) is str and type(raw) is bytes for name, raw in captured.items()),
            "immutable original loader capture required")
    captured = dict(captured)
    accessed = set()

    class CapturedPath:
        __slots__ = ("name",)

        def __init__(self, value):
            if isinstance(value, CapturedPath):
                self.name = value.name
            else:
                require(value == root, "original loader escaped its captured root")
                self.name = None

        def __truediv__(self, name):
            require(self.name is None and type(name) is str and name in captured,
                    "original loader requested an uncaptured input")
            result = object.__new__(CapturedPath)
            result.name = name
            return result

        def read_bytes(self):
            require(self.name in captured, "original loader requested its root as bytes")
            accessed.add(self.name)
            return captured[self.name]

    parsed = ast.parse(author_raw)
    names = ("require", "pin", "legacy_endpoints", "load_profile")
    functions = [node for node in parsed.body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
    require(tuple(node.name for node in functions) == names,
            "complete original loader function inventory differs")
    scope = {"Path": CapturedPath, "ROOT": root, "PROFILE_PATH": retained.PROFILE_PATH,
             "PROFILE_SHA256": retained.PROFILE_SHA256, "STAGES": STAGES,
             "sha256": sha256, "json": json, "toolchain": graph}
    exec(compile(ast.Module(body=functions, type_ignores=[]),
                 "<complete-original-u64-loader-captured-inputs>", "exec"), scope)
    profile = scope["load_profile"](root)
    require(accessed == set(captured), "complete original loader input inventory differs")
    return profile


def load_profile(root=ROOT, *, read=None):
    root = Path(root)
    reader = read if read is not None else lambda name, **kwargs: read_input(root / name, **kwargs)
    raw = reader(PROFILE_PATH)
    require(sha256(raw).hexdigest() == PROFILE_SHA256, "unreviewed complete dependency binding")
    profile = json.loads(raw)
    require(profile["schema"] == "hepta.hia.native-release-dependency-binding.v1"
            and profile["stages"] == list(STAGES) and set(profile["graphs"]) == set(STAGES)
            and profile["component_construction_passed"] is True
            and all(profile[key] is False for key in FALSE_CLAIMS),
            "dependency binding scope differs")
    declared_previous = profile["retained_profile"]
    original_raw = reader(retained.PROFILE_PATH)
    require(sha256(original_raw).hexdigest() == retained.PROFILE_SHA256,
            "original u64 profile bytes differ")
    captured = {retained.PROFILE_PATH: original_raw}
    for group in ("retained_profiles", "retained_authors", "current_sources"):
        for name, expected in declared_previous[group].items():
            raw = reader(name, expected=expected)
            require(name not in captured or captured[name] == raw,
                    "original loader input changed during capture")
            captured[name] = raw
    record = declared_previous["construction_evidence"]
    captured[record["path"]] = reader(record["path"],
        expected={key: record[key] for key in ("bytes", "sha256")})
    author_raw = reader(RETAINED_SOURCE_PATH, expected=RETAINED_SOURCE)
    previous = _retained_from_capture(root, captured, author_raw)
    for name, raw in captured.items():
        require(reader(name, expected=pin(raw)) == raw,
                "original loader input changed after complete guard execution")
    require(reader(RETAINED_SOURCE_PATH, expected=RETAINED_SOURCE) == author_raw,
            "original loader source changed after complete guard execution")
    require(profile["retained_profile"] == previous,
            "complete original u64 authority differs")
    for name, expected in profile["source_inputs"].items():
        require(type(expected["bytes"]) is int and 0 < expected["bytes"] <= 64 << 20,
                "reviewed dependency input exceeds the original capture budget")
        reader(name, expected=expected, maximum=expected["bytes"])
    construction = read_record(root, profile["construction_evidence"], read=reader)
    require(construction["passed"] is True
            and construction["complete_two_rounds_identical"] is True
            and len(construction["calls"]) == 984
            and all(construction[key] is False for key in FALSE_CLAIMS),
            "component construction or qualification scope differs")
    derivation = read_record(root, profile["derivation_evidence"], read=reader)
    require(derivation["passed"] is True
            and derivation["complete_original_stage_inventory"] == list(STAGES)
            and all(derivation[key] is False for key in FALSE_CLAIMS)
            and derivation["relations"] == profile["graphs"],
            "complete graph native derivation differs")
    require(len(derivation["calls"]) == 1047 and len(derivation["evaluations"]) == 42
            and derivation["changed_stages"] == profile["changed_stages"]
            and profile["changed_stages"] == ["background_core", "background_rank",
                                               "generation_sidecar", "generation_root"],
            "complete native derivation inventory differs")
    for record in (construction, derivation):
        require(record["source_before"] == record["source_after"]
                and record["source_before"]["status"] == ""
                and all(call["status"] == "returned" and call["returncode"] == 0
                        and call["stderr"]["bytes"] == 0 and call["stdout_complete"] is True
                        and call["stderr_complete"] is True and call["timeout_seconds"] == 30
                        for call in record["calls"]), "native call or frozen source custody differs")
    for stage in STAGES:
        require(profile["graphs"][stage]["before"] == previous["graphs"][stage]["current"]
                and profile["graphs"][stage]["historical_full_graph"]
                == previous["graphs"][stage]["previous"],
                "dependency inverse leaves the complete original lineage")
        row = profile["graphs"][stage]
        observations = [entry for entry in derivation["evaluations"] if entry["stage"] == stage]
        expected_labels = ("retained-strict", "candidate-derive", "candidate-strict")
        require(tuple(entry["label"] for entry in observations) == expected_labels,
                "complete historical/derived/strict graph sequence differs")
        expected_graphs = (row["historical_full_graph"], row["before"], row["after"])
        for entry, expected_graph in zip(observations, expected_graphs, strict=True):
            require(entry["graph"] == expected_graph and entry["nodes"] == row["nodes"]
                    and entry["guards"] == row["guards"]
                    and entry["all_unedited_comparisons_passed"] is True,
                    "original graph or guard execution inventory differs")
        require(observations[0]["proposed_identity_literals"] == 0
                and observations[1]["proposed_identity_literals"] == len(row["edits"])
                and observations[2]["proposed_identity_literals"] == 0
                and observations[1]["publications"] == observations[2]["publications"]
                and observations[1]["source_files"] == observations[2]["source_files"]
                and observations[1]["compiled_source_occurrences"]
                == observations[2]["compiled_source_occurrences"],
                "current complete native strict replay differs")
    require(sum(row["nodes"] for row in profile["graphs"].values()) == 14224
            and sum(row["guards"] for row in profile["graphs"].values()) == 4786
            and sum(len(row["edits"]) for row in profile["graphs"].values()) == 45,
            "original graph inventory or derived identity edit count differs")
    return profile


def bind_graph(raw, stage, *, profile):
    require(stage in STAGES, "unregistered complete release graph")
    record = profile["graphs"][stage]
    if pin(raw) == record["after"]:
        original = rewrite(raw, stage, profile=profile, reverse=True)
        require(retained.bind_graph(original, stage, profile=profile["retained_profile"]) == original,
                "dependency inverse failed original complete u64 admission")
        require(rewrite(original, stage, profile=profile) == raw,
                "complete dependency forward replay differs")
        return raw
    original = retained.bind_graph(raw, stage, profile=profile["retained_profile"])
    selected = rewrite(original, stage, profile=profile)
    require(rewrite(selected, stage, profile=profile, reverse=True) == original,
            "complete dependency inverse differs")
    return selected


def _publish_graph(path, before, after):
    """Publish in the preparer's exclusively owned checkout, preserving mode.

    The complete old bytes are checked before replacement and the new bytes
    afterward. Multiple graph files are not an atomic transaction; any failure
    aborts preparation and grants no qualification.
    """
    original = path.lstat()
    require(read_input(path) == before, "dependency graph changed before publication")
    descriptor, name = tempfile.mkstemp(prefix=".hia-dependency-", dir=path.parent)
    temporary = Path(name)
    owned = os.fstat(descriptor)
    try:
        stream = os.fdopen(descriptor, "wb")
        descriptor = -1
        with stream:
            stream.write(after)
            stream.flush()
            os.fsync(stream.fileno())
            os.fchmod(stream.fileno(), stat.S_IMODE(original.st_mode))
        current = path.lstat()
        fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
                  "st_size", "st_mtime_ns", "st_ctime_ns")
        require(tuple(getattr(current, key) for key in fields)
                == tuple(getattr(original, key) for key in fields)
                and read_input(path) == before, "dependency graph changed during publication")
        os.replace(temporary, path)
        require(read_input(path) == after, "published dependency graph differs")
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            current = temporary.lstat()
        except FileNotFoundError:
            current = None
        if current is not None and (current.st_dev, current.st_ino) == (owned.st_dev, owned.st_ino):
            temporary.unlink()


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    profile = load_profile(root)
    selected = []
    for stage in STAGES:
        path = root / BOOT / ("release_stage_" + stage + ".hiastd")
        before = read_input(path)
        after = bind_graph(before, stage, profile=profile)
        selected.append((path, before, after))
    require(write or all(before == after for _, before, after in selected),
            "release graphs require explicit dependency successor binding")
    if write:
        require(all(read_input(path) == before for path, before, _ in selected),
                "dependency inputs changed before publication")
        for path, before, after in selected:
            if before != after:
                _publish_graph(path, before, after)
    require(all(read_input(path) == after for path, _, after in selected),
            "complete selected release graphs changed")
    return {"schema": "hepta.hia.native-release-dependency-preparation.v1",
            "graphs": len(selected), "changed_graph_domain": list(profile["changed_stages"]),
            "nodes": 14224, "comparisons": 4786, "identity_literal_changes": 45,
            "profile_sha256": PROFILE_SHA256, "all_current": True,
            "native_execution_claimed": False, "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == "__main__":
    main()
