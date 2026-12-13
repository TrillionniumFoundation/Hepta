"""Strict current constructor component replay and complete byte readback.

The old physical record and its full capture guard remain unchanged. A new run
executes all three current graphs twice. Complete retained graph programs then
consume its call bytes without executing native code, binding every ordered
image, argument and I/O buffer to the actual current sources.
"""
from __future__ import annotations
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import tempfile
import time
from types import CodeType, FunctionType, SimpleNamespace
from tools import hia_current_constructor_release_binding as current
from tools import hia_current_prepare_c6_source_generation as generation
from tools import hia_current_publication_root_replay_binding as previous
from tools import build_hia_current_publication_root as constructor
from tools import build_hia_current_prepare_products as components

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_constructor_component_replay.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
OBSERVER = "tools/verify_hia_current_constructor_components.py"
SCHEMA = "hepta.hia.current-constructor-component-physical-replay.v1"
SCOPE = "COMPLETE_CURRENT_CONSTRUCTOR_PHYSICAL_COMPONENT_CONSTRUCTION"
STAGES, SHAPES = previous.STAGES, previous.SHAPES
FALSE_CLAIMS = previous.FALSE_CLAIMS
ROOT_PRODUCT = previous.release.previous.PRODUCT
PRODUCTS = dict(previous.PRODUCTS)
PRODUCTS[ROOT_PRODUCT] = {"bytes": 12948240,
    "sha256": "cd60f433983aa6ec337241a6c0847cb66ba9586440ac139fdd2fdcc01c6b81ef"}
COMPONENT_CONSTRUCTOR_PIN = previous.COMPONENT_CONSTRUCTOR_PIN
require, pin, canonical = previous.require, previous.pin, previous.canonical
ENGINE_PIN = constructor.ENGINE_PIN
COMPILER_PIN = constructor.engine.COMPILER_PIN
BUILDER_PIN = constructor.engine.BUILDER_PIN
SOURCES = tuple(dict.fromkeys((SELF, OBSERVER, current.SELF, generation.SELF,
    generation.HISTORY, *previous.release.SOURCES, *generation.SOURCES)))


def graph_path(stage):
    return previous.graph_path(stage)


