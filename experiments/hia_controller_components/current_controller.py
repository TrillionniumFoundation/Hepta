"""Custody for explicit current-source controller qualifications.

No default controller or Worker authority is changed. Historical pins stay intact.
"""
from __future__ import annotations
from dataclasses import dataclass
import argparse
import importlib.util
import os
from pathlib import Path
import platform
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
CONTRACT_PATH = HERE.parent / "hia_mcp_native_rebuild/current_contract.py"
_name = "_hia_current_controller_source_contract_v1"
if _name not in sys.modules:
    _spec = importlib.util.spec_from_file_location(_name, CONTRACT_PATH)
    _module = importlib.util.module_from_spec(_spec)
    sys.modules[_name] = _module
    _spec.loader.exec_module(_module)
c = sys.modules[_name]
if Path(c.__file__).resolve() != CONTRACT_PATH:
    raise ValueError("controller custody contract import origin differs")

STDIO = {
    "mcp-request": "mcp_request_route", "mcp-reply": "mcp_reply_wire",
    "mcp-terminal": "mcp_terminal_admission", "mcp-negotiation": "mcp_negotiation",
    "mcp-catalog": "mcp_catalog_wire", "mcp-uri": "mcp_resource_uri",
    "job-terminal-receipt": "job_terminal_receipt",
}
STATEFUL = {
    "worker-prepare": ("worker_prepare", "native_filter_packer", ("worker_prepare",)),
    "job-receipt": ("job_receipt", "job_receipt_packer", ("job_receipt",)),
    "job-supervisor": ("job_supervisor", "job_supervisor_packer", ("job_supervisor", "sha256_stream")),
    "job-entry": ("job_entry", "job_entry_packer", ("job_entry", "sha256_stream")),
    "job-observation": ("job_observation", "job_observation_packer", ("job_observation", "job_observation_json")),
    "job-cancel": ("job_cancel", "job_cancel_packer", ("job_cancel", "job_observation_json", "sha256_stream")),
    "job-launch": ("job_launch", "job_launch_packer", ("job_launch", "job_launch_json", "sha256_stream")),
    "job-submit": ("job_submit", "job_submit_packer", ("job_submit", "job_submit_launch", "job_submit_json", "sha256_stream")),
    "controller-install": ("controller_install", "controller_install_packer", ("controller_install", "controller_probe", "sha256_stream")),
}
SCHEMAS = {
    "input": ("agent_schema", "mcp-input-schema"),
    "response": ("agent_response_schema", "mcp-response-schema"),
    "verify": ("agent_verify_response_schema", "mcp-proof-schema"),
}
TOOLS = ("hia-subprocess", "hia-directory-package-build", "hia-release")
TOOL_SOURCES = ("subprocess", "subprocess_packer", "release_install_policy",
                "release_install_packer", "release_directory_policy",
                "release_directory_packer", "sha256_stream")
CATALOG = "HIA_AGENT_NATIVE_TOOL_CATALOG.json"
INSTALLER = "hia-controller-install"
ROLES = tuple(sorted(
    [CATALOG] + ["hia-agent-" + name for name in STDIO]
    + ["hia-" + name for name in STATEFUL if name != "controller-install"]
    + ["hia-agent-" + role for _, role in SCHEMAS.values()]))
G3_BUDGETS = {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3}
BUDGETS = {
    "G3_consumer_and_bridge": G3_BUDGETS,
    "full62_package_reference": {"wall_seconds": 120, "CPU_seconds": 10, "cleanup_seconds": 3},
    "component_default": {"wall_seconds": 20, "mechanism": "original subprocess.run",
                          "separate_cleanup_seconds_asserted_here": False,
                          "B0": "original Python compiler with GNU ld"},
    "schema_exercise": {"wall_seconds": 20, "cleanup_seconds": 3, "controller_transport_seconds": 3},
    "installer_positive": {"request_seconds": 90, "subprocess_seconds": 120},
    "installer_refusal": {"request_seconds": 30, "subprocess_seconds": 40},
}
COMPONENTS = {
    "stdio": ("tools/qualify_hia_controller_stdio.py", "--directory",
              "hepta.hia.controller-stdio-functional.v1", 26),
    "stateful": ("tools/qualify_hia_controller_stateful.py", "--output",
                 "hepta.hia.controller-stateful-components.v1", 58),
    "tools": ("tools/build_hia_controller_install_tools.py", "--output",
              "hepta.hia.controller-install-tools-components.v1", None),
}


