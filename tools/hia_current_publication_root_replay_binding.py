"""Bind the four current publication-root sources and complete observations.

The retained component/root reports provide exact expected observations. They
remain historical evidence. Only a new physical run can observe the current
source; source relationships and a serialized receipt grant no execution or
whole-release authority.
"""
from __future__ import annotations

from copy import deepcopy
import gzip
import json
import os
from pathlib import Path
import stat

from tools import hia_current_publication_root_release as release

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_publication_root_replay_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
OBSERVER = "tools/verify_hia_current_publication_root_release.py"
COMPONENT_REPORT = "docs/hia_prepare_compiler_release_evidence/physical-current-graphs.json.gz"
COMPONENT_REPORT_PIN = {"bytes": 97163,
    "sha256": "a5f1afda140657ad32843eb207d82128384534317aa3438362d5bedec976aed0"}
COMPONENT_CONSTRUCTOR = "tools/build_hia_current_prepare_products.py"
COMPONENT_CONSTRUCTOR_PIN = {"bytes": 12990,
    "sha256": "b4c939816066a540de64710f3a2534e8cf43ea368832a9bbb76165fb4b17c4c1"}
SEED_PIN = {"bytes": 771867,
    "sha256": "56cd02fb9d93b36eefcf4a3e0bfa6a8d2179577f297be6330190125ddb0b6e2e"}
SCHEMA = "hepta.hia.current-publication-root-release-physical-replay.v1"
SCOPE = "COMPLETE_CURRENT_PHYSICAL_ROOT_AND_COMPONENT_CONSTRUCTION"
STAGES = ("generation_prepare", "generation_sidecar", "generation_root")
SHAPES = {"generation_prepare": (768, 246), "generation_sidecar": (1250, 392),
          "generation_root": (1867, 578)}
PRODUCTS = {**release.previous.constructor.PRODUCTS,
            release.previous.PRODUCT: release.previous.PRODUCT_PIN}
FALSE_CLAIMS = ("source_modified", "historical_source_substitutions",
    "historical_qualification_transferred", "whole_cold_qualified",
    "whole_release_qualified", "same_installation_qualified",
    "native_recipe_qualification_claimed", "production_activated",
    "serialized_evidence_is_execution_authority")
require, pin, canonical = release.require, release.pin, release.canonical


def _physical_read(path):
    """Capture complete owned bytes and all nine descriptor identity fields."""
    before = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode)
            and before.st_nlink == 1 and before.st_uid == os.geteuid()
            and 0 <= before.st_size <= 64 << 20,
            "current root input is not a bounded owned single-link file")
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
              'st_size', 'st_mtime_ns', 'st_ctime_ns')
    stamp = lambda info: tuple(getattr(info, name) for name in fields)
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(before.st_size + 1)
        after = os.fstat(stream.fileno())
    require(len(raw) == before.st_size
            and stamp(before) == stamp(opened) == stamp(after) == stamp(path.lstat()),
            "complete root bytes or descriptor identity changed during capture")
    return raw, stamp(before)


def graph_path(stage):
    require(stage in STAGES, "unregistered current physical graph stage")
    return "examples/hia_bootstrap/release_stage_" + stage + ".hiastd"


def _complete_observation(row, stage, graph, product):
    nodes, comparisons = SHAPES[stage]
    require(type(row) is dict and row["graph"] == pin(graph)
            and row["nodes"] == nodes and row["original_publications"] == 1
            and row["literal_edits"] == [] and row["publications"] == product
            and row["native_recipe_qualification_claimed"] is False,
            "complete physical graph observation differs: " + stage)
    required_nodes = [(index, list(args)) for index, (op, handle, args, payload)
                      in enumerate(release.parse_graph(graph)[1]) if op == 8]
    rows = row["comparisons"]
    require(type(rows) is list and len(rows) == comparisons == len(required_nodes)
            and [(item["node"], item["args"]) for item in rows] == required_nodes
            and all(item["matched"] is True and item["left"] == item["right"] for item in rows),
            "every original ordered physical graph comparison is required: " + stage)


