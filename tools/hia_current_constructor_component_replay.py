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
    def __init__(self, read=None, *, _author_memo=None, _source_owner=None):
        if _source_owner is not None:
            from tools import hia_current_prepare_c6_source_generation_binding as source_binding
            require(type(_source_owner) is source_binding._SourceGenerationOwner,
                    "one explicit current source-generation construction is required")
            _source_owner._component_start(_author_memo)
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
            if _source_owner is None:
                self.native_predecessors, self.native_reference = generation.source_predecessors(
                    self.read, _author_memo=memo)
            else:
                self.native_predecessors, self.native_reference = _source_owner.component_predecessors(
                    self, memo)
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
    check_provenance(report["input_provenance"], report["inputs"],
        native_contract=inputs.source_generation["source_generation"]["native_contract"])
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

# This is a distinct actual supplier profile. The earlier 1885 distribution
# record remains in its published source revision; it is not relabelled here.
NATIVE_INPUT_PROFILE = "enum-workspace-1888-post-release-and-publication-v1"
UNIFIED_INPUT_PROFILE = "unified-runtime-1889-post-release-and-publication-v1"
NATIVE_INPUT_PROFILES = (NATIVE_INPUT_PROFILE, UNIFIED_INPUT_PROFILE)
SUPPLIER_SOURCE = {"commit": "9edc26e5e1af676d639a956b95bd8268ebc9b9cd",
                   "tree": "dee16ef13ffdb1a562b9fa420e8bd8b6c869004d"}
POST_RELEASE_PIN = {"bytes": 62570,
    "sha256": "9634a4d2724d411a1453f466cbb6503e01d78c9aa2cef24e90dc307e35af9427"}
PUBLICATION_PIN = {"bytes": 19122,
    "sha256": "f500a79713e9bb0cd6080f8d4faa06be4df00754774b9249a7ba0ce10361a4c0"}
COLD_PIN = {"bytes": 260435,
    "sha256": "c7498be0d5ae2244a675da80796b9e8a112578b64ff1f236b1b041e9e02f77de"}
COLD_CHECKS = frozenset((
    "export_manifest_matches_qualification", "native_hia_toolchain_only",
    "nested_full_qualification_pass", "nested_process_exit_zero", "no_ancestor_git_identity",
    "no_bytecode_cache_created", "fresh_home_and_tmp", "no_inherited_target_or_successor_images",
    "origin_hashes_preserved", "owned_process_tree_cleanup_confirmed",
    "source_export_hashes_preserved", "all_independent_references_before_B0",
    "lossless_phase_archives_verified", "all_19_families_both_compilers",
))


def _unified_supplier():
    # Five complete original buffers from the actual 81635e24 full native chain
    # and its subsequent seven-stage canonical publication.  The 1888 records
    # remain a separate profile; these pins do not transfer whole-release scope.
    return {
        "profile": UNIFIED_INPUT_PROFILE,
        "source": {
            "commit": "81635e24f56c18120f7430bece161452324a6718",
            "tree": "d882544cdfd624fa88a1f675dacbc87bc5276cea"},
        "inputs": {
            "compiler": dict(COMPILER_PIN), "source_builder": dict(BUILDER_PIN),
            "post_release_report": {
                "bytes": 66978,
                "sha256": "01fae7a860c21fb8a087f45774e489f3850b2d34db03eb2a71bc5f70799eaa2c"},
            "publication_report": {
                "bytes": 20387,
                "sha256": "ec962de36c596c280fe94b5d05e73e410238eae5ee585ce2694154437fb7785f"},
            "cold_report": {
                "bytes": 260558,
                "sha256": "54106a932eb6fdbcd08e379fcc3fb355c121f478ab8708831235e8dbfec72198"}},
        "native_sources": 1889, "cold_sources": 1888, "whole_source_files": 11025,
        "source_profile": "native-unified-runtime-1889-stage37-v1",
        "package_members": 373,
        "post_schema": "hepta.hia.current-native-production-chain.v1",
        "publication_schema": "hepta.audit.unified-runtime-1889-canonical-native-publication.v1"}