class RootInputs:
    """Actual captures plus complete, separately named source relations."""
    def __init__(self, read=None, *, _author_memo=None):
        self.take = (lambda name: (ROOT / name).read_bytes()) if read is None else read
        self.captures, self.physical_stamps = {}, {}
        require(self.read(SELF) == EXECUTED_SOURCE, "executing current component reader differs")
        self.read(OBSERVER)
        require(pin(self.read(components.OBSERVER)) == ENGINE_PIN
                and pin(self.read(previous.COMPONENT_CONSTRUCTOR)) == COMPONENT_CONSTRUCTOR_PIN,
                "complete original component constructors differ")
        self.constructor_inputs = current.ConstructorInputs(ROOT, self.read)
        self.root_relation = current.ConstructorRootRelation(self.constructor_inputs)
        self.current = dict(self.root_relation.current)
        self.previous = dict(self.root_relation.original_predecessors)
        self._current, self._previous = dict(self.current), dict(self.previous)
        own_memo = _author_memo is None
        memo = generation._SourceAuthorMemo() if own_memo else _author_memo
        require(type(memo) is generation._SourceAuthorMemo,
                "one explicit current component author memo is required")
        try:
            self.native_predecessors, self.native_reference = generation.source_predecessors(
                self.read, _author_memo=memo)
            selected = {}
            generation.capture_source_generation(self.read, selected, _author_memo=memo)
        finally:
            if own_memo:
                memo.close()
        self.source_generation = selected
        self._source_generation = canonical(selected)
        self.expected = self._expected_observations()
        self._expected_bytes = canonical(self.expected)
        self._controls = canonical(self.native_call_controls)
        self.verify()

    def read(self, name):
        require(type(name) is str and name and not name.startswith("/")
                and ".." not in Path(name).parts and "\\" not in name
                and Path(name).as_posix() == name,
                "canonical bounded current source name required")
        raw, identity = previous._physical_read(ROOT / name)
        require(self.take(name) == raw, "callback is not actual current source: " + name)
        require(self.physical_stamps.setdefault(name, identity) == identity
                and self.captures.setdefault(name, raw) == raw,
                "complete current source changed: " + name)
        return raw

    def _expected_observations(self):
        # These are explicit historical expectations, never a physical callback
        # or an assertion that the old capture equals new current source.
        retained = SimpleNamespace(read=self.read,
            current=dict(self.root_relation.retained_current),
            historical_root=self.root_relation.recorded)
        baseline = previous.RootInputs._expected_observations(retained)
        self.component_control = retained.component_control
        self.native_call_controls = retained.native_call_controls
        expected = deepcopy(baseline)
        row = expected["generation_root"]
        row["graph"] = pin(self.current[current.ConstructorRootRelation.GRAPH])
        changed_comparisons = []
        for edit in self.root_relation.edits:
            old, new = bytes.fromhex(edit["before_hex"]), bytes.fromhex(edit["after_hex"])
            found = [item for item in row["comparisons"] if edit["handle"] in item["args"]]
            require(found and all(item["matched"] is True
                    and item["left"] == item["right"] == pin(old) for item in found),
                    "complete root identity comparison predecessor differs")
            for item in found:
                item.update(left=pin(new), right=pin(new))
                changed_comparisons.append(item["node"])
            require(edit["role"] in row["subjects"], "root role is not an original subject")
            subject = row["subjects"][edit["role"]]
            before = old.hex() if edit["field"] == "sha256" else int.from_bytes(old, "little")
            after = new.hex() if edit["field"] == "sha256" else int.from_bytes(new, "little")
            require(subject[edit["field"]] == before, "complete root subject preimage differs")
            subject[edit["field"]] = after
        require(row["subjects"]["root_image"] == PRODUCTS[ROOT_PRODUCT],
                "current root image is not bound by its complete typed graph identity")
        row["publications"] = {ROOT_PRODUCT: PRODUCTS[ROOT_PRODUCT]}
        # Four original whole-buffer comparisons consume the Q2 catalogs and
        # flats directly. Their identities change with the exact typed subject
        # edges above; checking only each digest/length view is incomplete.
        whole_catalogs = (
            (173, [5, 149], "proof_catalog_source"),
            (174, [17, 161], "proof_catalog_flat"),
            (385, [115, 259], "constructor_catalog_source"),
            (386, [127, 271], "constructor_catalog_flat"),
        )
        nodes = constructor.parse_graph(self.current[current.ConstructorRootRelation.GRAPH])[1]
        require(set(PRODUCTS) == {"hia-generation-prepare.so",
                    "hia-generation-sidecar-component.so", ROOT_PRODUCT}
                and nodes[1858] == (7, 0, (1272, 1274), ROOT_PRODUCT.encode("ascii")),
                "the complete original three-product publication domain differs")
        for node, args, role in whole_catalogs:
            require(nodes[node] == (8, 0, tuple(args), b"")
                    and constructor.engine.TARGETS["generation_root"][role] == args[0],
                    "a whole-catalog comparison changed its original operand topology")
            matches = [item for item in row["comparisons"] if item["node"] == node]
            before = baseline["generation_root"]["subjects"][role]
            after = row["subjects"][role]
            require(len(matches) == 1 and matches[0] == {
                    "node": node, "args": args, "matched": True,
                    "left": before, "right": before},
                    "a complete whole-catalog comparison predecessor differs")
            matches[0].update(left=deepcopy(after), right=deepcopy(after))
            changed_comparisons.append(node)
        inverse = deepcopy(row)
        inverse["graph"] = baseline["generation_root"]["graph"]
        inverse["publications"] = baseline["generation_root"]["publications"]
        for edit in reversed(self.root_relation.edits):
            old = bytes.fromhex(edit["before_hex"])
            for item in inverse["comparisons"]:
                if edit["handle"] in item["args"]:
                    item.update(left=pin(old), right=pin(old))
            inverse["subjects"][edit["role"]][edit["field"]] = (
                old.hex() if edit["field"] == "sha256" else int.from_bytes(old, "little"))
        for node, args, role in whole_catalogs:
            matches = [item for item in inverse["comparisons"] if item["node"] == node]
            before = baseline["generation_root"]["subjects"][role]
            after = row["subjects"][role]
            require(len(matches) == 1 and matches[0] == {
                    "node": node, "args": args, "matched": True,
                    "left": after, "right": after},
                    "a complete whole-catalog comparison successor differs")
            matches[0].update(left=deepcopy(before), right=deepcopy(before))
        require(inverse == baseline["generation_root"],
                "complete current observation inverse lost a retained field")
        for stage in STAGES:
            product = {"generation_prepare": "hia-generation-prepare.so",
                "generation_sidecar": "hia-generation-sidecar-component.so",
                "generation_root": ROOT_PRODUCT}[stage]
            previous._complete_observation(expected[stage], stage, self.read(graph_path(stage)),
                                            {product: PRODUCTS[product]})
        self.changed_comparison_nodes = sorted(set(changed_comparisons))
        return expected

    def verify(self):
        require(self.current == self._current and self.previous == self._previous
                and canonical(self.source_generation) == self._source_generation
                and canonical(self.expected) == self._expected_bytes
                and canonical(self.native_call_controls) == self._controls
                and set(self.captures) == set(self.physical_stamps),
                "complete current component source/control state changed")
        self.root_relation.verify()
        for name, raw in tuple(self.captures.items()):
            actual, stamp = previous._physical_read(ROOT / name)
            require(self.take(name) == raw == actual and stamp == self.physical_stamps[name],
                    "terminal current component input changed: " + name)

    def check_observation(self, stage, row):
        self.verify()
        require(stage in self.expected and row == self.expected[stage],
                "every complete current graph comparison and product is required: " + stage)
        return True

    def check_native_calls(self, calls):
        """Keep the original call inventory; changed bytes need CAS replay."""
        require(type(calls) is list and len(calls) == len(self.native_call_controls) == 368,
                "all 368 ordered native calls are required")
        keys = {"ordinal", "label", "image", "argv", "stdin", "stdout", "stderr",
                "returncode", "elapsed_seconds", "sealed_memfd", "environment",
                "per_call_limit_seconds"}
        for index, (call, control) in enumerate(zip(calls, self.native_call_controls, strict=True)):
            require(type(call) is dict and set(call) == keys
                    and call["ordinal"] == control["ordinal"] == index
                    and call["label"] == control["label"] and call["argv"] == control["argv"]
                    and call["returncode"] == 0 and call["stderr"] == pin(b"")
                    and call["sealed_memfd"] is True and call["environment"] == {"PATH": ""}
                    and call["per_call_limit_seconds"] == 120
                    and type(call["elapsed_seconds"]) in (float, int)
                    and 0 <= call["elapsed_seconds"] < 120,
                    "complete original native call order, ABI or budget differs")
            for field in ("image", "stdin", "stdout", "stderr"):
                identity = call[field]
                require(type(identity) is dict and set(identity) == {"bytes", "sha256"}
                        and type(identity["bytes"]) is int and 0 <= identity["bytes"] <= 64 << 20
                        and type(identity["sha256"]) is str and len(identity["sha256"]) == 64
                        and all(c in "0123456789abcdef" for c in identity["sha256"]),
                        "complete bounded call-byte identity differs")
        self.verify()
        return True

    def record(self):
        self.verify()
        constructor_record = self.constructor_inputs.record()
        constructor_record["physical_inputs"] = {
            name: {key: row[key] for key in ("bytes", "sha256")}
            for name, row in constructor_record["physical_inputs"].items()}
        constructor_record["descriptor_stamps_retained_in_actual_capture_record"] = True
        return {"schema": "hepta.hia.current-constructor-component-source-binding.v1",
            "constructor": constructor_record,
            "root": self.root_relation.record(),
            "native_predecessors": {name: pin(raw) for name, raw in self.native_predecessors.items()},
            "source_generation": deepcopy(self.source_generation),
            "component_control": deepcopy(self.component_control),
            "original_native_call_inventory": 368,
            "changed_root_comparison_nodes": self.changed_comparison_nodes,
            "native_execution_claimed": False, "historical_qualification_transferred": False,
            "whole_release_qualified": False, "serialized_evidence_is_execution_authority": False}

