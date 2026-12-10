"""Admit the exact response-policy dependency successor with physical custody.

The unchanged dependency loader still checks its complete 476-source domain,
fourteen graphs and original native records.  Six explicitly restored source
files are comparison data.  Two separately constructed current graph relations
add ten typed identity literals without replacing the earlier forty-five.
This reader executes no native program and grants no cold or install result.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys
import types

ROOT = Path(__file__).absolute().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_release_dependency_binding as retained
from tools import hia_borrowed_u64_ndu as source_relation

SELF = "tools/hia_ndu_release_dependency_successor.py"
PROFILE_PATH = "docs/HIA_NATIVE_NDU_RELEASE_DEPENDENCY_V2.json"
PROFILE_PIN = {'bytes': 27854, 'sha256': 'd0de486b379c1191644228c00e6a86ebd3a81a7e5cc93cdbbd22f56bf983437b'}
EXECUTED_SOURCE = Path(__file__).read_bytes()
BINDING = "examples/hia_bootstrap/ndu_rank_binding.hepta"
CHANGED_SOURCES = frozenset((
    "docs/HIA_NATIVE_NDU_RANK_BUILD.json", BINDING,
    "hepta/hia_ndu_rank_native.py", "tests/hia_installed_resource_history.py",
    "tools/hia_ndu_package.py", "tools/hia_ndu_release_members.py",
))
STAGES = ("background_rank", "generation_root")
AUTHOR_PINS = {
    "tools/hia_native_release_dependency_binding.py": (27141, "ee58d70030268b50152b4e5ce9401e3e3464e42e090ba94cfa9b08eeb99b873e"),
    "tools/hia_native_toolchain_binding.py": (14359, "06dda1c502257a6728d8fb56a9fcc3ed48c0f85e8eafebe2b18220616593af76"),
    "tools/hia_borrowed_u64_ndu.py": (17011, "fef5471f804dbade938448d2b94c81d3ce7e4efe2e8212b2c6155c536778464c"),
    "tools/hia_borrowed_u64_release_binding.py": (12732, "61694eff32b8e4883c5cd194997a126e0721ed1607fd6be05234b6bf6b7afecc"),
}
FALSE_CLAIMS = ("full_hiastd_owner_execution", "generation_root_native_execution",
                "whole_current_cold_qualified", "native_installation_qualified",
                "whole_release_qualified")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable response dependency bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _pairs(items):
    result = {}
    for name, value in items:
        require(name not in result, "duplicate response dependency field")
        result[name] = value
    return result


def identity(info):
    return tuple(getattr(info, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
        "st_size", "st_mtime_ns", "st_ctime_ns"))


class Inputs:
    """Keep actual physical current bytes separate from every comparison view."""
    def __init__(self, root):
        self.root = Path(root).absolute()
        require(not any(path.is_symlink() for path in (self.root, *self.root.parents)),
                "response dependency source root is redirected")
        self.raw, self.rows = {}, {}

    def read(self, name, expected=None, *, maximum=1 << 20):
        require(type(name) is str, "response dependency source name is not text")
        relative = PurePosixPath(name)
        require(str(relative) == name and not relative.is_absolute()
                and relative.parts and not any(part in ("", ".", "..") for part in relative.parts),
                "response dependency input escaped its explicit root")
        require(type(maximum) is int and 0 < maximum <= 64 << 20,
                "response dependency input exceeds the original capture bound")
        path = self.root / name
        require(not any(parent.is_symlink() for parent in (path, *path.parents)),
                "response dependency input is redirected")
        before = path.lstat()
        raw = retained.read_input(path, expected, maximum=maximum)
        stamp = identity(before)
        require(identity(path.lstat()) == stamp, "response dependency input identity changed")
        row = {**pin(raw), "identity": stamp}
        if name in self.rows:
            require(self.rows[name] == row and self.raw[name] == raw,
                    "previously captured response dependency source changed: " + name)
        self.raw[name], self.rows[name] = raw, row
        return raw

    def verify(self):
        for name, row in tuple(self.rows.items()):
            self.read(name, {key: row[key] for key in ("bytes", "sha256")},
                      maximum=max(1 << 20, row["bytes"]))


def source_predecessors(read, selected):
    require(set(selected["source_relations"]) == CHANGED_SOURCES,
            "response dependency complete six-source relation differs")
    return {name: source_relation.source_predecessor(
        read(name, expected=row["after"], maximum=max(1 << 20, row["after"]["bytes"])), row)
        for name, row in selected["source_relations"].items()}


def comparison_reader(read, previous, selected):
    """Honor the old expected pin only after checking the real current pin."""
    def comparison(name, expected=None, *, maximum=1 << 20):
        if name not in previous:
            return read(name, expected=expected, maximum=maximum)
        row = selected["source_relations"][name]
        # The old loader may pass its exact historical extent as maximum.  The
        # distinct fixed current extent is admitted within the same 64 MiB cap.
        actual = read(name, expected=row["after"],
                      maximum=max(maximum, row["after"]["bytes"]))
        restored = source_relation.source_predecessor(actual, row)
        require(restored == previous[name] and len(restored) <= maximum
                and (expected is None or pin(restored) == expected),
                "complete response dependency comparison endpoint differs")
        return restored
    return comparison


def _typed_rewriter():
    """Reuse both full pinned old functions in an explicit one-source scope."""
    scope = dict(retained.graph_roles.__globals__)
    scope["CHANGED_SOURCES"] = frozenset((BINDING,))
    roles = types.FunctionType(retained.graph_roles.__code__, scope,
                               "complete_response_dependency_graph_roles")
    scope = dict(retained.rewrite.__globals__)
    scope.update(CHANGED_SOURCES=frozenset((BINDING,)), STAGES=STAGES, graph_roles=roles)
    return types.FunctionType(retained.rewrite.__code__, scope,
                              "complete_response_dependency_rewrite")


def rewrite(raw, stage, *, profile, reverse=False):
    require(stage in STAGES, "unregistered response dependency graph")
    selected = {**profile["current"], "retained_profile": profile["retained"]["retained_profile"]}
    return _typed_rewriter()(raw, stage, profile=selected, reverse=reverse)


def bind_graph(raw, stage, *, profile):
    require(stage in retained.STAGES, "unregistered complete release graph")
    if stage not in STAGES:
        return retained.bind_graph(raw, stage, profile=profile["retained"])
    row = profile["current"]["graphs"][stage]
    if pin(raw) == row["after"]:
        previous = rewrite(raw, stage, profile=profile, reverse=True)
        require(retained.bind_graph(previous, stage, profile=profile["retained"]) == previous,
                "response dependency inverse left the complete earlier lineage")
        require(rewrite(previous, stage, profile=profile) == raw,
                "complete response dependency forward replay differs")
        return raw
    previous = retained.bind_graph(raw, stage, profile=profile["retained"])
    result = rewrite(previous, stage, profile=profile)
    require(rewrite(result, stage, profile=profile, reverse=True) == previous,
            "complete response dependency inverse differs")
    return result


def _construction(root, read, selected):
    evidence = retained.read_record(root, selected["construction_evidence"], read=read)
    require(evidence["passed"] is True and evidence["source_inputs_unchanged"] is True
            and evidence["complete_current_strict_replay"] is True
            and evidence["native_program_semantics_interpreted_by_host"] is False
            and evidence["full_hiastd_owner_execution"] is False
            and evidence["whole_cold_qualified"] is False
            and evidence["whole_release_qualified"] is False
            and evidence["native_installation_qualified"] is False,
            "response native construction scope differs")
    require(len(evidence["calls"]) == 50 and all(
        call["status"] == "returned" and type(call["returncode"]) is int
        and call["returncode"] == 0 and call["stderr"]["bytes"] == 0
        and call["timeout_seconds"] == 30 for call in evidence["calls"]),
        "complete response native construction calls differ")
    stages = evidence["stages"]
    require([row["label"] for row in stages]
            == ["retained-strict", "current-derive", "current-strict"]
            and all(row["passed"] is True and row["checks"] == 342
                    and row["native_calls"] == 16 for row in stages)
            and [row["proposed_identity_literals"] for row in stages] == [0, 8, 0]
            and stages[1]["publications"] == stages[2]["publications"]
            and stages[1]["source_files"] == stages[2]["source_files"]
            and evidence["original_nodes"] == 936 and evidence["original_comparisons"] == 342,
            "complete response native graph replay differs")
    for one, two in zip(evidence["calls"][18:34], evidence["calls"][34:50], strict=True):
        require(all(one[key] == two[key] for key in
                    ("argv", "executable", "stdin", "stdout", "stderr", "returncode")),
                "current native derivation and strict invocation bytes differ")
    require(evidence["original_graph"] == selected["graphs"]["background_rank"]["before"]
            and evidence["current_graph"] == selected["graphs"]["background_rank"]["after"]
            and evidence["old_publications"] == selected["old_publications"]
            and evidence["new_publications"] == selected["new_publications"]
            and evidence["immutable_historical_build_record_preserved"] is True
            and evidence["new_current_construction_record_is_this_report"] is True,
            "response dependency publications or complete graph identity differs")
    require(evidence["old_publications"]["hia-background-rank-build.json"]
            == evidence["new_publications"]["hia-background-rank-build.json"],
            "historical rank build record was rewritten")
    return evidence


def load_profile(root=ROOT, *, read=None):
    captured = Inputs(root)
    def actual(name, expected=None, *, maximum=1 << 20):
        raw = captured.read(name, expected=expected, maximum=maximum)
        if read is not None:
            require(read(name, expected=expected, maximum=maximum) == raw,
                    "external capture differs from physical response dependency source")
        return raw
    try:
        require(actual(SELF) == EXECUTED_SOURCE and Path(__file__).read_bytes() == EXECUTED_SOURCE,
                "executing response dependency reader differs")
        for module in (retained, retained.graph, source_relation, retained.retained):
            name = Path(module.__file__).absolute().relative_to(ROOT).as_posix()
            size, digest = AUTHOR_PINS[name]
            require(actual(name, {"bytes": size, "sha256": digest}) == Path(module.__file__).read_bytes(),
                    "executing retained response dependency author differs")
        raw = actual(PROFILE_PATH)
        require(pin(raw) == PROFILE_PIN, "complete response dependency profile differs")
        selected = json.loads(raw, object_pairs_hook=_pairs)
        require(selected["schema"] == "hepta.hia.ndu-release-dependency-successor.v2"
                and selected["previous_commit"] == "af9f06192492eb41634e5a6584bb160e7833118f"
                and selected["previous_tree"] == "6e7aa5d50cecedad54c337e2390f4d2a766d41ff"
                and selected["changed_stages"] == list(STAGES)
                and set(selected["graphs"]) == set(STAGES)
                and selected["physical_source_count"] == 476
                and selected["retained_identity_literal_changes"] == 45
                and selected["additional_identity_literal_changes"] == 10
                and all(selected[key] is False for key in FALSE_CLAIMS),
                "response dependency successor domain or scope differs")
        previous_sources = source_predecessors(actual, selected)
        previous = retained.load_profile(root, read=comparison_reader(actual, previous_sources, selected))
        require(len(previous["source_inputs"]) == 476
                and set(selected["source_relations"]) <= set(previous["source_inputs"])
                and all(row["before"] == previous["source_inputs"][name]
                        for name, row in selected["source_relations"].items()),
                "response dependency inverse left the complete old source domain")
        require(selected["publication_dependencies"] == {
            "background_rank": {}, "generation_root": {"hia-background-rank.so": [BINDING]}},
            "response dependency import scope differs")
        result = {"current": selected, "retained": previous}
        evidence = _construction(root, actual, selected)
        require(sum(len(row["edits"]) for row in selected["graphs"].values()) == 10
                and len(selected["graphs"]["background_rank"]["edits"]) == 8
                and len(selected["graphs"]["generation_root"]["edits"]) == 2,
                "response dependency typed edit inventory differs")
        for stage, row in selected["graphs"].items():
            require(row["before"] == previous["graphs"][stage]["after"]
                    and row["nodes"] == previous["graphs"][stage]["nodes"]
                    and row["guards"] == previous["graphs"][stage]["guards"],
                    "response dependency graph left its complete prior endpoint")
        imported = selected["new_publications"]["hia-background-rank.so"]
        for edit in selected["graphs"]["generation_root"]["edits"]:
            expected = (bytes.fromhex(imported["sha256"]) if edit["field"] == "sha256"
                        else imported["bytes"].to_bytes(8, "little"))
            require(bytes.fromhex(edit["after_hex"]) == expected,
                    "root import identity differs from the actually constructed rank product")
        require(evidence["captured_actual_sources"][BINDING]
                == selected["source_relations"][BINDING]["after"],
                "native construction did not capture the actual response source")
        return result
    finally:
        captured.verify()


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    captured = Inputs(root)
    try:
        profile = load_profile(root, read=captured.read)
        selected = []
        for stage in retained.STAGES:
            path = root / retained.BOOT / ("release_stage_" + stage + ".hiastd")
            before = retained.read_input(path)
            after = bind_graph(before, stage, profile=profile)
            selected.append((path, before, after))
        require(write or all(before == after for _, before, after in selected),
                "release graphs require explicit response dependency binding")
        if write:
            require(all(retained.read_input(path) == before for path, before, _ in selected),
                    "response dependency graphs changed before publication")
            for path, before, after in selected:
                if before != after:
                    retained._publish_graph(path, before, after)
        require(all(retained.read_input(path) == after for path, _, after in selected),
                "complete response dependency graphs changed")
        return {"schema": "hepta.hia.ndu-release-dependency-preparation.v2",
                "graphs": 14, "nodes": 14224, "comparisons": 4786,
                "retained_identity_literal_changes": 45,
                "additional_identity_literal_changes": 10,
                "additional_changed_stages": list(STAGES), "profile": PROFILE_PIN,
                "all_current": True, "native_execution_claimed": False,
                "whole_cold_qualified": False, "whole_native_delivery_qualified": False}
    finally:
        captured.verify()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == "__main__":
    main()