def _supplier_profile(profile):
    require(type(profile) is str and profile in NATIVE_INPUT_PROFILES,
            "one explicitly declared native input profile is required")
    if profile == NATIVE_INPUT_PROFILE:
        selected = {
            "profile": NATIVE_INPUT_PROFILE,
            "source": dict(SUPPLIER_SOURCE),
            "inputs": {
                "compiler": dict(COMPILER_PIN), "source_builder": dict(BUILDER_PIN),
                "post_release_report": dict(POST_RELEASE_PIN),
                "publication_report": dict(PUBLICATION_PIN), "cold_report": dict(COLD_PIN)},
            "native_sources": 1888, "cold_sources": 1887, "whole_source_files": 10992,
            "source_profile": "native-enum-workspace-1888-stage37-v1",
            "package_members": 373,
            "post_schema": "hepta.audit.enum-1888-native-post-release-continuation.v1",
            "publication_schema": "hepta.audit.enum-1888-canonical-native-publication.v1"}
    else:
        selected = _unified_supplier()
    require(type(selected) is dict and set(selected) == {
                "profile", "source", "inputs", "native_sources", "cold_sources",
                "whole_source_files", "source_profile", "package_members",
                "post_schema", "publication_schema"}
            and selected["profile"] == profile
            and set(selected["source"]) == {"commit", "tree"}
            and set(selected["inputs"]) == {
                "compiler", "source_builder", "post_release_report",
                "publication_report", "cold_report"}
            and selected["inputs"]["compiler"] == COMPILER_PIN
            and selected["inputs"]["source_builder"] == BUILDER_PIN,
            "complete supplier or retained constructor input identity differs")
    return selected


def _input_identities(profile=NATIVE_INPUT_PROFILE):
    return deepcopy(_supplier_profile(profile)["inputs"])


def _check_supplier_phases(post, cold, contract, cold_root):
    """Check the original execution-row to retained-index relation, in order."""
    catalog_rows = contract["native_cold_qualification"]["phase_plan_catalog"]
    catalog = {row["id"]: row for row in catalog_rows}
    cold_rows, post_rows = cold["phases"], post["phases"]
    require(type(cold_rows) is list and type(post_rows) is list
            and len(catalog_rows) == len(catalog) == len(cold_rows) == len(post_rows) == 60,
            "all sixty original phase executions and retained indexes are required")
    seen, base_seen = set(), False
    for execution, retained in zip(cold_rows, post_rows):
        require(type(execution) is dict and set(execution) == {
                    "id", "kind", "family", "label", "plan_sha256", "journal_sha256",
                    "archive_sha256", "node_count", "nodes_retained", "returncode",
                    "cleanup_complete", "sealed"}
                and type(retained) is dict and set(retained) == {"id", "archive", "journal"},
                "closed execution and retained-index phase schemas differ")
        name = execution["id"]
        require(type(name) is str and 1 <= len(name) <= 127
                and name[0].isascii() and name[0].isalnum()
                and all(char.isascii() and (char.isalnum() or char in "_.-") for char in name)
                and name in catalog and name not in seen and retained["id"] == name,
                "ordered complete phase identities differ")
        seen.add(name)
        expected = catalog[name]
        require(all(execution[key] == expected[key] for key in (
                    "kind", "family", "label", "plan_sha256", "node_count"))
                and execution["returncode"] == 0
                and execution["nodes_retained"] == execution["node_count"]
                and execution["cleanup_complete"] is True and execution["sealed"] is True,
                "current phase plan, retained nodes or terminal state differs")
        if execution["kind"] == "reference":
            require(not base_seen, "independent references must precede base compilation")
        elif execution["kind"] == "base":
            require(not base_seen, "exactly one complete base phase is required")
            base_seen = True
        else:
            require(execution["kind"] == "qualification" and base_seen,
                    "all qualification phases must follow the complete base")
        for field, expected_path in (
                ("archive", cold_root / "qualification" / (name + ".hiaqar")),
                ("journal", cold_root / "qualification" / name / "evidence.hiaqj")):
            row = retained[field]
            digest = execution[field + "_sha256"]
            require(type(row) is dict and set(row) == {"path", "bytes", "sha256"}
                    and type(row["bytes"]) is int and row["bytes"] > 0
                    and type(digest) is str and len(digest) == 64
                    and all(char in "0123456789abcdef" for char in digest)
                    and row["sha256"] == digest and row["path"] == str(expected_path),
                    "complete retained phase byte identity or original path differs")
    require(base_seen and seen == set(catalog)
            and post["qualification_nodes"] == sum(row["node_count"] for row in cold_rows),
            "the complete original sixty-phase domain was not retained")
    return True