class RootInputs:
    """Keep current physical bytes and explicit historical comparison buffers."""

    def __init__(self, read=None):
        self.take = (lambda name: (ROOT / name).read_bytes()) if read is None else read
        self.captures = {}
        self.physical_stamps = {}
        require(self.read(SELF) == EXECUTED_SOURCE, "executing current-root binding differs")
        self.read(OBSERVER)
        require(pin(self.read(COMPONENT_CONSTRUCTOR)) == COMPONENT_CONSTRUCTOR_PIN,
                "complete original component constructor changed")
        self.previous, self.historical_root = release.predecessors(self.read)
        self.current = {name: self.read(name) for name in release.NATIVE_PATHS}
        require(set(self.current) == set(self.previous) == set(release.NATIVE_PATHS)
                and len(self.current) == 4, "four complete current root source relations required")
        self._current, self._previous = dict(self.current), dict(self.previous)
        self.expected = self._expected_observations()
        self._expected_bytes = canonical(self.expected)
        self._call_bytes = canonical(self.native_call_controls)
        self.verify()

    def read(self, name):
        require(type(name) is str and name and not name.startswith("/")
                and ".." not in Path(name).parts and "\\" not in name
                and Path(name).as_posix() == name,
                "bounded current source name required")
        raw, identity = _physical_read(ROOT / name)
        selected = self.take(name)
        require(type(selected) is bytes and selected == raw,
                "current-root callback differs from actual source bytes: " + name)
        require(self.physical_stamps.setdefault(name, identity) == identity,
                "current root physical source identity changed: " + name)
        require(name not in self.captures or self.captures[name] == raw,
                "complete current root input changed: " + name)
        self.captures[name] = raw
        return raw

    def _expected_observations(self):
        # The immutable old record supplies controls, never current source or
        # execution authority. Every dependency is re-executed by the new run.
        packed = self.read(COMPONENT_REPORT)
        require(pin(packed) == COMPONENT_REPORT_PIN, "complete historical component record differs")
        raw = gzip.decompress(packed)
        require(pin(raw) == release.previous.constructor.INPUT_REPORT_PIN,
                "complete expanded historical component record differs")
        record = json.loads(raw)
        require(canonical(record) == raw
                and record["schema"] == "hepta.hia.current-prepare-production-graph-replay.v1"
                and record["scope"] == "COMPLETE_CURRENT_PHYSICAL_COMPONENT_CONSTRUCTION"
                and record["source_before"] == record["source_after"] == release.previous.constructor.INPUT_SOURCE
                and record["passed"] is True
                and record["whole_release_qualified"] is False,
                "historical component control identity or scope differs")
        self.component_control = {"compressed": COMPONENT_REPORT_PIN, "expanded": pin(raw),
                                  "source": deepcopy(record["source_before"])}
        require(len(record["native_calls"]) == 104
                and len(self.historical_root["native_calls"]) == 264,
                "complete historical native-call control domains differ")
        controls = deepcopy(record["native_calls"] + self.historical_root["native_calls"])
        labels = {stage + ":physical-strict-" + str(run) + ":":
                    "current-release-" + stage + "-" + str(run) + ":"
                  for stage in STAGES[:2] for run in (1, 2)}
        labels.update({"physical-root-strict-" + str(run) + ":":
                       "current-release-generation_root-" + str(run) + ":" for run in (1, 2)})
        for ordinal, call in enumerate(controls):
            call["ordinal"] = ordinal
            call.pop("elapsed_seconds")
            old_label = call["label"]
            prefixes = [prefix for prefix in labels if old_label.startswith(prefix)]
            require(len(prefixes) == 1 or (not prefixes and old_label.startswith("dependency:")),
                    "unregistered complete historical native-call label")
            if prefixes:
                call["label"] = labels[prefixes[0]] + old_label.removeprefix(prefixes[0])
        self.native_call_controls = controls
        result = {}
        for stage in STAGES[:2]:
            rows = record["strict_replays"][stage]
            require(len(rows) == 2 and rows[0] == rows[1],
                    "complete historical dependency replays differ")
            row = deepcopy(rows[0])
            product_name = {"generation_prepare": "hia-generation-prepare.so",
                            "generation_sidecar": "hia-generation-sidecar-component.so"}[stage]
            _complete_observation(row, stage, self.read(graph_path(stage)),
                                  {product_name: PRODUCTS[product_name]})
            result[stage] = row

        old = self.historical_root["strict_replays"]
        require(len(old) == 2 and old[0] == old[1], "complete historical root replays differ")
        original = old[0]
        expected = deepcopy(original)
        expected["graph"] = pin(self.current[release.previous.GRAPH])
        metadata = self.current[release.METADATA]
        before, after = release.METADATA_BEFORE, pin(metadata)
        edits = ((1863, [1279, 1280], bytes.fromhex(before["sha256"]), bytes.fromhex(after["sha256"])),
                 (1866, [1281, 1282], before["bytes"].to_bytes(8, "little"), after["bytes"].to_bytes(8, "little")))
        for node, args, old_value, new_value in edits:
            matches = [item for item in expected["comparisons"] if item["node"] == node]
            require(len(matches) == 1 and matches[0] == {"node": node, "args": args,
                "matched": True, "left": pin(old_value), "right": pin(old_value)},
                "complete original metadata comparison differs")
            matches[0].update(left=pin(new_value), right=pin(new_value))
        restored = deepcopy(expected)
        restored["graph"] = original["graph"]
        for node, args, old_value, new_value in edits:
            row = next(item for item in restored["comparisons"] if item["node"] == node)
            row.update(left=pin(old_value), right=pin(old_value))
        require(restored == original, "complete expected root observation inverse differs")
        _complete_observation(expected, STAGES[-1], self.current[release.previous.GRAPH],
                              {release.previous.PRODUCT: PRODUCTS[release.previous.PRODUCT]})
        result[STAGES[-1]] = expected
        return result

    def verify(self):
        require(self.current == self._current and self.previous == self._previous
                and canonical(self.expected) == self._expected_bytes
                and canonical(self.native_call_controls) == self._call_bytes
                and set(self.physical_stamps) == set(self.captures),
                "current-root relation or expected observation changed")
        for name, raw in tuple(self.captures.items()):
            actual, identity = _physical_read(ROOT / name)
            require(self.take(name) == raw == actual
                    and self.physical_stamps[name] == identity,
                    "terminal current-root source changed: " + name)

    def check_observation(self, stage, row):
        self.verify()
        require(stage in self.expected and row == self.expected[stage],
                "complete current physical observation differs: " + stage)
        return True

    def check_native_calls(self, calls):
        """Require every ordered native image, argument and complete I/O pin."""
        self.verify()
        require(type(calls) is list and len(calls) == len(self.native_call_controls) == 368
                and all(type(call) is dict and "elapsed_seconds" in call for call in calls),
                "all 368 complete ordered native calls are required")
        observed = [{key: value for key, value in call.items() if key != "elapsed_seconds"}
                    for call in calls]
        require(observed == self.native_call_controls,
                "complete ordered current native image, arguments or I/O differ")
        return True

    def record(self):
        self.verify()
        return {"schema": "hepta.hia.current-publication-root-source-binding.v1",
            "relations": {name: {"actual_current": pin(self.current[name]),
                                  "historical_predecessor": pin(self.previous[name])}
                          for name in release.NATIVE_PATHS},
            "complete_source_edges": 4, "complete_graph_literal_changes": 28,
            "component_control": deepcopy(self.component_control),
            "root_control_source": deepcopy(release.SOURCE_STATE),
            "native_execution_claimed": False, "historical_qualification_transferred": False,
            "whole_release_qualified": False, "serialized_evidence_is_execution_authority": False}