def _private_engine(source, output, started, report):
    original = constructor.engine
    raw = (source / components.OBSERVER).read_bytes()
    require(pin(raw) == ENGINE_PIN, "complete original graph interpreter differs")
    namespace = dict(vars(original), SOURCE=source, OUT=output, started=started,
                     report=report, captured={}, PINS={}, TARGETS=deepcopy(original.TARGETS))
    for name, value in vars(original).items():
        if type(value) is FunctionType and value.__globals__ is vars(original):
            selected = FunctionType(value.__code__, namespace, name, value.__defaults__, value.__closure__)
            selected.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = selected
    codes = {code.co_name: code for code in compile(raw, str(source / components.OBSERVER),
             "exec", dont_inherit=True, optimize=sys.flags.optimize).co_consts if type(code) is CodeType}
    for name in ("Graph", "Registry"):
        namespace[name] = __build_class__(FunctionType(codes[name], namespace), name)
    return namespace


def trace_readback(report, *, product_bytes, read, cas_read, temporary_parent):
    """Replay exact retained call bytes through all original graph semantics."""
    inputs = RootInputs(read)
    inputs.check_native_calls(report["native_calls"])
    calls = report["native_calls"]
    index = 0

    def recorded_run(label, image, argv, wire):
        nonlocal index
        require(index < len(calls), "recorded native call inventory was exhausted")
        row = calls[index]
        require(row["ordinal"] == index and row["label"] == label
                and row["argv"] == list(argv) and row["image"] == pin(image)
                and row["stdin"] == pin(wire)
                and cas_read(row["image"]) == image and cas_read(row["stdin"]) == wire,
                "full current image/arguments/input differ from the ordered native record")
        result = cas_read(row["stdout"])
        require(pin(result) == row["stdout"] and cas_read(row["stderr"]) == b"",
                "complete recorded native result differs")
        index += 1
        return result

    with tempfile.TemporaryDirectory(prefix="component-trace-", dir=temporary_parent) as folder:
        output = Path(folder)
        (output / "dependency-products").mkdir()
        replay_report = {"dependencies": {}, "native_calls": []}
        clock = time.monotonic()
        root_view = _private_engine(ROOT, output, clock, replay_report)
        component_view = components.observer_view(ROOT, output, clock, replay_report)
        for view in (root_view, component_view):
            view.update(run=recorded_run, read=lambda path: read(Path(path).relative_to(ROOT).as_posix()),
                        save=lambda: None, retain=pin,
                        compiler=cas_read(report["inputs"]["compiler"]),
                        builder=cas_read(report["inputs"]["source_builder"]))
        code = current.compiler._class_code(Path(constructor.__file__).read_bytes(),
                    constructor.__file__, "PublicationRootGraph")
        namespace = dict(vars(constructor), engine=SimpleNamespace(**root_view))
        root_graph = __build_class__(FunctionType(code, namespace),
                                     "PublicationRootGraph", root_view["Graph"])
        raws, pins = {}, {}
        for stage in constructor.engine.RELEASE_DAGS:
            raw = read("examples/hia_bootstrap/release_stage_" + stage + ".hiastd")
            publications, nodes = constructor.parse_graph(raw)
            require(constructor.encode_graph(publications, nodes) == raw,
                    "complete graph changed during byte readback")
            raws[stage], pins[stage] = raw, (len(raw), pin(raw)["sha256"], len(nodes), publications)
        root_view["PINS"], component_view["PINS"] = pins, pins
        registry = root_view["Registry"](raws)
        all_products = {}
        for stage in STAGES:
            produced = None
            for ordinal in (1, 2):
                graph_type = root_graph if stage == "generation_root" else component_view["Graph"]
                graph = graph_type(stage, raws[stage], {}, registry,
                                   "current-release-" + stage + "-" + str(ordinal))
                result = graph.execute()
                observation = graph.observation()
                inputs.check_observation(stage, observation)
                require(not graph.changes
                        and observation == report["strict_replays"][stage][ordinal - 1],
                        "complete recorded graph observations differ during byte replay")
                require(produced is None or result == produced,
                        "both complete recorded reconstructions must match")
                produced = result
            all_products.update(produced)
            registry.external.update(produced)
        require(index == 368 and all_products == product_bytes
                and {name: pin(raw) for name, raw in all_products.items()} == PRODUCTS
                and replay_report["dependencies"] == report["dependencies"],
                "full recorded call trace, dependencies or products differ")
    inputs.verify()
    return {"schema": "hepta.hia.current-constructor-complete-call-readback.v1",
        "ordered_calls": 368, "strict_graph_replays": 6,
        "comparisons": 2 * sum(value[1] for value in SHAPES.values()),
        "all_image_argument_input_output_bytes_checked": True,
        "all_original_graph_operations_and_comparisons_replayed": True,
        "native_calls_executed_by_readback": 0, "execution_authority_granted": False}