def check_inputs(args, read, retain):
    """Select one closed source profile before reading any supplier input."""
    profile = getattr(args, "native_input_profile", NATIVE_INPUT_PROFILE)
    require(type(profile) is str and profile in NATIVE_INPUT_PROFILES,
            "one explicitly declared native input profile is required")
    if profile == UNIFIED_INPUT_PROFILE:
        return _check_unified_inputs(args, read, retain)
    return _check_retained_inputs(args, read, retain)


def _check_retained_inputs(args, read, retain):
    """Admit complete current-domain inputs from their exact two real gates."""
    compiler, builder = read(args.compiler), read(args.source_builder)
    post_raw, publication_raw, cold_raw = (
        read(args.post_release_report), read(args.publication_report), read(args.cold_report))
    raw_inputs = {"compiler": compiler, "source_builder": builder,
                  "post_release_report": post_raw, "publication_report": publication_raw,
                  "cold_report": cold_raw}
    require({name: pin(raw) for name, raw in raw_inputs.items()} == _input_identities(),
            "complete independently retained 1888 native input bytes differ")
    post, publication, cold = json.loads(post_raw), json.loads(publication_raw), json.loads(cold_raw)
    require(post["schema"] == "hepta.audit.enum-1888-native-post-release-continuation.v1"
            and post["qualification_scope"] == "POST_RELEASE_INSTALL_REBUILD_WITH_PREVIOUS_EXACT_NATIVE_COLD"
            and all(post[name] is True for name in (
                "passed", "admitted_prior_cold_qualified", "source_pins_preserved",
                "installed_whole_source_rebuild_passed",
                "native_product_construction_installation_and_rebuild"))
            and all(post[name] is False for name in (
                "cold_executed_by_this_observer", "production_activated",
                "whole_cold_qualified", "whole_native_delivery_qualified",
                "whole_stack_rewritten_in_hia", "resource_observation_affects_admission"))
            and post["source_count"] == 1888 and post["source_files"] == 10992
            and post["source_head"] == SUPPLIER_SOURCE["commit"]
            and post["source_before"] == post["source_after"]
            and post["qualification_wall_limit_seconds"] == 180
            and post["cleanup_wall_limit_seconds"] == 3
            and post["ordinary_release_timeout_seconds"] == 1800,
            "complete actual post-release supplier scope differs")
    require({key: post["cold"][key] for key in ("bytes", "sha256")} == COLD_PIN
            and Path(post["cold"]["path"]).resolve(strict=True) == args.cold_report.resolve(strict=True)
            and (Path(post["post_bootstrap"]["path"]) / "hia-source-build").resolve(strict=True)
                == args.source_builder.resolve(strict=True)
            and {key: post["post_bootstrap"]["installed"]["hia-source-build"][key]
                 for key in ("bytes", "sha256")} == BUILDER_PIN
            and all(post["generations"][name] == COMPILER_PIN for name in ("B1", "B2", "B3")),
            "actual compiler/builder paths or complete produced buffers differ")
    commands = post["commands"]
    require([row["label"] for row in commands] == [
                "post-bootstrap", "ordinary-release", "depot-install",
                "depot-verify", "installed-source-rebuild"]
            and all(row["returncode"] == 0 and all(row[name] is True for name in (
                "terminal", "leader_terminal", "process_group_terminal",
                "observed_entry_process_terminal", "native_descendants_only"))
                for row in commands),
            "all five actual native supplier commands must have completed")
    for row in (commands[1], commands[4]):
        argv = row["argv"]
        require(type(argv) is list and len(argv) == 11
                and argv[1::2] == ["--output", "--compiler", "--cold-report",
                                   "--source", "--timeout-seconds"]
                and Path(argv[4]).resolve(strict=True) == args.compiler.resolve(strict=True)
                and Path(argv[6]).resolve(strict=True) == args.cold_report.resolve(strict=True)
                and argv[10] == "1800" and row["observer_timeout_seconds"] == 1830,
                "real ordinary and installed compiler input paths or budgets differ")
    require(post["installation"]["all_member_bytes_modes_and_identities_match"] is True
            and post["installation"]["member_count"] == 373
            and post["ordinary_release"]["source_attested"] is True
            and post["ordinary_release"]["files"] == 373
            and {key: post["ordinary_release"][key] for key in ("bytes", "sha256")}
                == {key: post["installed_rebuild"][key] for key in ("bytes", "sha256")}
            and post["ordinary_release"]["receipt"] == post["installed_rebuild"]["receipt"],
            "actual complete source release and installed rebuild differ")
    require(publication["schema"] == "hepta.audit.enum-1888-canonical-native-publication.v1"
            and publication["head"] == SUPPLIER_SOURCE["commit"]
            and publication["tree"] == SUPPLIER_SOURCE["tree"]
            and publication["source"] == post["source"]
            and publication["source_files"] == post["source_files"]
            and publication["source_before"] == publication["source_after"] == post["source_before"]
            and all(publication[name] is True for name in (
                "passed", "all_source_unchanged", "git_clean",
                "canonical_reports_newly_produced", "exact_original_report_paths",
                "prior_cold_bytes_unchanged", "native_component_construction_scope_only",
                "empty_observer_cache_unchanged"))
            and all(publication[name] is False for name in (
                "default_public_both_profiles_qualified", "installed_worker_qualified",
                "native_budget_override", "new_cold_executed", "production_activated",
                "prior_report_paths_rewritten", "previous_noncanonical_reports_relabelled",
                "whole_language_qualified", "whole_native_delivery_qualified"))
            and publication["previous_exact_cold"] == post["cold"]
            and publication["published_members"] == 13,
            "complete canonical publication supplier scope differs")
    stages = publication["stages"]
    require([row["label"] for row in stages] == [
                "preseed", "preparation", "build", "export", "authoring", "frontend", "binding"]
            and all(row["passed"] is True and row["returncode"] == 0
                    and row["terminal"] is True and row["process_group_terminal"] is True
                    and row["native_budget_override"] is False for row in stages),
            "all seven actual canonical publication commands must have completed")
    portable = publication["portable_files"]
    expected_portable = {
        "native/bootstrap/linux-x86_64/bin/" + name for name in (
            "hia-cold-build", "hia-cold-process-owner", "hia-cold-qualification-driver",
            "hia-independent-subprocess", "hia-seed-assembly", "hia-seed-backend",
            "hia-seed-filter-pack", "hia-seed-projector")}
    expected_portable.update((
        "native/bootstrap/linux-x86_64/manifest.json",
        "native/frontend/linux-x86_64/bin/hia-native-distribution",
        "native/frontend/linux-x86_64/bin/hia-subprocess-wheel",
        "native/frontend/linux-x86_64/manifest.json",
        "native/frontend/linux-x86_64/sources.hiasxm"))
    require(set(portable) == expected_portable
            and all(pin(read(ROOT / name)) == {key: row[key] for key in ("bytes", "sha256")}
                    for name, row in portable.items()),
            "complete current portable asset bytes differ from actual canonical publication")
    require(cold["schema"] == "hepta.hia.selfhost-cold-replay.v2"
            and cold["status"] == "NATIVE_COLD_SELFHOST_REPLAY_PASS"
            and cold["profile"] == "selfhost-core-linux-x86_64-v96-borrowed-u64-flat"
            and cold["returncode"] == 0 and set(cold["checks"]) == COLD_CHECKS
            and all(value is True for value in cold["checks"].values())
            and cold["generation_sha256"] == [COMPILER_PIN["sha256"]] * 3
            and cold["qualification_wall_limit_seconds"] == 180
            and cold["cleanup_wall_limit_seconds"] == 3
            and len(cold["qualification_families"]) == 19 and len(cold["phases"]) == 60
            and post["cold_checks"] == cold["checks"],
            "complete actual admitted compiler construction differs")
    actual_native, contract = generation.current_native_source_map(
        lambda name: read(ROOT / name))
    require(cold["source_manifest"] == actual_native
            and len(actual_native) == 1888
            and len(contract["source_identity"]["files"]) == 1887,
            "supplier cold is not bound to the actual complete current native source domain")
    _check_supplier_phases(post, cold, contract, args.cold_report.resolve(strict=True).parent)
    identities = {name: retain(raw) for name, raw in raw_inputs.items()}
    provenance = {
        "schema": "hepta.hia.current-constructor-native-input-provenance.v2",
        "input_domain": NATIVE_INPUT_PROFILE,
        "post_release_report": dict(POST_RELEASE_PIN),
        "publication_report": dict(PUBLICATION_PIN), "cold_report": dict(COLD_PIN),
        "compiler_generations": [dict(COMPILER_PIN) for _ in range(3)],
        "source_builder": dict(BUILDER_PIN),
        "native_source_count": 1888, "native_source_domain_matches_current": True,
        "actual_retained_supplier_source": post["source"],
        "actual_retained_supplier_identity": dict(SUPPLIER_SOURCE),
        "old_seed_report_used": False, "new_cold_run_claimed": False,
        "default_public_both_profiles_qualified": False,
        "whole_current_release_qualification_transferred": False,
    }
    check_provenance(provenance, identities)
    return compiler, builder, identities, provenance