def qualifier_capture(entry):
    return tuple(c.capture_file(path, maximum=1 << 20, keep=False)
                 for path in (Path(entry).resolve(), Path(__file__).resolve(), CONTRACT_PATH))


def recheck_all(items):
    for item in items:
        item.recheck()


def host_python():
    path = Path(sys.executable).resolve(strict=True)
    before = path.stat()
    raw = path.read_bytes()
    c.require(c.identity(before) == c.identity(path.stat()), "interpreter changed during read")
    return {"path": str(path), "physical": c.identity(before),
            "sha256": c.digest(raw), "version": sys.version}


@dataclass
class Session:
    source: object
    qualifiers: tuple
    interpreter: dict

    @classmethod
    def open(cls, root, head, tree, entry, *, extra_qualifier_files=()):
        qualifiers = qualifier_capture(entry) + tuple(
            c.capture_file(Path(path).resolve(), maximum=1 << 20, keep=False)
            for path in extra_qualifier_files)
        c.require(len({item.path for item in qualifiers}) == len(qualifiers),
                  "duplicate qualifier source identity")
        source = c.SourceCapture(root, head, tree)
        result = cls(source, qualifiers, host_python())
        result.recheck()
        return result

    def require_qualifier(self, path):
        wanted = Path(path).resolve(strict=True)
        matches = [item for item in self.qualifiers if item.path == wanted]
        c.require(len(matches) == 1, "qualifier was not captured before product preflight")
        matches[0].recheck()
        return matches[0]

    def recheck(self):
        self.source.recheck()
        recheck_all(self.qualifiers)
        c.require(host_python() == self.interpreter, "qualification interpreter changed")

    def record(self):
        source = self.source
        return {
            "head": source.head, "tree": source.tree, "source_root": str(source.root),
            "source_custody_sha256": c.digest(c.canonical(source.record())),
            "raw_commit_sha256": c.digest(source.commit_raw),
            "raw_tree_sha256": c.digest(source.tree_raw),
            "qualifier_sources": [item.public() for item in self.qualifiers],
            "qualifier_scope": "Captured before product preflight; distinct from product HEAD/tree.",
            "python": self.interpreter,
        }


def check_cli():
    c.require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
              "use python -I -B without optimization")
    c.require(sys.platform == "linux" and platform.machine() == "x86_64",
              "original Linux x86_64 profile required")
    c.require(not any(name.startswith(("HEPTA_", "HIA_")) for name in os.environ),
              "current controller refuses ambient HIA/HEPTA selectors")


def require_exec_directory(path):
    c.original_path(path, directory=True)
    c.require(not os.statvfs(path).f_flag & getattr(os, "ST_NOEXEC", 8),
              "private controller output requires an executable filesystem")


def load_source(session, relative, name):
    path = session.source.root / relative
    expected = session.source.entries.get(relative)
    c.require(expected is not None, "original driver absent from complete source")
    capture = c.capture_file(path, maximum=8 << 20)
    c.require(capture.sha256 == expected["sha256"], "original driver differs from source capture")
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    module = sys.modules[name]
    c.require(Path(module.__file__).resolve() == path, "original driver import origin differs")
    capture.recheck()
    return module


CLI_FAILURE_MARKER = "HIA_CURRENT_CONTROLLER_ERROR "


class _UniqueValueAction(argparse.Action):
    """Reject repeated explicit options instead of silently selecting the last."""
    def __call__(self, parser, namespace, values, option_string=None):
        seen = vars(namespace).setdefault("_current_controller_options", set())
        if self.dest in seen:
            parser.error("argument " + str(option_string) + ": may be supplied only once")
        seen.add(self.dest)
        setattr(namespace, self.dest, values)


class _UniqueTrueAction(_UniqueValueAction):
    def __init__(self, option_strings, dest, **kwargs):
        kwargs["nargs"] = 0
        kwargs.setdefault("default", False)
        super().__init__(option_strings, dest, **kwargs)

    def __call__(self, parser, namespace, values, option_string=None):
        super().__call__(parser, namespace, True, option_string)


class ExplicitArgumentParser(argparse.ArgumentParser):
    """The two current CLIs require complete, single-use long options."""
    def __init__(self, *args, **kwargs):
        kwargs["allow_abbrev"] = False
        super().__init__(*args, **kwargs)

    def add_argument(self, *names, **kwargs):
        if any(name.startswith("--") for name in names):
            if "action" not in kwargs:
                kwargs["action"] = _UniqueValueAction
            elif kwargs["action"] == "store_true":
                kwargs["action"] = _UniqueTrueAction
        return super().add_argument(*names, **kwargs)