def consume_replay(report, *, expected_source, product_bytes, read=None,
                   cas_read=None, temporary_parent=None):
    inputs = RootInputs(read)
    require(type(report) is dict and report.get("schema") == SCHEMA and report.get("scope") == SCOPE
            and report.get("passed") is True
            and report.get("source_before") == report.get("source_after") == expected_source
            and type(expected_source) is dict and set(expected_source) == {"commit", "tree"}
            and report.get("source_binding") == inputs.record(),
            "current component source or complete input binding differs")
    require(all(report.get(name) is False for name in FALSE_CLAIMS)
            and report.get("candidate_source_overrides") == {}
            and report.get("component_inputs_rebuilt") is True
            and all(report.get(name) is True for name in (
                "complete_captured_inputs_unchanged", "complete_current_graph_replays_identical",
                "complete_source_author_inverses_verified")),
            "current component record broadened its scope or omitted actual execution")
    require(report.get("observer") == pin(inputs.read(OBSERVER))
            and report.get("binding") == pin(inputs.read(SELF))
            and report.get("retained_constructor") == ENGINE_PIN
            and report.get("component_constructor") == COMPONENT_CONSTRUCTOR_PIN
            and report["inputs"]["compiler"] == COMPILER_PIN
            and report["inputs"]["source_builder"] == BUILDER_PIN,
            "complete current observer, constructor or executable input differs")
    check_provenance(report["input_provenance"], report["inputs"])
    require(set(report["strict_replays"]) == set(STAGES), "all three current stages are required")
    for stage in STAGES:
        rows = report["strict_replays"][stage]
        require(type(rows) is list and len(rows) == 2 and rows[0] == rows[1],
                "two complete strict graph reconstructions are required")
        for row in rows:
            inputs.check_observation(stage, row)
    require(type(product_bytes) is dict and set(product_bytes) == set(PRODUCTS)
            and {name: pin(raw) for name, raw in product_bytes.items()} == PRODUCTS
            and report["current_products"] == PRODUCTS,
            "complete current native products differ")
    require(report["budget_seconds"] == 1830 and report["per_native_call_seconds"] == 120
            and 0 < report["elapsed_seconds"] < 1830,
            "original complete construction deadline differs")
    inputs.check_native_calls(report["native_calls"])
    current_sources = report["source_inputs"]
    require(type(current_sources) is dict and set(inputs.captures) <= set(current_sources)
            and report["source_root"] == str(ROOT) and type(report["input_captures"]) is dict,
            "complete physical current capture inventory differs")
    captures = {Path(name).relative_to(ROOT).as_posix(): row for name, row in report["input_captures"].items()
                if Path(name).is_relative_to(ROOT)}
    require(set(captures) == set(current_sources), "relative and full source domains differ")
    for name, identity in current_sources.items():
        row = captures[name]
        require(pin(inputs.read(name)) == identity == {key: row[key] for key in ("bytes", "sha256")}
                and row["physical_stamp"] == list(inputs.physical_stamps[name])
                and len(row["physical_stamp"]) == 9 and row["physical_stamp"][5] == 1
                and row["physical_stamp"][6] == row["bytes"],
                "complete record does not describe actual current source: " + name)
    require(constructor.source_state(expected_source["commit"]) == expected_source,
            "complete declared source is no longer clean")
    require(callable(cas_read) and temporary_parent is not None,
            "complete actual byte trace is required before successful publication")
    readback = trace_readback(report, product_bytes=product_bytes, read=read,
                             cas_read=cas_read, temporary_parent=temporary_parent)
    inputs.verify()
    return {"schema": "hepta.hia.current-constructor-component-consumption.v1",
        "source": deepcopy(expected_source), "products": deepcopy(PRODUCTS),
        "complete_physical_component_evidence_checked": True,
        "readback": readback, "whole_release_qualified": False,
        "production_activated": False, "serialized_evidence_is_execution_authority": False}