def _check_unified_inputs(args, read, retain):
    """Admit the original full chain and subsequent canonical publication."""
    selected = _supplier_profile(UNIFIED_INPUT_PROFILE)
    expected = selected["inputs"]
    compiler, builder = read(args.compiler), read(args.source_builder)
    post_raw, publication_raw, cold_raw = (
        read(args.post_release_report), read(args.publication_report), read(args.cold_report))
    raw_inputs = {"compiler": compiler, "source_builder": builder,
                  "post_release_report": post_raw, "publication_report": publication_raw,
                  "cold_report": cold_raw}
    require({name: pin(raw) for name, raw in raw_inputs.items()} == expected,
            "complete independently retained native input bytes differ")
    post, publication, cold = json.loads(post_raw), json.loads(publication_raw), json.loads(cold_raw)
    require(post["schema"] == "hepta.hia.current-native-production-chain.v1"
            and post["schema"] == selected["post_schema"]
            and all(post[name] is True for name in (
                "passed", "whole_cold_qualified", "source_pins_preserved",
                "installed_whole_source_rebuild_passed",
                "native_product_construction_installation_and_rebuild"))
            and all(post[name] is False for name in (
                "production_activated", "whole_native_delivery_qualified",
                "whole_stack_rewritten_in_hia", "resource_observation_affects_admission"))
            and post["source_count"] == selected["native_sources"]
            and post["source_head"] == selected["source"]["commit"]
            and type(post["source"]) is str and Path(post["source"]).is_absolute()
            and type(post["native_source"]) is str and Path(post["native_source"]).is_absolute()
            and post["qualification_wall_limit_seconds"] == 180
            and post["cleanup_wall_limit_seconds"] == 3
            and post["ordinary_release_timeout_seconds"] == 1800,
            "complete original full native production chain scope differs")
    driver = post["driver"]
    driver_name = "tools/hia_native_cold_chain.py"
    require(type(driver) is dict and set(driver) == {"path", "bytes", "sha256"}
            and Path(driver["path"]) == Path(post["source"]) / driver_name
            and pin(read(ROOT / driver_name)) == {key: driver[key] for key in ("bytes", "sha256")},
            "original full chain observer source differs")
    require({key: post["cold"][key] for key in ("bytes", "sha256")} == expected["cold_report"]
            and Path(post["cold"]["path"]).resolve(strict=True) == args.cold_report.resolve(strict=True)
            and (Path(post["post_bootstrap"]["path"]) / "hia-source-build").resolve(strict=True)
                == args.source_builder.resolve(strict=True)
            and {key: post["post_bootstrap"]["installed"]["hia-source-build"][key]
                 for key in ("bytes", "sha256")} == expected["source_builder"]
            and all(post["generations"][name] == expected["compiler"] for name in ("B1", "B2", "B3")),
            "actual compiler/builder paths or complete produced buffers differ")
    commands = post["commands"]
    require([row["label"] for row in commands] == [
                "full-cold", "post-bootstrap", "ordinary-release", "depot-install",
                "depot-verify", "installed-source-rebuild"]
            and all(row["returncode"] == 0 and all(row[name] is True for name in (
                "terminal", "leader_terminal", "process_group_terminal",
                "observed_entry_process_terminal", "native_descendants_only"))
                for row in commands),
            "all six actual full-chain commands must have completed")
    cold_argv = commands[0]["argv"]
    require(type(cold_argv) is list and len(cold_argv) == 9
            and cold_argv[1::2] == ["--source", "--output", "--toolchain", "--bundle"]
            and Path(cold_argv[2]).resolve(strict=True) == Path(post["native_source"]).resolve(strict=True)
            and Path(cold_argv[4]).resolve(strict=True) == args.cold_report.resolve(strict=True).parent
            and Path(cold_argv[0]) == Path(cold_argv[6]) / "hia-cold"
            and Path(cold_argv[8]) == Path(cold_argv[6]) / "cold-bundle.hiadat"
            and commands[0]["observer_timeout_seconds"] == 360
            and args.cold_report.resolve(strict=True).parent
                == (Path(post["cold_storage"]) / "cold").resolve(strict=True),
            "original full-cold input paths or unmodified observer budget differ")
    commands = commands[1:]
    for row in (commands[1], commands[4]):
        argv = row["argv"]
        require(type(argv) is list and len(argv) == 11
                and argv[1::2] == ["--output", "--compiler", "--cold-report",
                                   "--source", "--timeout-seconds"]
                and Path(argv[4]).resolve(strict=True) == args.compiler.resolve(strict=True)
                and Path(argv[6]).resolve(strict=True) == args.cold_report.resolve(strict=True)
                and argv[10] == "1800" and row["observer_timeout_seconds"] == 1830,
                "real ordinary and installed compiler input paths or budgets differ")
    require(post["installation"]["all_member_bytes_modes_and_identities_match"] is True
            and post["installation"]["member_count"] == selected["package_members"]
            and post["ordinary_release"]["source_attested"] is True
            and post["ordinary_release"]["files"] == selected["package_members"]
            and {key: post["ordinary_release"][key] for key in ("bytes", "sha256")}
                == {key: post["installed_rebuild"][key] for key in ("bytes", "sha256")}
            and post["ordinary_release"]["receipt"] == post["installed_rebuild"]["receipt"],
            "actual complete source release and installed rebuild differ")
    require(publication["schema"] == selected["publication_schema"]
            and publication["head"] == selected["source"]["commit"]
            and publication["tree"] == selected["source"]["tree"]
            and publication["source"] == post["source"]
            and publication["source_files"] == selected["whole_source_files"]
            and publication["source_before"] == publication["source_after"]
            and all(publication[name] is True for name in (
                "passed", "all_source_unchanged", "git_clean",
                "canonical_reports_newly_produced", "exact_original_report_paths",
                "prior_cold_bytes_unchanged", "prior_complete_chain_bytes_unchanged",
                "native_component_construction_scope_only", "empty_observer_cache_unchanged"))
            and all(publication[name] is False for name in (
                "default_public_both_profiles_qualified", "installed_worker_qualified",
                "native_budget_override", "new_cold_executed", "production_activated",
                "prior_report_paths_rewritten", "previous_noncanonical_reports_relabelled",
                "whole_language_qualified", "whole_native_delivery_qualified"))
            and publication["previous_exact_cold"] == post["cold"]
            and {key: publication["prior_original_full_chain"][key]
                 for key in ("bytes", "sha256")} == expected["post_release_report"]
            and Path(publication["prior_original_full_chain"]["path"]).resolve(strict=True)
                == args.post_release_report.resolve(strict=True)
            and publication["native_source_count"] == selected["native_sources"]
            and publication["cold_source_count"] == selected["cold_sources"]
            and publication["native_product_count"] == 10
            and publication["original_stage_outer_seconds"] == 1800
            and publication["published_members"] == 13,
            "complete canonical publication supplier scope differs")
    stages = publication["stages"]
    require([row["label"] for row in stages] == [
                "preseed", "preparation", "build", "export", "authoring", "frontend", "binding"]
            and all(row["passed"] is True and row["returncode"] == 0
                    and row["terminal"] is True and row["process_group_terminal"] is True
                    and row["native_budget_override"] is False
                    and row["outer_development_observer_seconds"] == 1800 for row in stages),
            "all seven actual canonical publication commands must have completed")
    portable = publication["portable_files"]
    expected_portable = {
        "native/bootstrap/linux-x86_64/bin/" + name for name in (
            "hia-cold-build", "hia-cold-process-owner", "hia-cold-qualification-driver",
            "hia-independent-subprocess", "hia-seed-assembly", "hia-seed-backend",
            "hia-seed-filter-pack", "hia-seed-projector")}
    expected_portable.update((
        "native/bootstrap/linux-x86_64/manifest.json",
        "native/frontend/linux-x86_64/bin/hia-native-distribution",
        "native/frontend/linux-x86_64/bin/hia-subprocess-wheel",
        "native/frontend/linux-x86_64/manifest.json",
        "native/frontend/linux-x86_64/sources.hiasxm"))
    require(set(portable) == expected_portable
            and all(pin(read(ROOT / name)) == {key: row[key] for key in ("bytes", "sha256")}
                    for name, row in portable.items()),
            "complete current portable asset bytes differ from actual canonical publication")
    require(cold["schema"] == "hepta.hia.selfhost-cold-replay.v2"
            and cold["status"] == "NATIVE_COLD_SELFHOST_REPLAY_PASS"
            and cold["profile"] == "selfhost-core-linux-x86_64-v96-borrowed-u64-flat"
            and cold["returncode"] == 0 and set(cold["checks"]) == COLD_CHECKS
            and all(value is True for value in cold["checks"].values())
            and cold["generation_sha256"] == [expected["compiler"]["sha256"]] * 3
            and cold["qualification_wall_limit_seconds"] == 180
            and cold["cleanup_wall_limit_seconds"] == 3
            and len(cold["qualification_families"]) == 19 and len(cold["phases"]) == 60
            and post["cold_checks"] == cold["checks"],
            "complete actual admitted compiler construction differs")
    actual_native, contract = generation.unified_native_source_map(lambda name: read(ROOT / name))
    require(cold["source_manifest"] == actual_native
            and len(actual_native) == selected["native_sources"]
            and len(contract["source_identity"]["files"]) == selected["cold_sources"],
            "supplier cold is not bound to the actual complete current native source domain")
    _check_supplier_phases(post, cold, contract, args.cold_report.resolve(strict=True).parent)
    identities = {name: retain(raw) for name, raw in raw_inputs.items()}
    provenance = {
        "schema": "hepta.hia.current-constructor-native-input-provenance.v2",
        "input_domain": selected["profile"],
        "post_release_report": dict(expected["post_release_report"]),
        "publication_report": dict(expected["publication_report"]), "cold_report": dict(expected["cold_report"]),
        "compiler_generations": [dict(expected["compiler"]) for _ in range(3)],
        "source_builder": dict(expected["source_builder"]),
        "native_source_count": selected["native_sources"], "native_source_domain_matches_current": True,
        "actual_retained_supplier_source": post["source"],
        "actual_retained_supplier_identity": dict(selected["source"]),
        "old_seed_report_used": False, "new_cold_run_claimed": False,
        "default_public_both_profiles_qualified": False,
        "whole_current_release_qualification_transferred": False,
    }
    check_provenance(provenance, identities)
    return compiler, builder, identities, provenance


