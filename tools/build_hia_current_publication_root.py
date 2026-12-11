"""Construct the current publication root with every retained graph assertion.

The two external components come from the exact recorded physical-source
construction. This observer constructs a new root graph and product; it grants
no whole-release, installation, or historical execution qualification.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import build_hia_current_generation_depots as engine
from tools import generate_hia_generation_identity_catalog as catalog_author
from tools.hia_native_toolchain_binding import parse_graph, encode_graph

SELF = "tools/build_hia_current_publication_root.py"
ENGINE = "tools/build_hia_current_generation_depots.py"
ENGINE_PIN = {"bytes": 30108, "sha256": "26d3b0a1284acf06daf266d7c311d486b7da602aabeec797c5d4f836679685e7"}
GRAPH = "examples/hia_bootstrap/release_stage_generation_root.hiastd"
GRAPH_PIN = {"bytes": 107716, "sha256": "163668108fc901a94a99a4ad481e98a683577d58ffdf91fc83540e99008036ff"}
CATALOG = "docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json"
CATALOG_SOURCE = "examples/hia_bootstrap/generation_component_identity_catalog.hepta"
CATALOG_PIN = {"bytes": 3370, "sha256": "aba390ff28db3d372d7a62f1bb902ac0b6dfae9265509e4180b92d52065ed419"}
INPUT_REPORT_PIN = {"bytes": 760604, "sha256": "90daef3b9e506cc9bc03508426197161078808186bb4aa96da2944901bcd0f4f"}
INPUT_PREFIX = "/home/qq/hia-current-prepare-binding-v2-873998/source/"
INPUT_SOURCE = {"commit": "ed03c94f5bc27447847601f2199edca14b6c48a2", "tree": "3041eebbaed859c775f6fec61f54f6faa7533a9e"}
PRODUCTS = {
    "hia-generation-prepare.so": {"bytes": 5649168, "sha256": "bf23e09352978ff7d5ba8d958efb1c834043be2f6bdbdca3605732599057f5aa"},
    "hia-generation-sidecar-component.so": {"bytes": 6247184, "sha256": "c87dc2b7f0654e269ed430db248919e611a0291f4011ee23a11a13faa79927a1"},
}
# These are the seven additional complete values affected by the reviewed
# publication-policy and sidecar changes. The retained nineteen remain intact.
ADDITIONAL_TARGETS = {
    "publication_policy_source": 30,
    "publication_policy_flat": 42,
    "fusion_packer_source": 60,
    "fusion_packer_flat": 72,
    "sidecar_import": 310,
    "publication_bridge_source": 981,
    "fusion_packer_kit": 1247,
}
EXPECTED_AFFECTED_SUBJECTS = {10, 22, 30, 42, 60, 72, 300, 310, 867, 981, 1247, 1255, 1260, 1272}


def require(ok, reason):
    if not ok:
        raise ValueError("current publication root: " + reason)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def source_state(expected):
    def git(*args):
        return subprocess.check_output(["git", "-c", "core.fsmonitor=false", *args], cwd=ROOT, timeout=60)
    require(git("status", "--porcelain", "--untracked-files=all") == b"", "clean complete source checkout required")
    state = {"commit": git("rev-parse", "HEAD").decode().strip(),
             "tree": git("rev-parse", "HEAD^{tree}").decode().strip()}
    require(state["commit"] == expected, "actual source commit differs from explicit base")
    return state


def complete_component_inputs(path, prepare, sidecar):
    raw = engine.read(path)
    require(pin(raw) == INPUT_REPORT_PIN, "complete physical construction report differs")
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.current-prepare-production-graph-replay.v1"
            and value["scope"] == "COMPLETE_CURRENT_PHYSICAL_COMPONENT_CONSTRUCTION"
            and value["passed"] is True, "physical construction scope differs")
    require(value["source_before"] == value["source_after"] == INPUT_SOURCE,
            "recorded complete construction source differs")
    for name in ("complete_captured_inputs_unchanged", "complete_current_graph_replays_identical",
                 "complete_source_author_inverses_verified"):
        require(value[name] is True, "complete physical construction observation differs: " + name)
    for name in ("whole_release_qualified", "whole_cold_qualified", "same_installation_qualified",
                 "historical_qualification_transferred", "native_recipe_qualification_claimed"):
        require(value[name] is False, "component report changed its qualification boundary: " + name)
    empty = pin(b"")
    calls = value["native_calls"]
    require(len(calls) == 104 and all(row["ordinal"] == i and row["returncode"] == 0
            and row["stderr"] == empty and row["sealed_memfd"] is True
            and row["environment"] == {"PATH": ""} and row["per_call_limit_seconds"] == 120
            for i, row in enumerate(calls)), "complete native construction receipts differ")
    for stage, nodes, comparisons, product in (
        ("generation_prepare", 768, 246, "hia-generation-prepare.so"),
        ("generation_sidecar", 1250, 392, "hia-generation-sidecar-component.so"),
    ):
        observations = value["strict_replays"][stage]
        require(len(observations) == 2, "two strict physical component replays required")
        for row in observations:
            require(row["nodes"] == nodes and row["original_publications"] == 1
                    and len(row["comparisons"]) == comparisons
                    and all(item["matched"] is True for item in row["comparisons"])
                    and row["literal_edits"] == []
                    and row["publications"] == {product: PRODUCTS[product]},
                    "complete strict physical component graph differs: " + stage)
        require(observations[0]["graph"] == observations[1]["graph"], "component graph differs between runs")
    captures = {}
    for absolute, row in value["input_captures"].items():
        if absolute.startswith(INPUT_PREFIX):
            name = absolute.removeprefix(INPUT_PREFIX)
            require(name and not name.startswith("/") and ".." not in Path(name).parts,
                    "bounded recorded source name required")
            current = engine.read(ROOT / name)
            require(pin(current) == {key: row[key] for key in ("bytes", "sha256")},
                    "actual current component input differs: " + name)
            require(len(row["physical_stamp"]) == 9, "complete original physical capture required")
            captures[name] = pin(current)
    require(len(captures) == 162, "all actual physical component source inputs required")
    products = {}
    for name, path in (("hia-generation-prepare.so", prepare), ("hia-generation-sidecar-component.so", sidecar)):
        data = engine.read(path)
        require(pin(data) == PRODUCTS[name], "complete external component product differs: " + name)
        products[name] = data
    return products, {"report": engine.retain(raw), "source": INPUT_SOURCE,
                      "matched_current_source_inputs": captures,
                      "products": {name: engine.retain(raw) for name, raw in products.items()},
                      "historical_qualification_transferred": False}


def catalog_successor(products):
    before = engine.read(ROOT / CATALOG)
    source = engine.read(ROOT / CATALOG_SOURCE)
    require(pin(before) == CATALOG_PIN, "complete current catalog predecessor differs")
    original = catalog_author.parse(before)
    require(canonical(original) == before and len(original["components"]) == 7,
            "complete canonical seven-component catalog required")
    def render(value):
        return catalog_author.render_assembly(catalog_author.document(
            catalog_author._source_program(value["components"]), "generation_component_identity_catalog")).encode()
    require(render(original) == source, "complete retained catalog author reproduction differs")
    current = deepcopy(original)
    for index, ident, name in ((2, 3, "hia-generation-prepare.so"), (4, 5, "hia-generation-sidecar-component.so")):
        row = current["components"][index]
        require(row["id"] == ident and row["artifact"] == name and row["source_directory"] == "",
                "complete component identity domain differs")
        row.update(pin(products[name]))
    inverse = deepcopy(current)
    for index in (2, 4):
        for field in ("bytes", "sha256"):
            inverse["components"][index][field] = original["components"][index][field]
    require(inverse == original, "unrelated catalog fields changed")
    return {CATALOG: canonical(current), CATALOG_SOURCE: render(current)}


class PublicationRootGraph(engine.Graph):
    """Keep the original graph interpreter and add seven exact identity views."""

    def __init__(self, stage, raw, overrides, imports, label, discover=False):
        require(stage == "generation_root", "the added identity scope belongs only to the complete root")
        super().__init__(stage, raw, overrides, imports, label, discover)
        require(len(self.allowed) == 38, "all original nineteen complete identity bindings required")
        for role, target in ADDITIONAL_TARGETS.items():
            for view_op, field in ((13, "sha256"), (17, "bytes")):
                views = [(index, handle) for index, (op, handle, args, payload) in enumerate(self.nodes)
                         if op == view_op and args == (target,) and not payload]
                require(len(views) == 1, "one complete added identity view required")
                view_index, view = views[0]
                found = []
                for index in self.users[view]:
                    op, handle, args, payload = self.nodes[index]
                    if op != 8:
                        ordinary_extent = field == "bytes" and op == 16 and not payload and args.count(view) == 1
                        # This retained kit prefix serializes the same actual
                        # extent into the two original ELF size words. Both
                        # complete tuple positions are fixed, not generalized.
                        exact_two_words = (role == "fusion_packer_kit" and field == "bytes"
                            and target == 1247 and view == 1248 and index == 1815
                            and op == 16 and handle == 1250 and not payload
                            and args == (1020, 1248, 1248, 1249, 72))
                        require(ordinary_extent or exact_two_words,
                                "added identity view has an unregistered data consumer")
                        continue
                    require(handle == 0 and not payload and len(args) == 2 and args.count(view) == 1,
                            "added complete identity comparison differs")
                    found.append(args[1 - args.index(view)])
                require(len(set(found)) == 1, "added identity comparisons select different literals")
                literal = found[0]
                index, op, args, payload = self.defs[literal]
                require(op == 12 and not args and len(payload) == (32 if field == "sha256" else 8),
                        "added typed complete identity literal differs")
                for consumer in self.users[literal]:
                    op, handle, args, data = self.nodes[consumer]
                    require((op == 8 and handle == 0 and not data and args in ((view, literal), (literal, view)))
                            or (op == 7 and handle == 0 and field == "sha256" and args == (target, literal)),
                            "added identity literal has an unregistered data use")
                require(literal not in self.allowed, "added identities overlap the retained scope")
                self.allowed[literal] = {"node": index, "handle": literal, "subject": target,
                    "role": role, "field": field, "view": view, "view_node": view_index,
                    "consumers": self.users[literal], "before_hex": payload.hex()}
        require(len(self.allowed) == 52, "all retained and added complete identity bindings required")

    def observation(self):
        result = super().observation()
        result["additional_subjects"] = {role: pin(self.value(handle))
                                         for role, handle in ADDITIONAL_TARGETS.items()}
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--component-report", type=Path, required=True)
    parser.add_argument("--prepare", type=Path, required=True)
    parser.add_argument("--sidecar", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    for name in ("calls", "candidate", "native-cas", "dependency-products", "products"):
        (output / name).mkdir()
    engine.OUT, engine.SOURCE, engine.started = output, ROOT, time.monotonic()
    engine.captured, engine.PINS = {}, {}
    report = {
        "schema": "hepta.hia.current-publication-root-native-construction.v1", "passed": False,
        "scope": "CANDIDATE_CURRENT_ROOT_COMPONENT_CONSTRUCTION", "native_calls": [], "dependencies": {},
        "candidate_source_overrides_explicit": True, "physical_current_root_qualified": False,
        "whole_cold_qualified": False, "whole_release_qualified": False, "same_installation_qualified": False,
        "historical_qualification_transferred": False, "source_modified": False,
        "budget_seconds": engine.LIMIT, "per_native_call_seconds": engine.PER_CALL,
    }
    engine.report = report
    try:
        require(pin(engine.read(ROOT / ENGINE)) == ENGINE_PIN, "complete retained graph engine changed")
        state = source_state(args.base)
        report["source_before"] = state
        report["observer"] = pin(engine.read(ROOT / SELF))
        report["retained_engine"] = ENGINE_PIN
        engine.compiler, engine.builder = engine.read(args.compiler), engine.read(args.source_builder)
        require(pin(engine.compiler) == engine.COMPILER_PIN and pin(engine.builder) == engine.BUILDER_PIN,
                "actual native compiler or source builder differs")
        report["inputs"] = {"compiler": engine.retain(engine.compiler), "source_builder": engine.retain(engine.builder)}
        products, inputs = complete_component_inputs(args.component_report, args.prepare, args.sidecar)
        report["component_construction"] = inputs
        for module in tuple(sys.modules.values()):
            file = getattr(module, "__file__", None)
            if file and Path(file).is_relative_to(ROOT) and file.endswith(".py"):
                engine.read(file)
        raws = {}
        for stage in engine.RELEASE_DAGS:
            raw = engine.read(ROOT / ("examples/hia_bootstrap/release_stage_" + stage + ".hiastd"))
            published, nodes = parse_graph(raw)
            require(encode_graph(published, nodes) == raw, "complete current graph round trip differs: " + stage)
            raws[stage] = raw
            engine.PINS[stage] = (len(raw), sha256(raw).hexdigest(), len(nodes), published)
        original = raws["generation_root"]
        require(pin(original) == GRAPH_PIN and engine.PINS["generation_root"][2:] == (1867, 1),
                "complete retained current root endpoint differs")
        require(sum(op == 8 for op, h, a, p in parse_graph(original)[1]) == 578,
                "all original root comparisons required")
        retained_targets = dict(engine.TARGETS["generation_root"])
        require(len(retained_targets) == 19 and not set(retained_targets).intersection(ADDITIONAL_TARGETS),
                "retained complete identity domain differs")
        report["typed_identity_subjects"] = {**retained_targets, **ADDITIONAL_TARGETS}
        registry = engine.Registry(raws, products)
        overrides = catalog_successor(products)
        discovery = PublicationRootGraph("generation_root", original, overrides, registry, "current-root-discovery", discover=True)
        discovery_products = discovery.execute()
        require(len(discovery.comparisons) == 578 and discovery.changes,
                "complete root discovery or nonempty successor missing")
        require(all(row["subject"] in EXPECTED_AFFECTED_SUBJECTS for row in discovery.changes.values()),
                "an unrelated complete identity changed")
        candidate = discovery.proposed()
        inverse = list(parse_graph(candidate)[1])
        for row in discovery.changes.values():
            op, handle, args_, payload = inverse[row["node"]]
            require(op == 12 and handle == row["handle"] and not args_
                    and payload.hex() == row["after_hex"], "complete candidate inverse preimage differs")
            inverse[row["node"]] = op, handle, args_, bytes.fromhex(row["before_hex"])
        require(encode_graph(1, inverse) == original, "whole root graph inverse differs")
        report["discovery"] = discovery.observation()
        report["candidate_graph"] = engine.retain(candidate)
        report["candidate_sources"] = {name: {"before": pin(engine.read(ROOT / name)), "after": engine.retain(raw)}
                                        for name, raw in overrides.items()}
        report["strict_replays"] = []
        for ordinal in (1, 2):
            graph = PublicationRootGraph("generation_root", candidate, overrides, registry, "current-root-strict-" + str(ordinal))
            actual = graph.execute()
            require(actual == discovery_products and len(graph.comparisons) == 578
                    and all(row["matched"] for row in graph.comparisons) and not graph.changes,
                    "complete strict current root replay differs")
            report["strict_replays"].append(graph.observation())
            for name, raw in actual.items():
                (output / "products" / (str(ordinal) + "-" + name)).write_bytes(raw)
            engine.save()
        require(report["strict_replays"][0] == report["strict_replays"][1],
                "two complete root observations differ")
        for name, raw in {**overrides, GRAPH: candidate}.items():
            destination = output / "candidate" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(raw)
        (output / "complete-root-predecessor.hiastd.gz").write_bytes(gzip.compress(original, mtime=0))
        report["current_products"] = {name: engine.retain(raw) for name, raw in discovery_products.items()}
        for name, (raw, identity) in tuple(engine.captured.items()):
            require(engine.read(name) == raw, "complete final input differs: " + name)
        require(source_state(args.base) == state, "actual source Git identity changed")
        report["source_after"] = state
        report["input_captures"] = {name: dict(pin(raw), physical_stamp=list(identity))
                                    for name, (raw, identity) in sorted(engine.captured.items())}
        report.update(passed=True, complete_captured_inputs_unchanged=True,
                      complete_graph_inverse_verified=True, complete_current_graph_replays_identical=True,
                      original_node_count=1867, original_comparison_count=578, original_publication_count=1)
        engine.save()
        print(json.dumps({key: report[key] for key in
              ("passed", "source_before", "candidate_graph", "current_products", "elapsed_seconds", "whole_release_qualified")}, sort_keys=True))
    except BaseException as error:
        report["failure"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        engine.save()
        raise


if __name__ == "__main__":
    main()