DISTRIBUTION_PIN = {"bytes": 76988,
    "sha256": "c180e10ad7872f5a4f8a42d8897b116e8c18891f79fd4e19793b9bc35a87b16e"}
COLD_PIN = {"bytes": 260063,
    "sha256": "e99d329f23510790871c0fc987c9f816447996669897f6f6774c74d92a3be775"}
COLD_CHECKS = frozenset((
    "export_manifest_matches_qualification", "native_hia_toolchain_only",
    "nested_full_qualification_pass", "nested_process_exit_zero", "no_ancestor_git_identity",
    "no_bytecode_cache_created", "fresh_home_and_tmp", "no_inherited_target_or_successor_images",
    "origin_hashes_preserved", "owned_process_tree_cleanup_confirmed",
    "source_export_hashes_preserved", "all_independent_references_before_B0",
    "lossless_phase_archives_verified", "all_19_families_both_compilers",
))


def check_inputs(args, read, retain):
    """Bind the new ordinary native input supplier; do not forge the old seed."""
    compiler, builder = read(args.compiler), read(args.source_builder)
    distribution_raw, cold_raw = read(args.distribution_report), read(args.cold_report)
    require(pin(compiler) == COMPILER_PIN and pin(builder) == BUILDER_PIN
            and pin(distribution_raw) == DISTRIBUTION_PIN and pin(cold_raw) == COLD_PIN,
            "complete independently retained native input bytes differ")
    distribution, cold = json.loads(distribution_raw), json.loads(cold_raw)
    require(distribution["schema"] == "hepta.hia.native-distribution-build.v1"
            and distribution["scope"] == "distribution" and distribution["passed"] is True
            and distribution["native_distribution_qualified"] is True
            and distribution["source_count"] == 1885
            and distribution["source_and_inputs_unchanged"] is True
            and distribution["installed_rebuild_equal"] is True
            and distribution["installed_verify_passed"] is True
            and distribution["whole_worker_or_public_qualification_claimed"] is False,
            "complete ordinary native input supplier scope differs")
    require({key: distribution["compiler"][key] for key in ("bytes", "sha256")} == COMPILER_PIN
            and {key: distribution["cold"][key] for key in ("bytes", "sha256")} == COLD_PIN
            and Path(distribution["compiler"]["path"]).resolve(strict=True) == args.compiler.resolve(strict=True)
            and Path(distribution["cold"]["path"]).resolve(strict=True) == args.cold_report.resolve(strict=True)
            and (Path(distribution["source_bootstrap"]) / "hia-source-build").resolve(strict=True)
                == args.source_builder.resolve(strict=True),
            "actual supplied paths differ from the complete retained ordinary record")
    generations = distribution["generations"]
    require([row["name"] for row in generations] == ["B1", "B2", "B3"]
            and all({key: row["artifact"][key] for key in ("bytes", "sha256")} == COMPILER_PIN
                    for row in generations),
            "complete independently supplied compiler generations differ")
    members = [row for row in distribution["wheel_qualification"]["wheel_members"]
               if row["name"] == "hia_core-0.3.0.data/scripts/hia-source-build"]
    require(len(members) == 1
            and {key: members[0][key] for key in ("bytes", "sha256")} == BUILDER_PIN,
            "actual source builder is not the independently published complete member")
    require(cold["schema"] == "hepta.hia.selfhost-cold-replay.v2"
            and cold["status"] == "NATIVE_COLD_SELFHOST_REPLAY_PASS"
            and cold["profile"] == "selfhost-core-linux-x86_64-v96-borrowed-u64-flat"
            and cold["returncode"] == 0 and set(cold["checks"]) == COLD_CHECKS
            and all(value is True for value in cold["checks"].values())
            and cold["generation_sha256"] == [COMPILER_PIN["sha256"]] * 3
            and cold["qualification_wall_limit_seconds"] == 180
            and cold["cleanup_wall_limit_seconds"] == 3
            and len(cold["qualification_families"]) == 19 and len(cold["phases"]) == 60,
            "complete actual admitted compiler construction differs")
    actual_native, contract = generation.current_native_source_map(
        lambda name: read(ROOT / name))
    require(cold["source_manifest"] == actual_native
            and len(actual_native) == 1885
            and len(contract["source_identity"]["files"]) == 1884,
            "supplied compiler is not bound to the actual complete current native source domain")
    identities = {"compiler": retain(compiler), "source_builder": retain(builder),
                  "distribution_report": retain(distribution_raw), "cold_report": retain(cold_raw)}
    provenance = {
        "schema": "hepta.hia.current-constructor-native-input-provenance.v1",
        "input_domain": "ACTUAL_ORDINARY_NATIVE_DISTRIBUTION_AND_ADMITTED_COLD",
        "distribution_report": DISTRIBUTION_PIN, "cold_report": COLD_PIN,
        "compiler_generations": [COMPILER_PIN] * 3, "source_builder": BUILDER_PIN,
        "native_source_count": 1885, "native_source_domain_matches_current": True,
        "actual_retained_supplier_source": distribution["source"],
        "old_seed_report_used": False, "new_cold_run_claimed": False,
        "whole_current_release_qualification_transferred": False,
    }
    check_provenance(provenance, identities)
    return compiler, builder, identities, provenance