def check_provenance(provenance, inputs, *, native_contract=None):
    require(type(provenance) is dict, "complete native input provenance required")
    selected = _supplier_profile(provenance.get("input_domain"))
    expected = selected["inputs"]
    require(type(inputs) is dict and inputs == expected,
            "complete current native input inventory differs")
    require(type(provenance) is dict and set(provenance) == {
        "schema", "input_domain", "post_release_report", "publication_report", "cold_report",
        "compiler_generations", "source_builder", "native_source_count",
        "native_source_domain_matches_current", "actual_retained_supplier_source",
        "actual_retained_supplier_identity", "old_seed_report_used", "new_cold_run_claimed",
        "default_public_both_profiles_qualified", "whole_current_release_qualification_transferred"}
        and provenance["schema"] == "hepta.hia.current-constructor-native-input-provenance.v2"
        and provenance["input_domain"] == selected["profile"]
        and provenance["post_release_report"] == expected["post_release_report"]
        and provenance["publication_report"] == expected["publication_report"]
        and provenance["cold_report"] == expected["cold_report"]
        and provenance["compiler_generations"] == [expected["compiler"]] * 3
        and provenance["source_builder"] == expected["source_builder"]
        and provenance["native_source_count"] == selected["native_sources"]
        and provenance["native_source_domain_matches_current"] is True
        and provenance["actual_retained_supplier_identity"] == selected["source"]
        and type(provenance["actual_retained_supplier_source"]) is str
        and Path(provenance["actual_retained_supplier_source"]).is_absolute()
        and all(provenance[name] is False for name in (
            "old_seed_report_used", "new_cold_run_claimed",
            "default_public_both_profiles_qualified", "whole_current_release_qualification_transferred")),
        "complete current native input provenance changed")
    if native_contract is not None:
        require(type(native_contract) is dict
                and {"authority_paths", "source_files", "source_profile",
                     "normal_source_domain_check_passed"} <= set(native_contract)
                and native_contract["authority_paths"] == selected["native_sources"]
                and native_contract["source_files"] == selected["cold_sources"]
                and native_contract["source_profile"] == selected["source_profile"]
                and native_contract["normal_source_domain_check_passed"] is True,
                "retained supplier profile is not the actual captured native source domain")
    return True
