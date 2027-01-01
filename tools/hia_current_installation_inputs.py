"""Public preparation of the current 201-member / 21-prelude / 17-stage inputs.

This is a new orchestrator of canonical public readers and authors. It does not
replay a private historical runner. Its three preparation phases execute under
separate original 180/+3 owners. Each phase has its own 570-second outer limit;
there is no combined three-phase 570-second claim. These phases do
not execute either native installation owner and do not grant normal-source,
installation, Runtime, device, recovery, or release qualification.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_current_release_source_view as sv

SCHEMA = "hepta.hia.public-current-installation-inputs.v1"
COMMON_SCHEMA = "hepta.hia.public-current-installation-common.v1"
COMMON_SCHEMA_V2 = "hepta.hia.public-current-installation-common.v2"
PHASES = ("prepared8", "source27", "dynamic21")
GROUPS = ("store", "prerequisites", "mcp", "nominal", "safe", "core", "typed", "service")
STAGES = ("helpers", "report", "execution_observation", "core_lowering",
          "core_emitter", "byte_wrapper", "machine_object", "profile", "identity",
          "read", "readonly", "native", "evaluate_replay", "evaluate_intake",
          "evaluate_full", "entry", "service_slot_lease")
BOOT = "examples/hia_bootstrap/"
AUTHOR_METADATA = "metadata/current-installation-source-author.json"
SCOPE = {
    "new_public_executor": True,
    "private_historical_runner_replayed": False,
    "normal_source19_qualified": False,
    "native_installation_executed": False,
    "complete_201_17_installation_qualified": False,
    "runtime_or_device_qualified": False,
    "final_tuple": None,
}

def require(value, message):
    if not value:
        raise ValueError(message)

def exact(value, keys, message):
    require(type(value) is dict and set(value) == set(keys), message)

def deadline_remaining(deadline_ns, maximum=180):
    require(type(deadline_ns) is int and deadline_ns > 0, "actual owner deadline required")
    remaining = (deadline_ns - time.monotonic_ns()) / 1e9
    require(remaining > 0, "original qualification deadline expired")
    return min(maximum, remaining)

def same_common(left, right):
    require(sv.same(left, right), "complete current input binding changed")

def checked_parent_identity(expected):
    """Admit the complete ordered parent list only under explicit common v2."""
    exact(expected, {"head", "tree", "parents"},
          "explicit published commit/tree/complete ordered parents required")
    parents = expected["parents"]
    require(sv.hexadecimal(expected["head"], 40) and sv.hexadecimal(expected["tree"], 40)
            and type(parents) is list and parents
            and all(sv.hexadecimal(parent, 40) for parent in parents)
            and len(set(parents)) == len(parents) and expected["head"] not in parents,
            "published ordered parent identity is absent or malformed")
    return parents

def admit_ordered_parents(header, expected):
    parents = checked_parent_identity(expected)
    observed = [line for line in header if line.startswith(b"parent ")]
    require(observed == [("parent " + parent).encode("ascii") for parent in parents],
            "raw commit complete ordered parents differ")

def checked_common_shape(value):
    exact(value, {"schema", "context", "expected_core", "compiler", "cold_report",
                  "tools", "environment"}, "closed current common input required")
    expected = value["expected_core"]
    if value["schema"] == COMMON_SCHEMA:
        exact(expected, {"head", "tree", "parent"}, "explicit published commit/tree/sole parent required")
        require(all(sv.hexadecimal(expected[k], 40) for k in expected)
                and expected["head"] != expected["parent"], "published identity is absent or malformed")
    else:
        require(value["schema"] == COMMON_SCHEMA_V2, "current common input schema differs")
        checked_parent_identity(expected)
    for key in ("context", "compiler", "cold_report"):
        sv.checked_pin(value[key], empty=False)
    require(type(value["tools"]) is dict and "python" in value["tools"], "explicit selected Python required")
    for name, ref in value["tools"].items():
        require(type(name) is str and re.fullmatch(r"[A-Za-z0-9_.-]+", name),
                "plain tool role required")
        sv.checked_pin(ref, empty=False)
    env = value["environment"]
    require(type(env) is dict and all(type(k) is str and type(v) is str and k
            and "=" not in k and "\0" not in k + v for k, v in env.items()),
            "explicit shell-free environment required")
    require(env.get("GIT_OPTIONAL_LOCKS") == "0" and env.get("PYTHONDONTWRITEBYTECODE") == "1"
            and env.get("HOME") == os.environ.get("HOME") and env.get("HOME")
            and not any(k in env for k in ("PYTHONHOME", "PYTHONPATH")),
            "actual HOME and original isolated-author environment required")
    return value

def checked_stage_order(order, expected):
    require(type(order) is list and len(order) == 21 and len(set(order)) == 21,
            "exactly twenty-one distinct explicit prelude stages required")
    require(set(order) == set(expected) and len(set(expected)) == 21,
            "selected prelude stage domain differs")
    for name in order:
        sv.relative(name)
    return order

class Binding:
    """Keep whole Core/Git, original inputs and every live reader until finally."""
    def __init__(self, common):
        checked_common_shape(common)
        self.common = common
        self.capture = sv.Capture()
        self.core = None
        self.observers = []
        self.context = None
        self.cold = None
        self.cold_reader = None
        self.cold_relation = None
    def admit(self):
        common = self.common
        self.context = sv.document(self.capture.pinned(common["context"]))
        self.core = sv.capture_core(self.context)
        identity = self.context["core"]
        expected = common["expected_core"]
        require(self.core.root == ROOT and identity["head"] == expected["head"]
                and identity["tree"] == expected["tree"], "selected Core differs from explicit publication")
        raw = self.capture.pinned(identity["raw_commit"])
        header = raw.split(b"\n\n", 1)[0].splitlines()
        if common["schema"] == COMMON_SCHEMA:
            require([x[7:].decode("ascii") for x in header if x.startswith(b"parent ")]
                    == [expected["parent"]], "raw commit has another or multiple parent")
        else:
            admit_ordered_parents(header, expected)
        for role, ref in common["tools"].items():
            self.capture.pinned_tool(role, ref)
        require(sv.canonical(common["tools"]["python"]["path"])
                == Path(sys.executable).resolve(strict=True), "actual Python role differs")
        products = self.module("tools.hia_current_worker_products")
        require(products.compiler_api.ROOT == ROOT, "cold reader belongs to another Core")
        self.cold_reader = self.module("tools.build_hia_json_preflight")
        require(self.cold_reader.ROOT == ROOT, "cold reader source root differs")
        self.cold = self.cold_reader.admit_cold_build(self.capture.pinned(common["compiler"]),
                                                     self.capture.pinned(common["cold_report"]))
        require(type(self.cold) is dict and self.cold
                and all(name in self.core.rows and digest == self.core.rows[name]["sha256"]
                        for name, digest in self.cold.items()),
                "complete cold source map differs from selected published Core rows")
        self.cold_relation = {
            "selected_core": common["expected_core"], "cold_report": common["cold_report"],
            "compiler": common["compiler"], "source_manifest": self.cold,
            "source_manifest_count": len(self.cold), "all_members_equal_selected_core_rows": True,
            "raw_cold_report_contains_git_head": False,
            "normal_source_or_cold_execution_origin_qualified": False,
        }
    def cold_recheck(self):
        if self.cold is not None:
            actual = self.cold_reader.admit_cold_build(
                self.capture.pinned(self.common["compiler"]),
                self.capture.pinned(self.common["cold_report"]))
            require(sv.same(actual, self.cold)
                    and all(name in self.core.rows and digest == self.core.rows[name]["sha256"]
                            for name, digest in actual.items()),
                    "complete cold/current-source/selected-row relation changed")
    def module(self, name):
        return sv.actual_module(self.core, self.capture, name)
    def observe(self, label, object_):
        self.observers.append((label, object_))
        return object_
    def close(self):
        errors = []
        for name, action in [
            *[(name, obj.recheck) for name, obj in self.observers],
            ("complete cold and selected Core source", self.cold_recheck),
            ("complete Core/Git", self.core.recheck if self.core is not None else lambda: None),
            ("complete captured inputs", self.capture.close),
        ]:
            try:
                action()
            except BaseException as error:
                errors.append({"domain": name, "error": repr(error)})
        return errors
    def author(self, name, arguments, outputs, inputs, output, deadline_ns):
        return self.authors([(name, arguments, outputs, inputs, output)], deadline_ns)[0]

    def authors(self, requests, deadline_ns):
        """Keep every original author and readmission in separate output roots."""
        require(type(requests) is list and 1 <= len(requests) <= 8,
                "bounded independent author requests required")
        roots = [sv.canonical(request[4], fresh=True) for request in requests]
        require(len(set(roots)) == len(roots) and all(
                not left.is_relative_to(right) for left in roots for right in roots if left != right),
                "independent author output roots overlap")
        calls = []
        for name, arguments, outputs, inputs, output in requests:
            self.module(name[:-3].replace("/", "."))
            spec = {
                "schema": sv.AUTHOR_INPUT_SCHEMA, "context": self.context, "author": name,
                "argv": sv.isolated_author_command(self.common["tools"]["python"]["path"],
                                                   ROOT, name, list(arguments)),
                "env": self.common["environment"], "cwd": str(ROOT),
                "qualification_seconds": deadline_remaining(deadline_ns),
                "cleanup_seconds": 3, "inputs": inputs, "outputs": outputs,
                "tools": self.common["tools"],
            }
            calls.append((sv.run_recipe_author, (spec, output), {}))
        admitted = [None] * len(requests)
        def retain(index, original):
            report, reference = original
            current = sv.admit_recipe_author(reference, self.context, core=self.core)
            require(sv.same(current.report, report), "whole author readmission differs")
            request = requests[index]
            self.observe(request[0] + ":" + str(request[4]), current)
            admitted[index] = current
        sv.independent_calls(calls, observe=retain)
        return admitted


def independent_output(path):
    path = sv.canonical(path, fresh=True)
    require(not path.is_relative_to(ROOT) and not ROOT.is_relative_to(path),
            "new output overlaps immutable Core")
    return path

def author_outputs(output, logical_names):
    require(type(logical_names) in (list, tuple) and logical_names
            and len(logical_names) == len(set(logical_names)), "complete distinct logical outputs required")
    names = [Path(p).name for p in logical_names]
    require(len(names) == len(set(names)), "actual author output basenames collide")
    for name in logical_names:
        sv.relative(name)
    return {name: str(output / "products" / Path(name).name) for name in logical_names}

def _prepare_product(kind, select, prepare, admit, old_style, context, cfg,
                     compiler, cold_report, output, deadline_ns):
    """Return the live originals even when a later preparation step fails."""
    selected = admitted = report = reference = error = None
    try:
        deadline_remaining(deadline_ns)
        require(type(cfg) is dict and sv.same(cfg.get("compiler"), compiler)
                and sv.same(cfg.get("cold_report"), cold_report),
                "producer uses another compiler or cold report: " + kind)
        selected = select(kind, context, cfg)
        report, reference = (prepare(selected, output) if old_style
                             else prepare(kind, selected, output))
        admitted = admit(reference, context)
    except BaseException as failure:
        error = failure
    return selected, report, reference, admitted, error

def prepare_eight(binding, spec, output, deadline_ns):
    exact(spec, {"schema", "phase", "common", "producer_configurations"},
          "closed eight-product preparation request required")
    configs = spec["producer_configurations"]
    exact(configs, GROUPS, "all eight original producer configurations are required")
    old = binding.module("tools.hia_current_worker_prepared_inputs")
    new = binding.module("tools.hia_current_worker_remaining_inputs")
    require(old.KINDS == GROUPS[:3] and new.KINDS == GROUPS[3:],
            "canonical three-plus-five producer domain changed")
    result = {}
    calls = []
    for kind in GROUPS:
        module = old if kind in old.KINDS else new
        calls.append((_prepare_product, (kind, module.select, module.prepare, module.admit_prepared,
            module is old, binding.context, configs[kind], binding.common["compiler"],
            binding.common["cold_report"], output / kind, deadline_ns), {}))
    def retain(index, original):
        kind = GROUPS[index]
        selected, report, reference, admitted, error = original
        if selected is not None:
            binding.observe("actual producer " + kind, selected)
        if error is not None:
            raise error
        require(sv.same(admitted.reference, reference) and sv.same(admitted.report, report),
                "complete prepared report differs after original reader: " + kind)
        binding.observe("prepared " + kind, admitted)
        result[kind] = reference
    sv.independent_calls(calls, observe=retain)
    require(len(result) == 8, "eight actual prepared groups required")
    return {"prepared_inputs": result, "prepared_groups": 8, "prepared_stages": 16}

def source27_paths(binding):
    author = binding.module("tools.generate_hia_worker_install_recipes")
    frontend = binding.module("tools.hia_current_worker_continuation_frontend")
    declarations = binding.module("tools.hia_worker_installation_declarations")
    require(tuple(author.STAGES) == STAGES, "original seventeen installation stages changed")
    declarations.protocol("03")
    paths = [author.SOURCE_PATH, author.TABLE_PATH, frontend.SOURCE_PATH,
             author.IDENTITY_SOURCE_PATH, author.IDENTITY_TABLE_PATH,
             *(author.CAPSULE_SOURCE_PATHS[k] for k in author.KINDS if k != "evaluate-full"),
             *(author.recipe_path("03", k) for k in STAGES)]
    require(len(paths) == len(set(paths)) == 27 and not set(paths).intersection(binding.core.rows),
            "complete twenty-seven dynamic outputs must not shadow Core")
    for name in paths:
        sv.relative(name)
    return author, tuple(paths)

def admit_source27(binding, reference):
    author_module, paths = source27_paths(binding)
    admission = sv.admit_recipe_author(reference, binding.context, core=binding.core)
    binding.observe("source27 actual source author", admission)
    original = admission.report
    expected_names = set(paths) | {AUTHOR_METADATA}
    require(original["input"]["author"] == "tools/generate_hia_worker_install_recipes.py"
            and set(original["outputs"]) == expected_names, "exact source27 author/output domain required")
    arguments = sv.flag_arguments(sv.checked_author_arguments(
        original["input"]["argv"], original["input"]["tools"]["python"]["path"],
        ROOT, original["input"]["author"]))
    destinations = {str(Path(ref["path"]).parent) for ref in original["outputs"].values()}
    require(len(destinations) == 1, "one complete source27 products directory required")
    directory = destinations.pop()
    require(arguments == {"--context": binding.common["context"]["path"], "--output": directory},
            "source27 author did not consume the exact current context")
    require(binding.common["context"] in list(original["input"]["inputs"].values()),
            "source27 original author did not capture complete context bytes")
    metadata = original["outputs"][AUTHOR_METADATA]
    require(metadata["path"] == str(Path(directory) / "REPORT.json"), "source27 metadata path differs")
    report = sv.document(binding.capture.pinned(metadata))
    require(report.get("schema") == author_module.SCHEMA and report.get("owner_protocol") == "HIAWOP03"
            and report.get("recipe_protocol") == "HIASTD01"
            and sv.same(report.get("core"), binding.context["core"])
            and report.get("context_sha256") == binding.common["context"]["sha256"],
            "source27 complete report belongs to another source/protocol")
    require(type(report.get("products")) is dict and set(report["products"]) == set(paths),
            "source27 report omitted or added a product")
    for name in paths:
        ref = original["outputs"][name]
        require(ref["path"] == str(Path(directory) / Path(name).name),
                "source27 product left its fixed basename slot")
        raw = binding.capture.pinned(ref)
        require(report["products"][name] == {"bytes": len(raw), "sha256": sv.digest(raw)},
                "source27 product differs from complete source report")
    relation = report.get("source_capture_relation")
    require(type(relation) is dict and relation.get("missing") == {}
            and len(report.get("stages", [])) == 17
            and [row.get("kind") for row in report["stages"]] == list(STAGES),
            "current seventeen stages or complete source capture relation differ")
    decoder = binding.module("tools.hia_worker_install_recipe_admission")
    available_sources = set(relation.get("native_source_paths", [])) | set(paths)
    for row in report["stages"]:
        name = author_module.recipe_path("03", row["kind"])
        raw = binding.capture.pinned(original["outputs"][name])
        decoded = decoder.decode_installation_recipe(raw)
        captures = sorted({name for _, name in decoded["captures"]})
        require(row["path"] == name and row["bytes"] == len(raw) and row["sha256"] == sv.digest(raw)
                and row["source_paths"] == captures and set(captures) <= available_sources
                and row["imports"] == list(decoded["imports"])
                and row["outputs"] == list(decoded["outputs"])
                and not decoded["remaining_handles"],
                "complete decoded installation recipe differs: " + row["kind"])
    admission.recheck()
    return admission, report

def prepare_source27(binding, spec, output, deadline_ns):
    exact(spec, {"schema", "phase", "common"}, "closed source27 preparation request required")
    _, paths = source27_paths(binding)
    author_output = output / "source27-author"
    outputs = author_outputs(author_output, paths)
    outputs[AUTHOR_METADATA] = str(author_output / "products" / "REPORT.json")
    admission = binding.author("tools/generate_hia_worker_install_recipes.py",
        ["--context", binding.common["context"]["path"],
         "--output", str(author_output / "products")], outputs,
        {"context.json": binding.common["context"]}, author_output, deadline_ns)
    checked, report = admit_source27(binding, admission.reference)
    return {"source_author": checked.reference, "source_author_metadata": checked.report["outputs"][AUTHOR_METADATA],
            "source_outputs": {name: checked.report["outputs"][name] for name in paths},
            "installation_stages": report["stages"], "source_capture_relation": report["source_capture_relation"],
            "source_outputs_count": 27, "author_product_files": 28}

def admit_eight(binding, references):
    exact(references, GROUPS, "all eight prepared manifest references are required")
    old = binding.module("tools.hia_current_worker_prepared_inputs")
    new = binding.module("tools.hia_current_worker_remaining_inputs")
    result = {}
    readers = [(kind, old if kind in old.KINDS else new) for kind in GROUPS]
    def retain(index, admitted):
        kind, module = readers[index]
        report = admitted.report
        require(report["kind"] == kind, "prepared kind/reference mapping differs")
        configuration = report if module is old else report["producer_config"]
        require(sv.same(configuration["compiler"], binding.common["compiler"])
                and sv.same(configuration["cold_report"], binding.common["cold_report"]),
                "prepared products use another actual compiler/cold pair")
        binding.observe("original prepared " + kind, admitted)
        result[kind] = admitted
    sv.independent_calls([(module.admit_prepared, (references[kind], binding.context), {})
                          for kind, module in readers], observe=retain)
    return result

def prepare_dynamic21(binding, spec, output, deadline_ns):
    exact(spec, {"schema", "phase", "common", "prepared_inputs", "source27_author",
                 "stage_order", "additional_core_paths"}, "closed dynamic21 request required")
    prepared = admit_eight(binding, spec["prepared_inputs"])
    installation, installation_metadata = admit_source27(binding, spec["source27_author"])
    helper = binding.module("tools.generate_hia_current_worker_helper_prelude")
    collection = binding.module("tools.generate_hia_current_collection_release")
    scalar = binding.module("tools.generate_hia_current_scalar_workspace_release")
    launchers = binding.module("tools.generate_hia_current_worker_launchers")
    extra_stages = (helper.STAGES["helpers"], helper.STAGES["machine-plan"],
                    collection.RECIPE, scalar.RECIPE, launchers.RECIPE)
    prepared_stages = [p for kind in GROUPS for p in prepared[kind].report["stage_paths"]]
    order = checked_stage_order(spec["stage_order"], [*extra_stages, *prepared_stages])
    for kind in GROUPS:
        first, second = prepared[kind].report["stage_paths"]
        require(order.index(second) == order.index(first) + 1,
                "prepared capture must immediately precede its original consumer: " + kind)
    parser = binding.module("tools.hia_release_source_plan")
    plan = {"schema": parser.SCHEMA,
            "member_recipe": BOOT + "current_selected_release_member_sources.tsv",
            "stage_paths": list(order)}
    plan_raw = sv.wire(plan)
    require(parser.parse(plan_raw).document() == plan and len(parser.parse(plan_raw).stage_paths) == 21,
            "canonical selected twenty-one-stage plan differs")
    plan_ref = sv.new_file(output / "SOURCE_PLAN.json", plan_raw, mode=0o600)
    binding.capture.pinned(plan_ref)
    authors = [installation]
    context_input = {"context.json": binding.common["context"]}
    independent_authors = []
    for kind in ("helpers", "machine-plan"):
        destination = output / ("author-" + kind)
        names = tuple(helper.kind_paths(kind).values())
        outputs = author_outputs(destination, names)
        independent_authors.append(("tools/generate_hia_current_worker_helper_prelude.py",
            ["--core-root", str(ROOT), "--kind", kind,
             "--manifest-context", binding.common["context"]["path"],
             "--output-directory", str(destination / "products")],
            outputs, context_input, destination))
    for label, module, name in (
        ("collection", collection, "tools/generate_hia_current_collection_release.py"),
        ("scalar-workspace", scalar, "tools/generate_hia_current_scalar_workspace_release.py"),
        ("launchers", launchers, "tools/generate_hia_current_worker_launchers.py"),
    ):
        destination = output / ("author-" + label)
        outputs = author_outputs(destination, (module.RECIPE,))
        independent_authors.append((name,
            ["--core-root", str(ROOT), "--output", outputs[module.RECIPE]],
            outputs, context_input, destination))
    authors.extend(binding.authors(independent_authors, deadline_ns))
    owner_requests = []
    for role, name, stem in (
        ("release", "tools/generate_hia_release_owner.py", "current_release"),
        ("worker", "tools/generate_hia_worker_install_owner.py", "current_worker_install"),
    ):
        destination = output / ("author-" + role)
        names = tuple(BOOT + stem + "_" + part + ".hepta" for part in ("owner", "dag", "owner_packer"))
        outputs = author_outputs(destination, names)
        owner_requests.append((name,
            ["--source-plan", plan_ref["path"], "--current-core-inventory",
             "--output-stem", stem, "--output-directory", str(destination / "products")],
            outputs, {**context_input, "source-plan.json": plan_ref}, destination))
    owner_admissions = binding.authors(owner_requests, deadline_ns)
    owners = dict(zip(("release", "worker"), owner_admissions, strict=True))
    authors.extend(owner_admissions)
    destination = output / "author-members"
    outputs = author_outputs(destination, (plan["member_recipe"],))
    owner_inputs = {
        **context_input, "source-plan.json": plan_ref,
        "release-author.json": owners["release"].reference,
        "worker-author.json": owners["worker"].reference,
        **owners["release"].report["outputs"],
        **owners["worker"].report["outputs"],
    }
    table = binding.author("tools/generate_hia_current_selected_release_members.py",
        ["--core-root", str(ROOT),
         "--release-output-directory", str(output / "author-release" / "products"),
         "--worker-output-directory", str(output / "author-worker" / "products"),
         "--source-plan", plan_ref["path"], "--output", outputs[plan["member_recipe"]]],
        outputs, owner_inputs, destination, deadline_ns)
    authors.append(table)

    additional = spec["additional_core_paths"]
    require(type(additional) is list and additional == sorted(set(additional))
            and set(additional) <= set(binding.core.rows), "explicit additional Core path domain differs")
    for name in additional:
        sv.relative(name)
    cold_paths = sv.support_paths(binding.capture.read(ROOT / sv.CONTRACT, limit=64 << 20))
    selected_paths = sorted(set(cold_paths) | set(additional))
    source_spec = {
        "schema": sv.INPUT_SCHEMA, "context": binding.context,
        "compiler": binding.common["compiler"], "cold_report": binding.common["cold_report"],
        "source_plan": plan_ref, "core_view_paths": selected_paths,
        "recipe_producers": [author.reference for author in authors],
        "prepared_inputs": [prepared[kind].reference for kind in GROUPS],
    }
    spec_ref = sv.new_file(output / "SOURCE_VIEW_INPUT.json", sv.wire(source_spec), mode=0o600)
    binding.capture.pinned(spec_ref)
    deadline_remaining(deadline_ns)
    report, reference = sv.prepare(source_spec, output / "source-view")
    admission = sv.admit_source_view(reference, binding.context)
    require(sv.same(admission.report, report), "complete source-view report differs after readmission")
    binding.observe("complete current source view", admission)
    relations = report["relations"]
    graph = relations["producer_graph"]
    require(len(graph["initial_products"]) == len(set(graph["initial_products"])) == 201
            and [row["stage"] for row in graph["stages"]] == order
            and len(relations["prepared_stage_pairs"]) == 8
            and report["disabled_invocation"]["ready"] is False,
            "actual 201/21/eight-group source view contract differs")
    chain = relations["owner_member_chain"]
    require(chain["release_author"] == owners["release"].reference
            and chain["worker_author"] == owners["worker"].reference
            and chain["table_author"] == table.reference
            and chain["source_plan"] == plan_ref, "complete dynamic owner/member author chain differs")
    worker_external = sorted(set(installation_metadata["required_initial_products"])
                             - set(graph["all_products"]))
    return {
        "source_view_input": spec_ref, "source_view": reference, "source_plan": plan_ref,
        "recipe_producers": [author.reference for author in authors],
        "dynamic_owner_sources": chain["dynamic_owner_sources"],
        "member_table": chain["member_table"], "initial_member_count": 201,
        "prelude_stage_count": 21, "worker_stage_count": 17,
        "prepared_inputs": spec["prepared_inputs"],
        "source27_author": installation.reference,
        "worker_required_initial_products": installation_metadata["required_initial_products"],
        "worker_owner_supplied_inputs_still_required": worker_external,
        "native_invocation_ready": False,
        "source_profile": "current-native-manifest-v1",
        "execution_protocols": {"release": "HIAOWN01", "worker": "HIAWIN01", "worker_options": "HIAWOP03"},
    }

def validate_phase_shape(spec):
    require(type(spec) is dict and spec.get("schema") == SCHEMA and spec.get("phase") in PHASES,
            "explicit supported preparation phase required")
    checked_common_shape(spec.get("common"))
    fields = {"schema", "phase", "common"}
    if spec["phase"] == "prepared8":
        fields.add("producer_configurations")
        exact(spec.get("producer_configurations"), GROUPS, "complete eight producer domain required")
    elif spec["phase"] == "dynamic21":
        fields |= {"prepared_inputs", "source27_author", "stage_order", "additional_core_paths"}
        exact(spec.get("prepared_inputs"), GROUPS, "complete eight prepared domain required")
        sv.checked_pin(spec.get("source27_author"), empty=False)
        order = spec.get("stage_order")
        require(type(order) is list and len(order) == 21
                and all(type(x) is str for x in order) and len(set(order)) == 21,
                "no historical/default plan: twenty-one explicit stages required")
        for name in order:
            sv.relative(name)
    exact(spec, fields, "unexpected or absent phase input")
    return spec

def prepare_child(spec, output, owner_request, input_path):
    """All generation remains inside the actual original 180-second owner."""
    started = time.monotonic_ns()
    validate_phase_shape(spec)
    request_cap = sv.Capture()
    binding = Binding(spec["common"])
    report = {"schema": SCHEMA, "phase": spec["phase"], "status": "FAIL",
              "input": spec, "result": None, "error": None, "closure": [], **SCOPE}
    deadline_ns = None
    output = independent_output(output)
    output.mkdir(mode=0o700)
    try:
        with sv.independent_processes(enabled=spec["phase"] in ("prepared8", "dynamic21"),
                                      workers=2 if spec["phase"] == "prepared8" else 4):
            try:
                request = sv.document(request_cap.read(owner_request, limit=4 << 20))
                require(request.get("schema") == sv.OWNER_SCHEMA
                        and request.get("qualification_seconds") == 180 and request.get("cleanup_seconds") == 3
                        and type(request.get("started_ns")) is int and request["started_ns"] > 0
                        and request.get("deadline_ns") == request["started_ns"] + 180_000_000_000
                        and request.get("cwd") == str(ROOT)
                        and request.get("env") == spec["common"]["environment"],
                        "actual original 180/+3 preparation owner request required")
                actual_argv = [spec["common"]["tools"]["python"]["path"], "-I", "-B",
                               str(Path(__file__).resolve()), "--child", "--input", str(input_path),
                               "--output", str(output), "--owner-request", str(owner_request)]
                require(request.get("command") == actual_argv
                        and request.get("implementation_sha256") == sv.digest(
                            request_cap.read(ROOT / "tools/hia_selfhost_process_owner.py")),
                        "actual child argv or original owner implementation differs")
                deadline_ns = request["deadline_ns"]
                deadline_remaining(deadline_ns)
                binding.admit()
                handler = {"prepared8": prepare_eight, "source27": prepare_source27,
                           "dynamic21": prepare_dynamic21}[spec["phase"]]
                report["result"] = handler(binding, spec, output, deadline_ns)
                report["status"] = "CURRENT_INPUTS_PREPARED"
            except BaseException as error:
                report["error"] = repr(error)
            finally:
                report["closure"].extend(binding.close())
                try:
                    request_cap.close()
                except BaseException as error:
                    report["closure"].append({"domain": "owner request", "error": repr(error)})
                if report["closure"]:
                    report["status"] = "FAIL"
    except BaseException as error:
        report["status"] = "FAIL"
        if report["error"] is None:
            report["error"] = repr(error)
        report["closure"].append({"domain": "independent process ownership", "error": repr(error)})
    report["elapsed_seconds"] = (time.monotonic_ns() - started) / 1e9
    if deadline_ns is None or time.monotonic_ns() >= deadline_ns:
        report["status"] = "FAIL"
        report["closure"].append({"domain": "owner deadline", "error": "original deadline not established or exhausted"})
    reference = sv.new_file(output / "PREPARATION.json", sv.wire(report), mode=0o600)
    if report["status"] != "CURRENT_INPUTS_PREPARED":
        raise ValueError({"failed_preparation": reference, "error": report["error"], "closure": report["closure"]})
    return report, reference

def run_phase(input_path, output):
    started_ns = time.monotonic_ns()
    whole_deadline_ns = started_ns + 570_000_000_000
    input_cap = sv.Capture()
    binding = None
    created = False
    paths = {}
    originals = {}
    report = {"schema": SCHEMA, "phase": None, "status": "FAIL",
              "input": None, "common": None, "owner_seconds": 180,
              "cleanup_seconds": 3, "whole_seconds": 570,
              "phase_started_ns": started_ns, "phase_deadline_ns": whole_deadline_ns,
              "preflight_completed": False, "owner_returned": None,
              "owner_files": {}, "owner_relation": None, "preparation": None,
              "error": None, "closure": [], **SCOPE}
    try:
        input_path = sv.canonical(input_path)
        raw_input = input_cap.read(input_path, limit=64 << 20)
        report["input"] = sv.pin(raw_input, input_path)
        spec = validate_phase_shape(sv.document(raw_input))
        report.update(phase=spec["phase"], common=spec["common"])
        output = independent_output(output)
        output.mkdir(mode=0o700)
        created = True
        binding = Binding(spec["common"])
        binding.admit()
        paths = {key: str(output / name) for key, name in (
            ("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"),
            ("receipt_path", "owner.json"))}
        request_path = Path(paths["receipt_path"] + ".request.json")
        originals = {**paths, "request": str(request_path),
                     "owner_stdout": paths["receipt_path"] + ".stdout.log",
                     "owner_stderr": paths["receipt_path"] + ".stderr.log"}
        child_output = output / "prepared"
        command = [spec["common"]["tools"]["python"]["path"], "-I", "-B", str(Path(__file__).resolve()),
                   "--child", "--input", str(input_path), "--output", str(child_output),
                   "--owner-request", str(request_path)]
        owner = binding.module("tools.hia_selfhost_process_owner")
        implementation = sv.digest(binding.capture.read(ROOT / "tools/hia_selfhost_process_owner.py"))
        require(owner.QUALIFICATION_SECONDS == 180 and owner.CLEANUP_SECONDS == 3,
                "original preparation owner limits changed")
        report["core_capture"] = sv.new_file(output / "CORE_CAPTURE.json", sv.wire({
            "context": binding.context, "source_before": binding.core.snapshot,
            "git_before": binding.core.git, "cold_selected_source_relation": binding.cold_relation}),
            mode=0o600)
        require(whole_deadline_ns - time.monotonic_ns() >= 183_000_000_000,
                "full original180 plus cleanup3 does not fit remaining phase whole570")
        report["preflight_completed"] = True
        returned = owner.run_owned(command, cwd=ROOT, env=spec["common"]["environment"],
                                   **paths, qualification_seconds=180, cleanup_seconds=3)
        report["owner_returned"] = returned
        for key, path in originals.items():
            raw = input_cap.read(path, limit=64 << 20)
            report["owner_files"][key] = sv.pin(raw, path)
        actual_request = sv.document(input_cap.pinned(report["owner_files"]["request"]))
        require(actual_request["parent_pid"] == os.getpid()
                and actual_request["started_ns"] >= started_ns
                and actual_request["deadline_ns"] + 3_000_000_000 <= whole_deadline_ns,
                "original parent/start or owner-plus-cleanup phase deadline differs")
        report["owner_relation"] = sv.validate_owner(returned,
            input_cap.pinned(report["owner_files"]["request"]),
            input_cap.pinned(report["owner_files"]["receipt_path"]),
            argv=command, cwd=ROOT, env=spec["common"]["environment"],
            seconds=180, cleanup=3, implementation=implementation, paths=paths)
        child_raw = input_cap.read(child_output / "PREPARATION.json", limit=64 << 20)
        child = sv.document(child_raw)
        require(child.get("schema") == SCHEMA and child.get("phase") == spec["phase"]
                and child.get("status") == "CURRENT_INPUTS_PREPARED"
                and child.get("error") is None and child.get("closure") == []
                and sv.same(child.get("input"), spec)
                and all(sv.same(child.get(k), v) for k, v in SCOPE.items()),
                "actual child preparation report differs")
        report["preparation"] = sv.pin(child_raw, child_output / "PREPARATION.json")
        report["result"] = child["result"]
        report["status"] = "PASS_PUBLIC_INPUT_PREPARATION"
    except BaseException as error:
        report["error"] = repr(error)
    finally:
        for key, path in originals.items():
            try:
                if Path(path).exists():
                    raw = input_cap.read(path, limit=64 << 20)
                    report["owner_files"][key] = sv.pin(raw, path)
            except BaseException as error:
                report["closure"].append({"domain": "original owner file " + key, "error": repr(error)})
        if binding is not None:
            report["closure"].extend(binding.close())
        try:
            input_cap.close()
        except BaseException as error:
            report["closure"].append({"domain": "complete explicit inputs", "error": repr(error)})
        if report["closure"]:
            report["status"] = "FAIL"
    captured = {"outer": input_cap.records,
                "common": binding.capture.records if binding is not None else {}}
    if created:
        try:
            report["captured_inputs"] = sv.new_file(output / "CAPTURED_INPUTS.json",
                                                   sv.wire(captured), mode=0o600)
        except BaseException as error:
            report["status"] = "FAIL"
            report["closure"].append({"domain": "capture evidence publication", "error": repr(error)})
    else:
        report["captured_inputs"] = captured
    report["elapsed_seconds"] = (time.monotonic_ns() - started_ns) / 1e9
    if time.monotonic_ns() > whole_deadline_ns:
        report["status"] = "FAIL"
        report["closure"].append({"domain": "phase whole570", "error": "original outer deadline exhausted"})
    if created:
        reference = sv.new_file(output / "REPORT.json", sv.wire(report), mode=0o600)
        print(json.dumps({"report": reference, "status": report["status"], **SCOPE}, sort_keys=True))
    else:
        # An invalid or occupied output is never rewritten. The original stdout
        # retains the complete preflight failure and completed input recheck.
        print(json.dumps({"preflight_report": report}, sort_keys=True))
    return 0 if report["status"] == "PASS_PUBLIC_INPUT_PREPARATION" else 1

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--owner-request", type=Path)
    args = parser.parse_args(argv)
    if not args.child:
        require(args.owner_request is None, "only the original owner may select a child request")
        return run_phase(args.input, args.output)
    require(args.owner_request is not None, "actual child owner request required")
    cap = sv.Capture()
    try:
        input_path = sv.canonical(args.input)
        spec = sv.document(cap.read(input_path, limit=64 << 20))
        prepare_child(spec, args.output, sv.canonical(args.owner_request), input_path)
        return 0
    finally:
        cap.close()

if __name__ == "__main__":
    raise SystemExit(main())