def check_provenance(provenance, inputs):
    require(type(inputs) is dict and inputs == {
        "compiler": COMPILER_PIN, "source_builder": BUILDER_PIN,
        "distribution_report": DISTRIBUTION_PIN, "cold_report": COLD_PIN},
        "complete current native input inventory differs")
    require(type(provenance) is dict and set(provenance) == {
        "schema", "input_domain", "distribution_report", "cold_report",
        "compiler_generations", "source_builder", "native_source_count",
        "native_source_domain_matches_current", "actual_retained_supplier_source",
        "old_seed_report_used", "new_cold_run_claimed",
        "whole_current_release_qualification_transferred"}
        and provenance["schema"] == "hepta.hia.current-constructor-native-input-provenance.v1"
        and provenance["input_domain"] == "ACTUAL_ORDINARY_NATIVE_DISTRIBUTION_AND_ADMITTED_COLD"
        and provenance["distribution_report"] == DISTRIBUTION_PIN
        and provenance["cold_report"] == COLD_PIN
        and provenance["compiler_generations"] == [COMPILER_PIN] * 3
        and provenance["source_builder"] == BUILDER_PIN
        and provenance["native_source_count"] == 1885
        and provenance["native_source_domain_matches_current"] is True
        and type(provenance["actual_retained_supplier_source"]) is str
        and Path(provenance["actual_retained_supplier_source"]).is_absolute()
        and all(provenance[name] is False for name in ("old_seed_report_used",
            "new_cold_run_claimed", "whole_current_release_qualification_transferred")),
        "complete current native input provenance changed")
    return True