def run_cli(entry):
    """Add conservative stderr evidence without changing failure or cleanup."""
    try:
        return entry()
    except BaseException as error:
        if isinstance(error, SystemExit):
            raise
        try:
            sys.stderr.write(CLI_FAILURE_MARKER + c.canonical({
                "schema": "hepta.audit.current-controller-cli-failure.v1",
                "status": "CLI_DID_NOT_COMPLETE",
                "exception": type(error).__name__, "message": str(error),
                "qualification_pass": False, "execution_may_have_occurred": True,
                "child_or_subtree_cleanup": "NOT_ESTABLISHED_BY_THIS_RECORD",
            }).decode("utf-8"))
            sys.stderr.flush()
        except BaseException:
            pass
        raise


def add_source_arguments(parser):
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--expected-tree", required=True)
    parser.add_argument("--output", type=Path, required=True)


def record_source(session, output):
    return {
        "commit": c.create_file(output / "source-commit.raw", session.source.commit_raw).public(),
        "tree": c.create_file(output / "source-tree.raw", session.source.tree_raw).public(),
        "custody": c.create_file(output / "source-custody.json", c.canonical(session.source.record())).public(),
    }


def failure(output, phase, error):
    if output is not None and output.is_dir():
        try:
            c.create_file(output / "FAILURE.json", c.canonical({
                "status": "HOLD", "phase": phase, "exception": type(error).__name__,
                "message": str(error), "child_or_subtree_cleanup": "NOT_ESTABLISHED_BY_THIS_RECORD",
                "execution_may_have_occurred": True,
            }))
        except BaseException:
            pass


class TreeCapture:
    """Digest-only custody of complete ordinary component evidence."""
    def __init__(self, root):
        self.root = c.original_path(root, directory=True)
        self.root_identity = c.directory_identity(self.root.stat())
        self.files, self.directories = {}, {}
        paths = sorted(self.root.rglob("*"))
        c.require(len(paths) <= 32768, "bounded component evidence inventory required")
        for path in paths:
            info = path.lstat()
            relative = path.relative_to(self.root).as_posix()
            if stat.S_ISDIR(info.st_mode):
                self.directories[relative] = c.directory_identity(info)
            else:
                c.require(stat.S_ISREG(info.st_mode), "nonordinary original component evidence")
                self.files[relative] = c.capture_file(path, maximum=(128 << 20) + 96, keep=False).public()
        c.require(self.files, "nonempty original component evidence required")

    def record(self):
        return {"root": str(self.root), "root_identity": self.root_identity,
                "directories": self.directories, "files": self.files}

    def recheck(self):
        c.require(TreeCapture(self.root).record() == self.record(),
                  "component evidence bytes/inventory/physical custody changed")


def compiled_names(kind):
    if kind == "stdio":
        return {"controller_stdio_packer", *STDIO.values()}
    if kind == "stateful":
        names = set()
        for _, packer, members in STATEFUL.values():
            names.add(packer)
            names.update(members)
        c.require(len(names) == 24, "original stateful image domain differs")
        return names
    if kind == "tools":
        return set(TOOL_SOURCES)
    raise ValueError("unknown component")


def component_sources(session, kind):
    prefixes = ("hepta/", "tools/") if kind == "tools" else ("hepta/", "tools/", "tests/")
    suffixes = (".py",) if kind == "stdio" else (".py", ".S")
    expected = {name for name in session.source.entries
                if name.startswith(prefixes) and name.endswith(suffixes)}
    names = {"selfhost", *compiled_names(kind)}
    if kind == "stdio":
        names.update(name for name, _ in SCHEMAS.values())
    expected.update("examples/hia_bootstrap/" + name + ".hepta" for name in names)
    if kind != "tools":
        expected.update(("docs/HIA_SELFHOST_CORE_SUPPORT.json",
                         "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"))
    c.require(expected <= set(session.source.entries), "component source absent from complete source")
    return expected


def component_products(kind):
    if kind == "stdio":
        return {role: "hia-agent-" + role for role in STDIO}
    if kind == "stateful":
        return {role: "hia-" + role for role in STATEFUL}
    if kind == "tools":
        return {name: name for name in TOOLS}
    raise ValueError("unknown component")