def consume_replay(report, *, expected_source, product_bytes, read=None):
    """Read component evidence for exact current bytes; never permit execution."""
    inputs = RootInputs(read)
    require(type(report) is dict and report.get("schema") == SCHEMA and report.get("scope") == SCOPE
            and report.get("passed") is True
            and report.get("source_before") == report.get("source_after") == expected_source
            and type(expected_source) is dict and set(expected_source) == {"commit", "tree"}
            and report.get("source_binding") == inputs.record(),
            "current physical replay source or complete source binding differs")
    require(all(report.get(name) is False for name in FALSE_CLAIMS)
            and report.get("candidate_source_overrides") == {}
            and report.get("component_inputs_rebuilt") is True
            and report.get("complete_captured_inputs_unchanged") is True
            and report.get("complete_current_graph_replays_identical") is True
            and report.get("complete_source_author_inverses_verified") is True,
            "physical component evidence cannot broaden its authority or skip current execution")
    require(report.get("observer") == pin(inputs.read(OBSERVER))
            and report.get("binding") == pin(inputs.read(SELF))
            and report.get("retained_constructor") == release.previous.constructor.ENGINE_PIN
            and report.get("component_constructor") == COMPONENT_CONSTRUCTOR_PIN
            and report.get("inputs") == {"compiler": release.previous.constructor.engine.COMPILER_PIN,
                                         "source_builder": release.previous.constructor.engine.BUILDER_PIN,
                                         "seed_report": SEED_PIN},
            "current replay observer or native input identity differs")
    require(type(report.get("strict_replays")) is dict and set(report["strict_replays"]) == set(STAGES),
            "all three complete current physical stages are required")
    for stage in STAGES:
        rows = report["strict_replays"][stage]
        require(type(rows) is list and len(rows) == 2 and rows[0] == rows[1],
                "two complete actual replays are required: " + stage)
        for row in rows:
            inputs.check_observation(stage, row)
    require(type(product_bytes) is dict and set(product_bytes) == set(PRODUCTS)
            and {name: pin(raw) for name, raw in product_bytes.items()} == PRODUCTS
            and report.get("current_products") == PRODUCTS,
            "actual complete physical products differ")
    require(report.get("budget_seconds") == 1830 and report.get("per_native_call_seconds") == 120
            and type(report.get("elapsed_seconds")) in (int, float)
            and 0 < report["elapsed_seconds"] < 1830,
            "original complete current construction budget differs")
    calls = report.get("native_calls")
    inputs.check_native_calls(calls)
    for ordinal, call in enumerate(calls):
        require(call["ordinal"] == ordinal and call["returncode"] == 0 and call["stderr"] == pin(b"")
                and call["sealed_memfd"] is True and call["environment"] == {"PATH": ""}
                and call["per_call_limit_seconds"] == 120 and 0 <= call["elapsed_seconds"] < 120,
                "complete actual current native call differs")
    current_sources = report.get("source_inputs")
    require(type(current_sources) is dict and set(inputs.captures) <= set(current_sources),
            "complete current physical source capture is missing")
    require(report.get("source_root") == str(ROOT) and type(report.get("input_captures")) is dict,
            "current physical source root or capture domain differs")
    captured = {Path(name).relative_to(ROOT).as_posix(): row
                for name, row in report["input_captures"].items() if Path(name).is_relative_to(ROOT)}
    require(set(captured) == set(current_sources), "current relative/physical capture domains differ")
    for name, identity in current_sources.items():
        row = captured[name]
        require(pin(inputs.read(name)) == identity == {key: row[key] for key in ("bytes", "sha256")}
                and row["physical_stamp"] == list(inputs.physical_stamps[name])
                and len(row["physical_stamp"]) == 9 and row["physical_stamp"][5] == 1
                and row["physical_stamp"][6] == row["bytes"],
                "replay does not describe the current source: " + name)
    require(release.previous.constructor.source_state(expected_source["commit"]) == expected_source,
            "current replay consumer does not have the complete clean declared source")
    inputs.verify()
    return {"schema": "hepta.hia.current-publication-root-replay-consumption.v1",
            "source": deepcopy(expected_source), "products": deepcopy(PRODUCTS),
            "complete_physical_component_evidence_checked": True,
            "whole_release_qualified": False, "production_activated": False,
            "serialized_evidence_is_execution_authority": False}
