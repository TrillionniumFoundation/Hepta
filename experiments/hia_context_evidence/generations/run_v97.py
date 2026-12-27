"""External capacity-v97 M0 -> M3 development experiment for one exact checkout.

Derived from experiments/hia_compiler_modules_v9_generations/run.py in
TrillionniumFoundation/Hepta at 13e44015971731d0e0e2efe6ef74fc8e868eb507.
This separate evidence schema cannot authorize the classic M3 installation.

Only this driver grants its own trusted fixtures native execution authority.
The ordinary module worker remains object-only.  Original stage budgets,
owned buffer adapters and post-ECHILD reconciliation are reused unchanged.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

PROFILE = "hia.external-capacity-v97-generations.v1"
SCHEMA = "hepta.audit.external-capacity-v97-generations.v1"
LIMIT = 1 << 20
IMPLEMENTATION_FILES = (
    "experiments/hia_compiler_modules_v9_generations/run.py",
    "experiments/hia_compiler_modules_v9_generations/README.md",
    "tests/test_hia_module_compiler_v9_generations.py",
    "experiments/hia_compiler_modules_v9_worker/capacity_v97/build.py",
    "hepta/hia_module_compiler_v9_capacity_v97_producer.py",
)
UPSTREAM_SHA256 = (
    "25cea4a676e3d17d1c8990665ed189709ba4714f53a9f4870426ce208a6411d3",
    "1fc5bc27e5e0ef9acb1f33b66c62fd139e726afe02c6b864b80ce261fe47201f",
    "c075e9374ec1dca680f51f6a0ce898b4df28b9161dac61f2de417df20f807930",
    "6d20928a10fcb40c119a75a6d2967d7fecb826c7e0dc433931cc548d202476e8",
    "83c0e085353482c08acae17e28503166bcc70b11dbe2116926288743d5aaccd3",
)
DRIVER = Path(__file__).absolute()
CHECKOUT = {
    "head": "13e44015971731d0e0e2efe6ef74fc8e868eb507",
    "tree": "eb5ba2c844f8ee01aa6085cbf9ed750fbce771a2",
    "files": 4555,
    "file_inventory_sha256": "b3becd22b66807a022ec57eee47d626423dbe26b4cac32655c7e32e5889fbe25",
}
SOURCE_MAP_SHA256 = "9eec772b689b0caf6d0d7555b9f1b848797e287f089b62aca30947a52dc0867f"
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
             "TZ": "UTC", "PYTHONDONTWRITEBYTECODE": "1",
             "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def save(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def stage_plan():
    rows = []
    for generation in range(4):
        kinds = ("interruption", "slot", "flat-1", "flat-2") if generation == 0 else (
            "owners", "modules", "slot", "flat-1", "flat-2")
        for kind in kinds:
            name = "m%d-%s" % (generation, kind)
            predecessor = None
            if kind == "owners" and generation > 1:
                predecessor = "m%d-modules" % (generation - 1)
            elif kind == "modules":
                predecessor = "m%d-owners" % generation
            elif kind == "slot" and generation > 0:
                predecessor = "m%d-modules" % generation
            elif kind == "flat-1":
                predecessor = "m%d-slot" % generation
            elif kind == "flat-2":
                predecessor = "m%d-flat-1" % generation
            dependencies = sorted(set(([rows[-1]["stage"]] if rows else []) +
                                      ([predecessor] if predecessor else [])))
            rows.append({"stage": name, "generation": generation, "kind": kind,
                         "predecessor": predecessor, "dependencies": dependencies,
                         "native_calls": {"interruption": 1, "owners": 8, "modules": 10,
                                          "slot": 14, "flat-1": 10, "flat-2": 6}[kind]})
    return rows


PLAN = stage_plan()
BY_STAGE = {row["stage"]: row for row in PLAN}


def validate_stage_request(value, input_hash):
    require(type(value) is dict and set(value) == {
        "schema", "profile", "stage", "inputs_sha256", "prior"}, "closed stage request required")
    require(value["schema"] == SCHEMA and value["profile"] == PROFILE and
            type(value["stage"]) is str and value["stage"] in BY_STAGE and
            value["inputs_sha256"] == input_hash, "stage or immutable input identity differs")
    spec = BY_STAGE[value["stage"]]
    require(type(value["prior"]) is dict and set(value["prior"]) == set(spec["dependencies"]),
            "exact previous completed stages required")
    require(all(type(v) is str and len(v) == 64 and all(c in "0123456789abcdef" for c in v)
                for v in value["prior"].values()), "exact previous receipt hashes required")
    return spec


def validate_owner(value, *, seconds=20, interrupted=False):
    cleanup = value.get("cleanup") if type(value) is dict else None
    require(type(value) is dict and
            value.get("status") == ("QUALIFICATION_FAILED" if interrupted else "OWNED_PROCESS_COMPLETED") and
            type(value.get("returncode")) is int and
            value["returncode"] == (-signal.SIGTERM if interrupted else 0) and
            type(value.get("supervisor_returncode")) is int and
            value["supervisor_returncode"] == (1 if interrupted else 0) and
            value.get("timed_out") is False and value.get("exit_observed_before_deadline") is True and
            type(value.get("qualification_seconds")) is int and value["qualification_seconds"] == seconds and
            type(value.get("cleanup_seconds")) is int and value["cleanup_seconds"] == 3 and
            value.get("event_overflow") is False and value.get("interrupted_signals") == [] and
            type(cleanup) is dict and cleanup.get("complete") is True and
            cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True and
            cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == [],
            "original process budget, return status or ECHILD cleanup differs")


def compare_pair(left, right, left_output, right_output, left_work, right_work, expected):
    require(all(type(row) is dict and type(row.get("core_u32")) is int and
                0 <= row["core_u32"] <= 0xffffffff and type(row.get("C_status")) is int and
                row["C_status"] == 0 for row in (left, right)), "full-width Core/C result required")
    require(all(type(raw) is bytes for raw in (left_output, right_output, left_work, right_work)),
            "complete byte buffers required")
    require(left["core_u32"] == right["core_u32"] and left_output == right_output and left_work == right_work,
            "candidate and reference differ in return, full output or full workspace")
    value = left["core_u32"]
    if expected == "positive":
        require(0 < value <= len(left_output) and
                left_output[value:] == b"\xa5" * (len(left_output) - value),
                "positive product extent or untouched output tail differs")
    else:
        require(type(expected) is int and value == expected, "required negative result differs")
    return {"core_u32": value, "full_output_equal": True, "full_workspace_equal": True,
            "output_sha256": digest(left_output), "workspace_sha256": digest(left_work)}


def bootstrap(root, folder):
    verify_baseline(root)
    sys.path.insert(0, str(root))
    from experiments.hia_compiler_modules_v9_worker.capacity_v97 import build
    require(build.ROOT == root, "baseline implementation import differs")
    selection, observer, transport = build.imports(root, folder)
    from hepta import hia_module_compiler_v9_capacity_v97_producer as policy
    require(policy.ROOT == root and build.policy is policy, "capacity-v97 implementation differs")
    policy.require_frozen_capacity_v97_artifacts()
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from owned_compiler_adapter import OwnedCompiler
    return build, policy, selection, observer, transport, NativeHiaJsonImage, OwnedCompiler


def valid_digest(value, length):
    return type(value) is str and len(value) == length and all(c in "0123456789abcdef" for c in value)


def git_identity(root, *, clean=False, expected_head=None):
    def git(*args):
        return subprocess.check_output(["git", "-c", "core.preloadIndex=false", "-C", str(root), *args], env=CLEAN_ENV, text=True).strip()
    value = {"root": str(root), "head": git("rev-parse", "HEAD"),
             "tree": git("rev-parse", "HEAD^{tree}"), "status": git("status", "--porcelain=v1")}
    if clean:
        require(valid_digest(expected_head, 40) and value["head"] == expected_head and not value["status"],
                "clean exact frozen source HEAD required")
    return value


def ordinary_git(root):
    result = subprocess.run(["git", "-C", str(root), "config", "--get-regexp", "remote.*.promisor"],
                            env=CLEAN_ENV, capture_output=True, text=True)
    require(result.returncode == 1 and result.stdout == "", "normal non-promisor baseline required")


def file_pin(item):
    return {"bytes": len(item.raw), "sha256": digest(item.raw), "identity": list(item.identity)}


class Captures:
    def __init__(self, selection):
        self.selection = selection
        self.items = []

    def take(self, path, pin=None, maximum=8 << 20):
        item = self.selection.capture_file(path, maximum)
        if pin is not None:
            if type(pin) is str:
                require(digest(item.raw) == pin, "captured bytes differ: " + str(path))
            else:
                require(file_pin(item) == pin, "captured bytes or physical identity differ: " + str(path))
        self.items.append(item)
        return item.raw

    def recheck(self):
        for item in self.items:
            item.recheck()


def verify_baseline(root):
    require(root.is_absolute() and root.resolve(strict=True) == root and root not in DRIVER.parents,
            "external driver and canonical frozen checkout required")
    ordinary_git(root)
    baseline = git_identity(root, clean=True, expected_head=CHECKOUT["head"])
    require(baseline["tree"] == CHECKOUT["tree"], "frozen capacity-v97 Git tree differs")
    for name, pin in zip(IMPLEMENTATION_FILES, UPSTREAM_SHA256, strict=True):
        path = root / name
        require(path.resolve(strict=True) == path and digest(path.read_bytes()) == pin,
                "original implementation differs: " + name)
    return baseline


def check_checkout(policy):
    from tools.qualify_hia_capability_trace import checkout_identity
    actual = checkout_identity(CHECKOUT["head"], required_sources=policy.source_paths())
    require(actual == CHECKOUT, "complete frozen source inventory differs")
    return actual


def check_implementation(selection, root, driver_sha256, expected=None):
    captures = [selection.capture_file(root / name, 1 << 20) for name in IMPLEMENTATION_FILES]
    value = {name: file_pin(item) for name, item in zip(IMPLEMENTATION_FILES, captures, strict=True)}
    require(tuple(value[k]["sha256"] for k in IMPLEMENTATION_FILES) == UPSTREAM_SHA256,
            "reviewed upstream implementation changed")
    external = selection.capture_file(DRIVER, 1 << 20)
    require(digest(external.raw) == driver_sha256, "external driver identity changed")
    captures.append(external)
    value["external_driver"] = {"path": str(DRIVER), **file_pin(external)}
    if expected is not None:
        require(value == expected, "experimental implementation bytes or custody changed")
    return value, captures


def validate_external_paths(baseline_root, output):
    """Resolve the source root before testing any output ancestry or creating it."""
    require(baseline_root.is_absolute(), "absolute original baseline source root required")
    root = baseline_root.resolve(strict=True)
    require(root == baseline_root and root.is_dir(), "canonical ordinary baseline directory required")
    destination = output.absolute()
    require(destination.resolve() == destination and destination != root and root not in destination.parents and
            destination != DRIVER.parent and DRIVER.parent not in destination.parents,
            "fresh external experiment output directory required")
    return root, destination


def update_actual_counts(report):
    """Keep confirmed execution facts even when a later stage leaves HOLD."""
    candidates = references = owners = interrupted = 0
    for row in report["stages"]:
        if row.get("native_calls_reconciled") is not True:
            continue
        spec = BY_STAGE[row["stage"]]
        require(type(row.get("native_calls")) is int and row["native_calls"] == spec["native_calls"],
                "reconciled actual native count differs from its closed stage")
        if spec["kind"] == "modules":
            owners += row["native_calls"]
        elif spec["kind"] == "interruption":
            interrupted += row["native_calls"]
        else:
            candidates += row["native_calls"] // 2
            references += row["native_calls"] // 2
    report.update(completed_native_calls=candidates + references + owners + interrupted,
                  candidate_compiler_invocations=candidates,
                  reference_compiler_invocations=references, actual_owner_invocations=owners,
                  controlled_interruption_invocations=interrupted)
    report["scope"]["installed_module_compiler_actually_executed"] = candidates + interrupted > 0


def artifact_names(kind):
    if kind == "owners":
        return tuple(role + ".image.bin" for role in ("graph", "frontend", "object", "linker"))
    if kind == "modules":
        return ("compiled.linked", "compiled.elf", "compiled.abi",
                *(f"module-{i:03d}.o" for i in range(4)))
    if kind in ("slot", "flat-1", "flat-2"):
        return ("compiler.image.bin",)
    return ()


def load_admission(output, stage, expected, cap, input_hash):
    spec = BY_STAGE[stage]
    raw = cap.take(output / stage / "admission.json", expected, 1 << 20)
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {
        "schema", "profile", "stage", "status", "inputs_sha256", "request_sha256",
        "native_sha256", "owner", "artifacts", "native_calls", "elapsed_seconds"} and
        value["schema"] == SCHEMA and value["profile"] == PROFILE and value["stage"] == stage and
        value["inputs_sha256"] == input_hash and type(value["native_calls"]) is int and
        value["native_calls"] == spec["native_calls"], "closed prior admission differs")
    intentional = spec["kind"] == "interruption"
    require(value["status"] == ("INTERRUPTION_OBSERVED_NOT_ADMITTED" if intentional else "ADMITTED"),
            "partial or failed output cannot become a compiler")
    validate_owner(value["owner"], interrupted=intentional)
    owner_raw = cap.take(output / stage / "owner.json", value["owner"]["receipt_sha256"], 4 << 20)
    require(wire({key: val for key, val in value["owner"].items()
                  if key not in ("receipt_sha256", "supervisor_returncode")}) == wire(json.loads(owner_raw)),
            "original owner receipt differs")
    request_raw = cap.take(output / stage / "request.json", value["request_sha256"], 65536)
    validate_stage_request(json.loads(request_raw), input_hash)
    native_name = "interrupted-call.json" if intentional else "native-result.json"
    cap.take(output / stage / native_name, value["native_sha256"], 1 << 20)
    require(type(value["artifacts"]) is dict and set(value["artifacts"]) == set(artifact_names(spec["kind"])),
            "closed admitted artifact inventory required")
    files = {name: cap.take(output / stage / name, pin) for name, pin in value["artifacts"].items()}
    return value, files


def cases_for(kind, complete, sample, mutate):
    if kind == "owners":
        raise ValueError("owner cases require their fixed source roster")
    cases = [("complete", complete, LIMIT, LIMIT, "positive")]
    if kind == "slot":
        cases.extend([("modified", mutate(complete), LIMIT, LIMIT, "positive"),
                      ("sample", sample, LIMIT, LIMIT, "positive")])
    cases.append(("malformed", b"hia-asm.v1 hepta.hia.program.v9\n", LIMIT, LIMIT, 0xffffffff))
    if kind in ("slot", "flat-1"):
        cases.extend([("short-output", sample, 0, LIMIT, 0xfffffffe),
                      ("short-workspace", sample, LIMIT, 0, 0xfffffffe)])
    cases.append(("recovery", sample, LIMIT, LIMIT, "positive"))
    return cases


def select_m0(policy, manifest, manifest_sha256):
    selected = policy.ModuleV9CapacityV97Selection(manifest, manifest_sha256)
    require(selected.proof["head"] == CHECKOUT["head"] and
            selected.proof["source_checkout"] == CHECKOUT and
            selected.value["profile"] == policy.PROFILE and
            selected.value["schema"] == policy.SCHEMA and
            selected.value["source_map_sha256"] == SOURCE_MAP_SHA256,
            "exact original v97 M0 installation required")
    return selected


def check_module_products(policy, files):
    payload = files["compiled.linked"]
    require(len(payload) == policy.IMAGE_BYTES + 256 and digest(payload) == policy.PAYLOAD_SHA
            and digest(payload[:-256]) == policy.IMAGE_SHA,
            "generation payload differs from fixed v97")
    require(tuple(digest(files[f"module-{i:03d}.o"]) for i in range(4)) == policy.OBJECT_SHA,
            "generation object bytes differ from fixed v97")


def check_workspace(policy, complete, workspace):
    require(digest(complete) == policy.SOURCE_SHA and digest(workspace) == policy.WORKSPACE_SHA,
            "original v97 source or workspace differs")


def preflight(args, policy, selection):
    from experiments.hia_word64_consumers.word64_partition_binding import partition, bind_partition
    root = args.baseline_root
    checkout = check_checkout(policy)
    implementation, captures = check_implementation(selection, root, args.driver_sha256)
    source, sources = policy.capture_sources()
    require(digest(source) == SOURCE_MAP_SHA256, "original capacity-v97 source map differs")
    complete = selection.capture_file(root / "examples/hia_bootstrap/selfhost.hepta", LIMIT)
    workspace, facts = partition(complete.raw, "compiler", 4)
    bind_partition(workspace, facts, "compiler", 4)
    check_workspace(policy, complete.raw, workspace)
    result = {"schema": SCHEMA + ".preflight", "profile": PROFILE,
              "driver_sha256": args.driver_sha256, "checkout": checkout,
              "source_map_sha256": digest(source), "workspace_sha256": digest(workspace),
              "implementation": implementation, "source_map_files": len(sources),
              "plan_stages": len(PLAN), "planned_native_calls": sum(row["native_calls"] for row in PLAN),
              "native_calls": 0, "generation_qualified": False, "m0_checked": False}
    if args.check_m0:
        selected = select_m0(policy, args.module_manifest, args.module_manifest_sha256)
        selected.check()
        result.update(m0_checked=True, m0_selection=selected.identity())
    for item in captures + [complete]:
        item.recheck()
    require(policy.capture_sources() == (source, sources) and check_checkout(policy) == checkout,
            "capacity-v97 preflight source custody changed")
    result["status"] = "M0_INPUTS_VERIFIED" if args.check_m0 else "SOURCE_VERIFIED"
    save(args.output / "preflight.json", wire(result))
    print(json.dumps({k: v for k, v in result.items() if k not in ("implementation", "m0_selection")},
                     sort_keys=True), flush=True)
    return 0


def stage_child(args):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = args.output.resolve(strict=True)
    require(Path.cwd() == folder, "fresh owned stage working directory required")
    output = folder.parent
    root = args.baseline_root.resolve(strict=True)
    build, policy, selection, _observer, transport, Image, Compiler = bootstrap(root, folder)
    cap = Captures(selection)
    raw = cap.take(folder / "request.json", args.request_sha256, 65536)
    request = json.loads(raw)
    inputs_raw = cap.take(output / "inputs.json", request["inputs_sha256"], 1 << 20)
    inputs = json.loads(inputs_raw)
    spec = validate_stage_request(request, digest(inputs_raw))
    require(folder.name == spec["stage"] and valid_digest(inputs["baseline"]["head"], 40) and
            inputs["baseline"]["root"] == str(root), "stage source root differs")
    _implementation, implementation_captures = check_implementation(
        selection, root, args.driver_sha256, inputs["implementation"]["files"])
    current_source, source_captures = policy.capture_sources()
    require(digest(current_source) == inputs["source_map_sha256"], "baseline source closure differs")
    require(inputs["schema"] == SCHEMA and inputs["profile"] == PROFILE and
            inputs["baseline"] == verify_baseline(root) and inputs["implementation"]["checkout"] == CHECKOUT
            and inputs["implementation"]["included_in_current_source_checkout"] is False and
            inputs["workspace_sha256"] == policy.WORKSPACE_SHA and
            inputs["compiler_source_sha256"] == policy.SOURCE_SHA, "generation source or profile changed")
    selected = select_m0(policy, inputs["module_manifest"], inputs["module_manifest_sha256"])
    require(wire(selected.identity()) == wire(inputs["m0_selection"]), "M0 selection changed")
    require(selected.proof["head"] == inputs["baseline"]["head"], "M0 actual build belongs to another baseline")
    prior = {name: load_admission(output, name, pin, cap, digest(inputs_raw))
             for name, pin in request["prior"].items()}
    seed = {name: cap.take(output / "seed" / name, pin) for name, pin in inputs["seed"].items()}
    complete = cap.take(root / "examples/hia_bootstrap/selfhost.hepta", policy.SOURCE_SHA)
    sample = cap.take(root / "examples/hia_bootstrap/bytesum.hepta")
    check_module_products(policy, seed)
    reference = seed["cold-compiler.image.bin"]
    require(digest(reference) == policy.COLD_IMAGE_SHA, "fixed actual cold B3 reference differs")
    from tools.qualify_hia_selfhost import mutate_compiler
    observations = []
    kind = spec["kind"]
    result = None

    if kind == "modules":
        from experiments.hia_word64_consumers import word64_pipeline as pipeline
        from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler
        products = prior[spec["predecessor"]][1]
        images = {role: products[role + ".image.bin"] for role in policy.OWNER_ROLES}
        workspace = cap.take(output / "compiler.workspace.json", inputs["workspace_sha256"])
        check_workspace(policy, complete, workspace)
        for role, owner_spec in policy.owner_specs().items():
            require(digest(images[role]) == owner_spec["sha256"] and
                    len(images[role]) == owner_spec["bytes"], "actual preceding owner product differs")
            cap.take(root / owner_spec["source"], owner_spec["source_sha256"])

        class SourceBuiltOwner(OwnedFlatCompiler):
            def __init__(self, role):
                require(role in images, "fixed source-built role required")
                self.folder, self.role = folder, role
                self.image, self.observations = images[role], observations
                self.loaded = Image(self.image, digest(self.image))
                self.address = ctypes.cast(self.loaded._entry, ctypes.c_void_p).value
                require(self.address and ctypes.string_at(self.address, len(self.image)) == self.image,
                        "actual new owner RX bytes differ")

        events = []
        result = pipeline._compile_with_owner_factory(workspace, "f0", folder, transport, observations,
                    events, lambda: {role: SourceBuiltOwner(role) for role in policy.OWNER_ROLES})
        result["events"] = events
    else:
        if kind in ("flat-1", "flat-2"):
            image = prior[spec["predecessor"]][1]["compiler.image.bin"]
            entry = None
        else:
            products = seed if spec["predecessor"] is None else prior[spec["predecessor"]][1]
            check_module_products(policy, products)
            image, _descriptor, abi = transport.unpack_linked(
                products["compiled.linked"], tuple(products[f"module-{i:03d}.o"] for i in range(4)),
                transport.public_entry_symbol("f0"))
            policy.check_entry(abi)
            entry = abi["callable_offset"]
        candidate = Compiler(folder, Image(image, digest(image)), image, entry_offset=entry)
        classic = Compiler(folder, Image(reference, digest(reference)), reference)
        if kind == "owners":
            cases = [(role, cap.take(root / owner_spec["source"], owner_spec["source_sha256"]),
                      LIMIT, LIMIT, "positive") for role, owner_spec in policy.owner_specs().items()]
        elif kind == "interruption":
            cases = [("complete", complete, LIMIT, LIMIT, "positive")]
        else:
            cases = cases_for(kind, complete, sample, mutate_compiler)
        pairs = []
        for label, source, output_size, workspace_size, expected in cases:
            save(folder / ("case-" + label + ".source.bin"), source)
            rows = []
            sides = (("candidate", candidate),) if kind == "interruption" else (
                ("candidate", candidate), ("reference", classic))
            for side, compiler in sides:
                name = label + "-" + side
                before = {"name": name, "source_sha256": digest(source), "source_bytes": len(source),
                          "image_sha256": digest(compiler.image), "output_bytes": output_size,
                          "workspace_bytes": workspace_size, "output_initial_sha256": digest(b"\xa5" * output_size),
                          "workspace_initial_sha256": digest(bytes(workspace_size)),
                          "slot_abi": compiler.slot_abi}
                save(folder / ("invoke-" + name + ".request.json"), wire(before))
                started = time.monotonic_ns()
                row, out, work = compiler.invoke(name, source, b"\xa5" * output_size, bytes(workspace_size))
                row["native_started_ns"] = started
                row["native_finished_ns"] = time.monotonic_ns()
                observations.append(row)
                save(folder / ("invoke-" + name + ".observation.json"), wire(row))
                rows.append((row, out, work))
            if kind == "interruption":
                row, out, _work = rows[0]
                require(row["core_u32"] == len(reference) and out[:len(reference)] == reference,
                        "interruption must follow actual complete compilation")
                cap.recheck()
                selected.check()
                save(folder / "interrupted-call.json", wire({"schema": SCHEMA, "stage": spec["stage"],
                    "request_sha256": args.request_sha256, "observations": observations,
                    "native_calls": 1, "product_admitted": False, "signal_after_native_return": "SIGTERM"}))
                os.kill(os.getpid(), signal.SIGTERM)
                raise AssertionError("controlled SIGTERM did not terminate stage")
            left, left_out, left_work = rows[0]
            right, right_out, right_work = rows[1]
            paired = compare_pair(left, right, left_out, right_out, left_work, right_work, expected)
            paired.update(case=label, expected=expected, output_bytes=output_size, workspace_bytes=workspace_size,
                          output_unchanged=left_out == b"\xa5" * output_size)
            pairs.append(paired)
            if kind == "owners":
                product = left_out[:left["core_u32"]]
                owner_spec = policy.owner_specs()[label]
                require(len(product) == owner_spec["bytes"] and digest(product) == owner_spec["sha256"],
                        "actual regenerated owner differs from fixed current source result")
                save(folder / (label + ".image.bin"), product)
            elif label == "complete":
                product = left_out[:left["core_u32"]]
                require(product == reference, "actual compiler successor did not reproduce current cold B3")
                save(folder / "compiler.image.bin", product)
        result = {"paired": pairs, "candidate_image_sha256": digest(image),
                  "reference_image_sha256": digest(reference), "slot_entry_offset": entry,
                  "actual_candidate_calls": len(cases), "actual_reference_calls": len(cases),
                  "reference_products_used_as_candidates": False}
    require(len(observations) == spec["native_calls"], "fixed actual call count differs")
    cap.recheck()
    selected.check()
    for item in implementation_captures:
        item.recheck()
    for item in source_captures:
        require(policy._read(item.path, policy.SOURCE_FILE_LIMIT) == item, "baseline source custody changed")
    require(policy.capture_sources()[0] == current_source, "baseline source roster changed")
    save(folder / "native-result.json", wire({"schema": SCHEMA, "stage": spec["stage"],
        "result": result, "observations": observations, "completed_native_calls": len(observations),
        "source_unchanged": True, "request_sha256": args.request_sha256}))


def reconcile_pairs(folder, native, spec, build, policy, selection, complete, sample, reference):
    from tools.qualify_hia_selfhost import mutate_compiler
    rows = native["observations"]
    build.reconcile_calls(folder, rows, selection)
    if spec["kind"] == "interruption":
        cases = [("complete", complete, LIMIT, LIMIT, "positive")]
    elif spec["kind"] == "owners":
        cases = [(role, selection.capture_file(build.ROOT / item["source"], LIMIT).raw,
                  LIMIT, LIMIT, "positive") for role, item in policy.owner_specs().items()]
    else:
        cases = cases_for(spec["kind"], complete, sample, mutate_compiler)
    names = [label + "-" + side for label, *_ in cases for side in
             (("candidate",) if spec["kind"] == "interruption" else ("candidate", "reference"))]
    require([row.get("name") for row in rows] == names and len(rows) == spec["native_calls"],
            "actual paired invocation order differs")
    require(sorted(p.name for p in folder.glob("invoke-*.request.json")) ==
            sorted("invoke-" + name + ".request.json" for name in names), "unaccounted native request remains")
    index = 0
    recomputed = []
    for label, source, output_size, work_size, expected in cases:
        require(selection.capture_file(folder / ("case-" + label + ".source.bin"), LIMIT).raw == source,
                "retained actual source differs")
        pair = []
        for side in (("candidate",) if spec["kind"] == "interruption" else ("candidate", "reference")):
            row = rows[index]
            index += 1
            before = json.loads(selection.capture_file(folder / ("invoke-" + row["name"] + ".request.json"), 65536).raw)
            expected_image = policy.COLD_IMAGE_SHA if side == "reference" else (
                policy.IMAGE_SHA if spec["kind"] in ("owners", "slot", "interruption") else policy.COLD_IMAGE_SHA)
            slot = side == "candidate" and spec["kind"] in ("owners", "slot", "interruption")
            policy.check_classic_call(row, label + "-" + side, expected_image, digest(source), slot=slot)
            require(type(row.get("native_started_ns")) is int and type(row.get("native_finished_ns")) is int and
                    row["native_finished_ns"] >= row["native_started_ns"], "actual invocation interval missing")
            require(before == {"name": row["name"], "source_sha256": digest(source), "source_bytes": len(source),
                "image_sha256": expected_image, "output_bytes": output_size, "workspace_bytes": work_size,
                "output_initial_sha256": digest(b"\xa5" * output_size),
                "workspace_initial_sha256": digest(bytes(work_size)), "slot_abi": slot}, "pre-entry request differs")
            require(json.loads(selection.capture_file(folder / ("invoke-" + row["name"] + ".observation.json"), 65536).raw) == row,
                    "original completed observation differs")
            out = selection.capture_file(folder / row["output_storage"], LIMIT + 32).raw[16:-16]
            work = selection.capture_file(folder / row["workspace_storage"], LIMIT + 32).raw[16:-16]
            require(len(out) == output_size and len(work) == work_size, "complete owned allocation length differs")
            pair.append((row, out, work))
        if spec["kind"] == "interruption":
            row, out, _work = pair[0]
            require(row["core_u32"] == len(reference) and out[:len(reference)] == reference and
                    not (folder / "compiler.image.bin").exists() and not (folder / "native-result.json").exists(),
                    "interrupted stage may not publish a compiler")
            continue
        left, out, work = pair[0]
        right, right_out, right_work = pair[1]
        paired = compare_pair(left, right, out, right_out, work, right_work, expected)
        paired.update(case=label, expected=expected, output_bytes=output_size, workspace_bytes=work_size,
                      output_unchanged=out == b"\xa5" * output_size)
        recomputed.append(paired)
        if spec["kind"] == "owners" or label == "complete":
            name = label + ".image.bin" if spec["kind"] == "owners" else "compiler.image.bin"
            product = selection.capture_file(folder / name, LIMIT).raw
            require(product == out[:left["core_u32"]], "published product is not actual candidate output prefix")
            if spec["kind"] == "owners":
                expected_spec = policy.owner_specs()[label]
                require(len(product) == expected_spec["bytes"] and digest(product) == expected_spec["sha256"],
                        "actual current-source owner product differs")
            else:
                require(product == reference, "actual complete compiler successor differs")
    if spec["kind"] != "interruption":
        require(native["result"]["paired"] == recomputed and
                native["result"]["reference_products_used_as_candidates"] is False,
                "paired summary differs from original full backing bytes")
    return recomputed


def controller(args):
    root, output = args.baseline_root.resolve(strict=True), args.output.resolve(strict=True)
    build, policy, selection, observer, transport, _Image, _Compiler = bootstrap(root, output)
    from experiments.hia_word64_consumers.word64_partition_binding import partition, bind_partition
    from experiments.hia_word64_consumers.word64_products import reconcile_compiled_result
    from tools.hia_selfhost_process_owner import run_owned
    require(valid_digest(args.expected_baseline_head, 40) and valid_digest(args.module_manifest_sha256, 64),
            "explicit frozen source HEAD and exact freshly built M0 manifest pin required")
    ordinary_git(root)
    baseline = git_identity(root, clean=True, expected_head=args.expected_baseline_head)
    checkout = check_checkout(policy)
    selected = select_m0(policy, args.module_manifest, args.module_manifest_sha256)
    require(selected.proof["head"] == args.expected_baseline_head, "M0 build report HEAD differs")
    source_raw, original_sources = policy.capture_sources()
    require(digest(source_raw) == SOURCE_MAP_SHA256, "frozen capacity-v97 source map differs")
    implementation_files, implementation_captures = check_implementation(
        selection, root, args.driver_sha256)
    implementation = {"checkout": checkout, "files": implementation_files,
                      "included_in_current_source_checkout": False}
    complete = selection.capture_file(root / "examples/hia_bootstrap/selfhost.hepta", LIMIT).raw
    sample = selection.capture_file(root / "examples/hia_bootstrap/bytesum.hepta", LIMIT).raw
    workspace, facts = partition(complete, "compiler", 4)
    bind_partition(workspace, facts, "compiler", 4)
    check_workspace(policy, complete, workspace)
    save(output / "compiler.workspace.json", workspace)
    save(output / "compiler.partition.json", facts)
    save(output / "source-before.json", source_raw)
    seed_folder = output / "seed"
    seed_folder.mkdir(mode=0o700)
    seed_names = ("compiled.linked", *(f"module-{i:03d}.o" for i in range(4)), "cold-compiler.image.bin")
    seed = {}
    for name in seed_names:
        item = selection.capture_file(args.module_manifest.parent / name, 8 << 20)
        require(digest(item.raw) == selected.value["files"][name]["sha256"], "M0 selected bytes differ")
        save(seed_folder / name, item.raw)
        seed[name] = file_pin(selection.capture_file(seed_folder / name, 8 << 20))
    reference = selection.capture_file(seed_folder / "cold-compiler.image.bin", LIMIT).raw
    inputs = {"schema": SCHEMA, "profile": PROFILE, "baseline": baseline,
              "implementation": implementation, "source_map_sha256": digest(source_raw),
              "module_manifest": str(args.module_manifest), "module_manifest_sha256": args.module_manifest_sha256,
              "m0_selection": selected.identity(), "seed": seed, "workspace_sha256": digest(workspace),
              "compiler_source_sha256": digest(complete)}
    input_raw = wire(inputs)
    save(output / "inputs.json", input_raw)
    report = {"schema": SCHEMA, "profile": PROFILE, "status": "HOLD", "inputs_sha256": digest(input_raw),
              "baseline": baseline, "implementation": implementation, "plan": PLAN, "stages": [],
              "budgets": {"controller_wall_seconds": 180, "stage_wall_seconds": 20,
                          "stage_cpu_seconds": 10, "address_space_bytes": 256 << 20,
                          "stack_bytes": 8 << 20, "cleanup_seconds": 3,
                          "classic_buffer_bytes": LIMIT, "module_role_allocations": "original role-specific arena_sizes"},
              "scope": {"installed_module_compiler_execution_requested": True,
                        "installed_module_compiler_actually_executed": False,
                        "worker_complete_compiler_object_executions": 0,
                        "default_worker_profile_changed": False, "MCP_execution_authority_added": False,
                        "cold_qualification_inherited": False, "release_qualified": False,
                        "Python_B0_invocations": 0, "host_partition_framing_and_ownership_retained": True}}
    update_actual_counts(report)
    admitted = {}
    started = time.monotonic()

    class CurrentSelection:
        capture_file = staticmethod(selection.capture_file)
        ROLES = policy.OWNER_ROLES

    try:
        for spec in PLAN:
            stage = spec["stage"]
            folder = output / stage
            folder.mkdir(mode=0o700)
            request = {"schema": SCHEMA, "profile": PROFILE, "stage": stage,
                       "inputs_sha256": digest(input_raw),
                       "prior": {name: admitted[name] for name in spec["dependencies"]}}
            validate_stage_request(request, digest(input_raw))
            raw = wire(request)
            save(folder / "request.json", raw)
            stage_started = time.monotonic()
            owner = run_owned([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                "--baseline-root", str(root), "--expected-baseline-head", CHECKOUT["head"],
                "--driver-sha256", args.driver_sha256, "--output", str(folder), "--child",
                "--request-sha256", digest(raw)], cwd=folder, env=CLEAN_ENV,
                stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
                receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
            stage_row = {"stage": stage, "owner": owner, "elapsed_seconds": time.monotonic() - stage_started,
                         "status": "HOLD"}
            report["stages"].append(stage_row)
            interrupted = spec["kind"] == "interruption"
            validate_owner(owner, interrupted=interrupted)
            if not interrupted:
                require(policy.completed_owner(owner), "original completed-owner predicate rejected stage")
            native_name = "interrupted-call.json" if interrupted else "native-result.json"
            native_raw = selection.capture_file(folder / native_name, LIMIT).raw
            native = json.loads(native_raw)
            require(native["schema"] == SCHEMA and native["stage"] == stage and
                    native["request_sha256"] == digest(raw) and
                    type(native["observations"]) is list and len(native["observations"]) == spec["native_calls"],
                    "exact current native stage inventory differs")
            if interrupted:
                require(native["product_admitted"] is False and native["signal_after_native_return"] == "SIGTERM",
                        "interruption witness differs")
            else:
                require(native["source_unchanged"] is True and
                        native["completed_native_calls"] == spec["native_calls"], "native source or count differs")
            if spec["kind"] == "modules":
                require(observer.reconcile_mutable_files(folder, native, CurrentSelection) == 20,
                        "actual module allocation custody differs")
                require(reconcile_compiled_result(folder, native, CurrentSelection, transport, "f0", workspace) == 10,
                        "actual module construction product lineage differs")
                policy.check_entry(native["result"]["entry"])
                check_module_products(policy, {name: selection.capture_file(folder / name, 8 << 20).raw
                    for name in artifact_names("modules") if name == "compiled.linked" or name.endswith(".o")})
                stage_row["role_capacities"] = [
                    {key: row[key] for key in ("sequence", "role", "source_bytes", "output_bytes", "workspace_bytes")}
                    for row in native["observations"]]
                stage_row["construction_status"] = native["result"]["status"]
            else:
                stage_row["pairs"] = reconcile_pairs(folder, native, spec, build, policy, selection,
                                                       complete, sample, reference)
            stage_row.update(native_calls=spec["native_calls"], native_calls_reconciled=True)
            update_actual_counts(report)
            artifacts = {name: file_pin(selection.capture_file(folder / name, 8 << 20))
                         for name in artifact_names(spec["kind"])}
            status = "INTERRUPTION_OBSERVED_NOT_ADMITTED" if interrupted else "ADMITTED"
            admission = {"schema": SCHEMA, "profile": PROFILE, "stage": stage, "status": status,
                "inputs_sha256": digest(input_raw), "request_sha256": digest(raw),
                "native_sha256": digest(native_raw), "owner": owner, "artifacts": artifacts,
                "native_calls": spec["native_calls"], "elapsed_seconds": stage_row["elapsed_seconds"]}
            admission_raw = wire(admission)
            save(folder / "admission.json", admission_raw)
            admitted[stage] = digest(admission_raw)
            stage_row.update(status=status, native_calls=spec["native_calls"],
                             admission_sha256=admitted[stage], artifacts=artifacts)
            selected.check()
            for item in implementation_captures:
                item.recheck()
            require(policy.capture_sources()[0] == source_raw, "baseline source changed between generations")
            print(json.dumps({"stage": stage, "status": status, "native_calls": spec["native_calls"],
                              "elapsed_seconds": stage_row["elapsed_seconds"]}), flush=True)
            if spec["kind"] == "flat-2":
                save(output / ("generation-%d.json" % spec["generation"]), wire({
                    "schema": SCHEMA, "profile": PROFILE, "generation": spec["generation"],
                    "inputs_sha256": digest(input_raw), "status": "ACTUAL_GENERATION_EXECUTED",
                    "stages": [row for row in report["stages"] if row["stage"].startswith("m%d-" % spec["generation"])]}))
        for item in original_sources:
            require(policy._read(item.path, policy.SOURCE_FILE_LIMIT) == item, "original baseline custody changed")
        require(git_identity(root, clean=True, expected_head=args.expected_baseline_head) == baseline,
                "frozen source checkout changed")
        require(check_checkout(policy) == checkout, "source inventory changed")
        save(output / "source-after.json", policy.capture_sources()[0])
        require((output / "source-after.json").read_bytes() == source_raw, "source closure changed")
        require(report["completed_native_calls"] == 175 and
                report["candidate_compiler_invocations"] == report["reference_compiler_invocations"] == 72 and
                report["actual_owner_invocations"] == 30 and report["controlled_interruption_invocations"] == 1,
                "closed actual experiment call count differs")
        report.update(status="PASS", completed_transitions=3,
                      all_published_products_reconciled_after_ECHILD=True,
                      elapsed_seconds=time.monotonic() - started)
        return 0
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        report["elapsed_seconds"] = time.monotonic() - started
        raise
    finally:
        save(output / "report.json", wire(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--expected-baseline-head", required=True)
    parser.add_argument("--driver-sha256", required=True)
    parser.add_argument("--module-manifest", type=Path)
    parser.add_argument("--module-manifest-sha256")
    parser.add_argument("--output", required=True, type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check-source", action="store_true", help="verify the source and workspace only")
    modes.add_argument("--check-m0", action="store_true", help="verify the frozen source and M0 without execution")
    modes.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    modes.add_argument("--controller", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--request-sha256", help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(not any(key.startswith(("HEPTA_", "HIA_")) for key in os.environ),
            "ambient compiler or runtime selectors refused")
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
            "explicit isolated no-site no-bytecode Python required")
    args.baseline_root, args.output = validate_external_paths(args.baseline_root, args.output)
    require(args.expected_baseline_head == CHECKOUT["head"] and
            valid_digest(args.driver_sha256, 64) and DRIVER.resolve(strict=True) == DRIVER and
            digest(DRIVER.read_bytes()) == args.driver_sha256,
            "exact frozen v97 HEAD and independent external driver pin required")
    if args.child:
        return stage_child(args) or 0
    if args.check_source:
        require(args.module_manifest is None and args.module_manifest_sha256 is None,
                "source preflight does not accept a manifest")
    else:
        require(args.module_manifest is not None and args.module_manifest.is_absolute() and
                valid_digest(args.module_manifest_sha256, 64), "explicit v97 M0 manifest and HEAD required")
    if args.controller:
        return controller(args)
    root, output = args.baseline_root, args.output
    verify_baseline(root)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    _build, policy, selection, *_ = bootstrap(root, output)
    if args.check_source or args.check_m0:
        return preflight(args, policy, selection)
    _implementation, captures = check_implementation(selection, root, args.driver_sha256)
    from tools.hia_selfhost_process_owner import run_owned
    command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
        "--driver-sha256", args.driver_sha256,
        "--baseline-root", str(root), "--expected-baseline-head", args.expected_baseline_head,
        "--module-manifest", str(args.module_manifest), "--module-manifest-sha256", args.module_manifest_sha256,
        "--output", str(output), "--controller"]
    owner = run_owned(command, cwd=output, env=CLEAN_ENV, stdout_path=output / "controller.stdout.raw",
        stderr_path=output / "controller.stderr.raw", receipt_path=output / "controller-owner.json",
        qualification_seconds=180, cleanup_seconds=3)
    final = {"schema": SCHEMA, "profile": PROFILE, "status": "HOLD", "owner": owner}
    try:
        validate_owner(owner, seconds=180)
        report_raw = (output / "report.json").read_bytes()
        report = json.loads(report_raw)
        for item in captures:
            item.recheck()
        require(report["schema"] == SCHEMA and report["profile"] == PROFILE and
                report["implementation"]["files"] == _implementation and
                report["baseline"] == verify_baseline(root) and
                report["status"] == "PASS" and report["completed_transitions"] == 3 and
                report["completed_native_calls"] == 175, "complete fixed generation experiment did not pass")
        final.update(status="EXPERIMENT_COMPLETED", report_sha256=digest(report_raw),
                     completed_transitions=3, completed_native_calls=175)
        print(json.dumps(final, sort_keys=True), flush=True)
        return 0
    except Exception as error:
        final["error"] = type(error).__name__ + ": " + str(error)
        print(json.dumps(final, sort_keys=True), flush=True)
        return 1
    finally:
        save(output / "result.json", wire(final))


if __name__ == "__main__":
    raise SystemExit(main())