def component_report(session, kind, folder):
    folder = c.original_path(folder, directory=True)
    item = c.capture_file(folder / "REPORT.json", maximum=8 << 20)
    report = c.document(item.raw)
    _script, _flag, schema, tests = COMPONENTS[kind]
    c.require(type(report) is dict and report.get("schema") == schema
              and report.get("complete") is True, "original component report incomplete")
    c.require(report.get("whole_controller_qualified") is False
              and report.get("full_cold_chain_qualified") is False
              and report.get("production_activated") is False, "component scope differs")
    if kind != "tools":
        c.require(report.get("source_root") == str(session.source.root)
                  and type(report.get("tests")) is int and report["tests"] == tests
                  and all(report.get(key) == [] for key in
                          ("skipped", "errors", "failures", "expected_failures", "unexpected_successes")),
                  "complete original component source/test domain required")
    inputs = report.get("source_inputs")
    c.require(type(inputs) is dict and set(inputs) == component_sources(session, kind),
              "complete actual component source input inventory differs")
    for path, pin in inputs.items():
        expected = session.source.entries[path]
        c.require(type(pin) is dict and set(pin) == {"bytes", "sha256"}
                  and type(pin["bytes"]) is int and pin["bytes"] == expected["physical"]["size"]
                  and pin["sha256"] == expected["sha256"], "component source bytes differ")
    wanted = component_products(kind)
    products = report.get("products")
    c.require(type(products) is dict and set(products) == set(wanted),
              "complete original component product inventory differs")
    captures, by_name = [item], {}
    for key, name in wanted.items():
        row = products[key]
        c.require(type(row) is dict and row.get("path") == str(folder / "packed" / name)
                  and type(row.get("bytes")) is int and 0 < row["bytes"] <= 1 << 20,
                  "original packed product path/extent differs")
        product = c.pinned_file(folder / "packed" / name, row.get("sha256"), 1 << 20)
        c.require(len(product.raw) == row["bytes"], "packed product length differs")
        receipt = row.get("packing_receipt")
        c.require(type(receipt) is dict and receipt.get("status") == "returned"
                  and type(receipt.get("abi_status")) is int and receipt["abi_status"] == 0
                  and type(receipt.get("core_u32")) is int and receipt["core_u32"] == len(product.raw)
                  and receipt.get("source_unchanged") is True
                  and receipt.get("forbidden_compiler_modules_loaded") == [],
                  "actual packing receipt did not complete")
        label = "pack-" + key
        raw_receipt = c.capture_file(folder / "packed" / (label + ".receipt.json"), maximum=8 << 20)
        output = c.capture_file(folder / "packed" / (label + ".output.bin"), maximum=1 << 20)
        c.require(c.document(raw_receipt.raw) == receipt
                  and output.raw[:len(product.raw)] == product.raw,
                  "actual pack receipt/output differs from product")
        captures.extend((product, raw_receipt, output))
        by_name[name] = product
    generations = report.get("compiler_generations")
    c.require(type(generations) is list and len(generations) == 3, "original B0/B1/B2 domain required")
    for index, declared in enumerate(generations):
        actual = c.capture_file(folder / "compiled" / ("B" + str(index) + ".receipt.json"), maximum=8 << 20)
        c.require(c.document(actual.raw) == declared, "actual generation receipt differs")
        captures.append(actual)
    first = c.capture_file(folder / "compiled/B1.image.bin", maximum=1 << 20)
    second = c.capture_file(folder / "compiled/B2.image.bin", maximum=1 << 20)
    c.require(first.raw == second.raw, "original functional B1/B2 fixed point differs")
    captures.extend((first, second))
    images = report.get("compilation_receipts")
    c.require(type(images) is dict and set(images) == compiled_names(kind),
              "complete original compilation image inventory required")
    for name, receipt in images.items():
        target = folder / "compiled" / (name + ".image.bin")
        c.require(type(receipt) is dict and receipt.get("produced_image") == str(target)
                  and receipt.get("status") == "returned" and type(receipt.get("abi_status")) is int
                  and receipt["abi_status"] == 0 and receipt.get("source_unchanged") is True
                  and receipt.get("forbidden_compiler_modules_loaded") == [],
                  "original compiled image/receipt differs")
        image = c.pinned_file(target, receipt.get("produced_sha256"), 1 << 20)
        original = c.capture_file(folder / "compiled" / (name + ".receipt.json"), maximum=8 << 20)
        original_input = c.capture_file(folder / "compiled" / (name + ".input.bin"), maximum=1 << 20)
        expected = session.source.entries["examples/hia_bootstrap/" + name + ".hepta"]
        c.require(c.document(original.raw) == receipt and type(receipt.get("produced_bytes")) is int
                  and receipt["produced_bytes"] == len(image.raw)
                  and original_input.sha256 == receipt.get("input_sha256") == expected["sha256"]
                  and receipt.get("artifact_sha256") == second.sha256,
                  "actual compilation input/producer/record differs")
        captures.extend((image, original, original_input))
    tree = TreeCapture(folder)
    recheck_all((*captures, tree))
    return report, by_name, tuple(captures), tree


def command_environment(temporary):
    temporary = c.original_path(temporary, directory=True)
    c.require(stat.S_IMODE(temporary.stat().st_mode) == 0o700
              and temporary.stat().st_uid == os.geteuid(), "private temporary directory required")
    return {"PATH": os.defpath, "LC_ALL": "C", "TMPDIR": str(temporary),
            "PYTHONDONTWRITEBYTECODE": "1"}


def run_original(session, script, arguments, controls, label, temporary):
    """Run an original CLI; its inner cases, supervision and limits are unchanged."""
    c.require(script in session.source.entries, "original command absent from complete source")
    command = [sys.executable, "-I", "-B", str(session.source.root / script), *map(str, arguments)]
    environment = command_environment(temporary)
    intent = {"schema": "hepta.audit.current-controller-command.v1", "command": command,
              "cwd": str(session.source.root), "environment": environment,
              "started_ns": time.monotonic_ns(), "status": "STARTED",
              "original_inner_limits": BUDGETS}
    c.create_file(controls / (label + "-intent.json"), c.canonical(intent))
    stdout, stderr = controls / (label + ".stdout"), controls / (label + ".stderr")
    session.recheck()
    with stdout.open("xb") as out, stderr.open("xb") as err:
        process = subprocess.run(command, cwd=session.source.root, env=environment,
                                 stdin=subprocess.DEVNULL, stdout=out, stderr=err, check=False)
    result = dict(intent, status="RETURNED", returncode=process.returncode,
                  finished_ns=time.monotonic_ns(),
                  stdout=c.capture_file(stdout, keep=False).public(),
                  stderr=c.capture_file(stderr, keep=False).public())
    saved = c.create_file(controls / (label + "-result.json"), c.canonical(result))
    c.require(type(process.returncode) is int and process.returncode == 0,
              "original controller command did not succeed")
    session.recheck()
    return result, saved


def check_original_result(session, result, script, arguments, controls, label, temporary):
    c.require(type(result) is dict and result.get("schema") == "hepta.audit.current-controller-command.v1"
              and result.get("status") == "RETURNED" and type(result.get("returncode")) is int
              and result["returncode"] == 0
              and result.get("command") == [sys.executable, "-I", "-B", str(session.source.root / script), *map(str, arguments)]
              and result.get("cwd") == str(session.source.root)
              and result.get("environment") == command_environment(temporary)
              and result.get("original_inner_limits") == BUDGETS
              and type(result.get("started_ns")) is int and type(result.get("finished_ns")) is int
              and 0 <= result["started_ns"] <= result["finished_ns"],
              "original command/return/budget/environment record differs")
    for stream in ("stdout", "stderr"):
        item = c.capture_file(controls / (label + "." + stream), keep=False)
        c.require(item.public() == result.get(stream), "original command output custody differs")
    intent = c.capture_file(controls / (label + "-intent.json"), maximum=65536)
    expected = {key: result[key] for key in
                ("schema", "command", "cwd", "environment", "started_ns", "original_inner_limits")}
    expected["status"] = "STARTED"
    c.require(c.document(intent.raw) == expected, "original pre-dispatch command intent differs")
    intent.recheck()


def pin_tree(tree, output, name):
    record = c.create_file(output / name, c.canonical(tree.record()))
    return {"path": str(record.path), "sha256": record.sha256}


def verify_tree_record(tree, value):
    c.require(type(value) is dict and set(value) == {"path", "sha256"},
              "explicit retained original tree record required")
    record = c.pinned_file(Path(value["path"]), value["sha256"], 32 << 20)
    c.require(c.document(record.raw) == tree.record(), "retained original tree custody differs")
    record.recheck()
    return record


def verify_source_record(session, path, expected):
    item = c.pinned_file(path, expected, 32 << 20)
    c.require(c.document(item.raw) == session.source.record(), "original complete source custody differs")
    return item


def loaded_source_origins(root):
    for name, module in tuple(sys.modules.items()):
        if name == "hepta" or name.startswith(("hepta.", "tools.", "tests.")):
            file = getattr(module, "__file__", None)
            if file is not None:
                c.require(Path(file).resolve().is_relative_to(root),
                          "qualified source package imported from another checkout")
