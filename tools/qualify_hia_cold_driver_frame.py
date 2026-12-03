"""Execute the old and guarded cold syscall frames as real native HIA code.

Four pinned native seed roots independently compile both complete drivers and
the extracted frame controls. Forked controls retain every byte of shared
memory after SIGILL, including the first short-view trap's partial writes.
Sealed-fd plans compare complete physical journals and receipts. This finite
component qualification does not replace the original traced cold gate.
"""
import argparse
import ast
import ctypes
import fcntl
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import random
import resource
import signal
import statistics
import struct
import subprocess
import sys
import time

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_cold_document import bulk_word_document
from tools.generate_hia_cold_qualification_driver import policy_source, template
from tools.generate_hia_cold_qualification_plan import Plan
from tools.hia_cold_driver_frame import CALL_SHA256, PUT_SHA256, guarded_driver_frame
from tools.hia_cold_codec_loops import original_checked_driver_source
from tools.hia_native_seed_test_support import NativeSeeds


ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1
ORIGINAL_SOURCE_SHA256 = "5566029a44371bc4260d8fbe370eae41905e227bf150c47bfb48547c987efaf2"
ORIGINAL_ASSEMBLY_SHA256 = "42f9fdff43f738e1b932e28cc285b1cecaac93218760b273ff5b92831d8e051c"
ORIGINAL_NATIVE_SHA256 = "033cbeae835b5ee70b867cce824106070f26dab1ee2698b3de653e5eb076c4c7"
PROCESS_ROOTS = {
    "hia-independent-subprocess": "85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b",
    "hia-cold-process-owner": "c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6",
}
ENTRY = """def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    return call(o,w,word_load(s,0),word_load(s,8),word_load(s,16),word_load(s,24),word_load(s,32),word_load(s,40),word_load(s,48),word_load(s,56),word_load(s,64))
"""
BENCH = """def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    count = word_load(s,0)
    i = 0
    while i < count:
        call(o,w,i,i+1,i+2,i+3,i+4,i+5,i+6,i+7,i+8)
        i = i + 1
    return 1
"""


# Current-producer qualification has its own complete physical input ledger.
# It never changes the historical source, assembly, or default native digest.
_FRAME_LIMIT = 32 * 1024 * 1024
_FRAME_UNUSED_ROOT = "hia-cold-qualification-driver"


def _frame_require(condition, message):
    if not condition:
        raise ValueError(message)


def _frame_file(path):
    import stat
    path = Path(path)
    _frame_require(".." not in path.parts, "frame physical path contains parent traversal")
    path = path.absolute()
    parent = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    descriptor = None
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            os.close(parent)
            parent = child
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        first = os.fstat(descriptor)
        _frame_require(stat.S_ISREG(first.st_mode) and first.st_nlink == 1
                       and 0 <= first.st_size <= _FRAME_LIMIT,
                       "frame input must be one bounded regular file: " + str(path))
        chunks, remaining = [], first.st_size + 1
        while remaining:
            value = os.read(descriptor, min(remaining, 1 << 20))
            if not value:
                break
            chunks.append(value)
            remaining -= len(value)
        raw = b"".join(chunks)
        last = os.fstat(descriptor)
        fields = ("st_dev", "st_ino", "st_size", "st_mode", "st_nlink", "st_mtime_ns", "st_ctime_ns")
        identity = tuple(getattr(first, key) for key in fields)
        _frame_require(len(raw) == first.st_size
                       and identity == tuple(getattr(last, key) for key in fields),
                       "frame input changed during its complete physical capture: " + str(path))
        return raw, identity
    except OSError as error:
        raise ValueError("frame physical input is absent, redirected or unreadable: " + str(path)) from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


class FramePhysicalInputs:
    """Complete physical bytes and identity, including modes, before and after use."""

    def __init__(self):
        self._snapshots = {}

    def watch(self, path, expected=None):
        path = Path(path).absolute()
        raw, identity = _frame_file(path)
        if expected is not None:
            _frame_require(type(expected) is bytes and raw == expected,
                           "frame physical bytes differ from the held input: " + str(path))
        if path in self._snapshots:
            _frame_require(self._snapshots[path] == (raw, identity),
                           "frame captured input changed: " + str(path))
        else:
            self._snapshots[path] = (raw, identity)
        return raw

    def read(self, path):
        path = Path(path).absolute()
        _frame_require(path in self._snapshots, "frame input was not captured in this run: " + str(path))
        return self.watch(path)

    def check(self):
        for path in tuple(self._snapshots):
            self.read(path)

    def pins(self):
        return {str(path): {**pin(raw), "identity": list(identity), "mode": identity[3] & 0o7777}
                for path, (raw, identity) in sorted(self._snapshots.items())}


def frame_module_origins(root, modules):
    """Reject foreign or anonymous project producers, including namespace injection."""
    root = Path(root).resolve(strict=True)
    origins = {}
    for name, module in modules:
        if name not in ("hepta", "tools") and not name.startswith(("hepta.", "tools.")):
            continue
        path = getattr(module, "__file__", None)
        spec = getattr(module, "__spec__", None)
        if path is None:
            locations = None if spec is None else getattr(spec, "submodule_search_locations", None)
            own_path = getattr(module, "__path__", None)
            expected = [str(root / "tools")]
            _frame_require(name == "tools" and locations is not None and own_path is not None
                           and set(map(str, locations)) == set(expected)
                           and set(map(str, own_path)) == set(expected)
                           and getattr(spec, "origin", None) is None,
                           "frame project producer has no exact physical origin: " + name)
            origins[name] = {"namespace": expected}
            continue
        _frame_require(type(path) is str, "frame project producer origin is not a path: " + name)
        actual = Path(path).absolute()
        ordinary = root.joinpath(*name.split(".")).with_suffix(".py")
        package = root.joinpath(*name.split(".")) / "__init__.py"
        _frame_require(actual in (ordinary, package) and actual.resolve(strict=True) == actual,
                       "frame project producer was loaded outside its exact source root: " + name)
        if spec is not None and getattr(spec, "origin", None) is not None:
            _frame_require(Path(spec.origin).absolute() == actual,
                           "frame producer module and import specification differ: " + name)
        origins[name] = {"path": str(actual)}
    return origins


def frame_source_closure(root, initial):
    """Capture project import closure without executing imported candidate code."""
    import importlib.util
    import re
    root = Path(root).resolve(strict=True)
    physical = FramePhysicalInputs()
    pending = set(Path(path).absolute() for path in initial)
    done = set()

    def add_module(name):
        if not (name in ("hepta", "tools") or name.startswith(("hepta.", "tools."))):
            return
        parts = name.split(".")
        if any(not part.isidentifier() for part in parts):
            return
        for count in range(1, len(parts) + 1):
            package = root.joinpath(*parts[:count]) / "__init__.py"
            if package.is_file():
                pending.add(package)
        candidate = root.joinpath(*parts).with_suffix(".py")
        if candidate.is_file():
            pending.add(candidate)

    while pending:
        path = pending.pop()
        _frame_require(path.is_relative_to(root), "frame producer import escaped the source root")
        if path in done:
            continue
        done.add(path)
        raw = physical.watch(path)
        if path.suffix != ".py":
            continue
        relative = path.relative_to(root)
        module = ".".join(relative.with_suffix("").parts)
        package = module.rsplit(".", 1)[0] if relative.name != "__init__.py" else module.rsplit(".__init__", 1)[0]
        tree = ast.parse(raw, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    add_module(alias.name)
            elif isinstance(node, ast.ImportFrom):
                target = "." * node.level + (node.module or "")
                if node.level:
                    try:
                        target = importlib.util.resolve_name(target, package)
                    except (ImportError, ValueError):
                        continue
                add_module(target)
                for alias in node.names:
                    if alias.name != "*":
                        add_module(target + "." + alias.name)
            elif isinstance(node, ast.Constant) and type(node.value) is str:
                if re.fullmatch(r"(?:hepta|tools)(?:\.[A-Za-z_][A-Za-z_0-9]*)+", node.value):
                    add_module(node.value)
    return physical


class CurrentFrameCustody:
    def __init__(self, root, bootstrap, output, source_paths):
        from tools.hia_native_seed_test_support import PINS
        self.root = Path(root).resolve(strict=True)
        self.bootstrap = Path(bootstrap).resolve(strict=True)
        self.output = Path(output).resolve(strict=True)
        initial = [self.root / name for name in source_paths]
        origins = frame_module_origins(self.root, tuple(sys.modules.items()))
        initial.extend(Path(value["path"]) for value in origins.values() if "path" in value)
        self.inputs = frame_source_closure(self.root, initial)
        self.producer_paths = frozenset(self.inputs._snapshots)
        self.origins = origins
        self.bootstrap_pins = {}
        self.used_root_names = tuple(sorted((*PINS, *PROCESS_ROOTS)))
        for name in (*PINS, *PROCESS_ROOTS, _FRAME_UNUSED_ROOT):
            path = self.bootstrap / name
            raw = self.inputs.watch(path)
            expected = PINS.get(name, PROCESS_ROOTS.get(name))
            if expected is not None:
                _frame_require(sha256(raw).hexdigest() == expected,
                               "frame bootstrap root differs from its fixed original pin: " + name)
            physical = self.inputs.pins()[str(path)]
            self.bootstrap_pins[name] = {**physical, "used": name in self.used_root_names,
                                         "role": "compile" if name in PINS else
                                         "sealed-process-import" if name in PROCESS_ROOTS else "unused"}
        self.products = {}
        self.plan_records = []
        self._plan_frozen = []
        self.check()

    def check(self):
        origins = frame_module_origins(self.root, tuple(sys.modules.items()))
        for name, origin in origins.items():
            if "path" in origin:
                _frame_require(Path(origin["path"]) in self.producer_paths,
                               "frame loaded producer was not captured before use: " + name)
        self.inputs.check()
        self.origins = origins

    def source(self, raw, *, source_path=None):
        _frame_require(type(raw) is bytes, "frame compiler source must be held immutable bytes")
        names = [path for path, (value, _) in self.inputs._snapshots.items()
                 if path.suffix == ".hepta" and value == raw
                 and (path in self.producer_paths or self.products.get(str(path), {}).get("kind") == "authored-source")]
        _frame_require(names, "frame compiler source has no current physical source capture")
        if source_path is None:
            _frame_require(len(names) == 1,
                           "frame compiler source has multiple physical origins; select one explicitly")
            selected = names[0]
        else:
            selected = Path(source_path).absolute()
            _frame_require(selected in names,
                           "frame selected compiler source is not an admitted complete physical input")
        self.inputs.read(selected)
        return selected

    def product(self, path, raw, kind, producer=None):
        path = Path(path).absolute()
        _frame_require(path.is_relative_to(self.output) and path != self.output,
                       "frame product escaped this run's output directory")
        actual = self.inputs.watch(path, raw)
        row = {"kind": kind, "producer_call": producer, **pin(actual)}
        previous = self.products.get(str(path))
        _frame_require(previous is None or previous == row, "frame product origin was substituted")
        self.products[str(path)] = row
        return actual

    def bootstrap_bytes(self, name):
        _frame_require(name in self.used_root_names, "unused root is not an execution dependency")
        return self.inputs.read(self.bootstrap / name)

    def verify_plans(self, complete=False):
        expected = [(group, lane) for group in ("boundaries", "zero", "random", "driver-code")
                    for lane in ("old", "new")]
        if complete:
            _frame_require([(row["group"], row["lane"]) for row in self.plan_records] == expected,
                           "frame sealed plan inventory differs from all original four paired groups")
        _frame_require(len(self.plan_records) == len(self._plan_frozen)
                       and all(row == json.loads(frozen) for row, frozen in zip(self.plan_records, self._plan_frozen)),
                       "frame sealed execution receipt changed")
        for row in self.plan_records:
            directory = Path(row["output"])
            for name, value in row["files"].items():
                _frame_require(pin(self.inputs.read(directory / name)) == value,
                               "frame sealed execution evidence changed")
            journal = self.inputs.read(directory / "journal.hiaqj")
            receipt = self.inputs.read(directory / "stdout.bin")
            _frame_require(row["returncode"] == 0 and len(receipt) == 64
                           and receipt[:8] == b"HIAQOK01" and receipt[32:] == sha256(journal).digest()
                           and self.inputs.read(directory / "stderr.bin") == b"",
                           "frame sealed execution did not retain its complete successful return")

    def report(self):
        physical = self.inputs.pins()
        return {"schema": "hepta.hia.cold-frame-current-producer.v2",
                "source_root": str(self.root),
                "source_pins": {str(path.relative_to(self.root)): physical[str(path)]
                                for path in sorted(self.producer_paths)},
                "bootstrap": self.bootstrap_pins, "used_roots": list(self.used_root_names),
                "unused_roots": [_FRAME_UNUSED_ROOT], "module_origins": self.origins,
                "products": self.products, "sealed_executions": self.plan_records,
                "original_native_image_qualified": False, "whole_cold_qualified": False,
                "whole_native_delivery_qualified": False}


def _frame_sealed(name, raw, executable=False):
    fd = os.memfd_create(name, os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    try:
        point = 0
        while point < len(raw):
            written = os.write(fd, raw[point:])
            _frame_require(written > 0, "frame sealed input write did not advance")
            point += written
        os.fchmod(fd, 0o500 if executable else 0o400)
        os.lseek(fd, 0, 0)
        fcntl.fcntl(fd, 1033, 15)
        _frame_check_fd(fd, raw, executable)
        return fd
    except BaseException:
        os.close(fd)
        raise


def _frame_check_fd(fd, raw, executable=False):
    info = os.fstat(fd)
    _frame_require(info.st_size == len(raw) and info.st_mode & 0o7777 == (0o500 if executable else 0o400)
                   and fcntl.fcntl(fd, 1034) == 15
                   and os.pread(fd, len(raw) + 1, 0) == raw,
                   "frame held descriptor is not the complete four-seal input")


class CurrentFrameSeeds(NativeSeeds):
    """Same native call graph, with held inputs and independently reread receipts."""

    def __init__(self, source, bootstrap, output, custody):
        from tools.hia_native_seed_test_support import PINS
        self.custody = custody
        self._stack = []
        self._proofs = []
        self._compiles = []
        self._artifacts = {}
        self._products = {}
        self._saved = {}
        custody.check()
        super().__init__(source, bootstrap, output)
        self.physical_calls = self.output / "physical-calls"
        self.physical_calls.mkdir(mode=0o700)
        for name in PINS:
            path = self.output / name
            raw = custody.bootstrap_bytes(name)
            custody.inputs.watch(path, raw)
            self._artifacts[str(path)] = {"kind": "fixed-root", "root": name, "producer_call": None,
                                          **pin(raw)}
        custody.check()

    def _consume(self, index):
        _frame_require(type(index) is int and 0 <= index < len(self._proofs),
                       "frame predecessor is not a completed invocation in this run")
        row = json.loads(self._proofs[index])
        _frame_require(row["returncode"] == 0 and row["stderr_bytes"] == 0,
                       "frame predecessor invocation did not complete successfully")
        raw = self.custody.inputs.read(self.physical_calls / ("call-%04d.stdout.bin" % index))
        _frame_require(pin(raw) == {"bytes": row["stdout_bytes"], "sha256": row["stdout_sha256"]},
                       "frame predecessor stdout differs from its invocation receipt")
        return raw

    def _compile_by_call(self, index):
        matches = [row for row in self._compiles if row["backend_call"] == index]
        _frame_require(len(matches) == 1, "frame output lacks one complete current compile chain")
        return matches[0]

    def _find_output(self, raw, kind, source_basename=None):
        for index in range(len(self._proofs) - 1, -1, -1):
            row = json.loads(self._proofs[index])
            if row["input_kind"] != kind or row["stdout_bytes"] != len(raw) or row["stdout_sha256"] != sha256(raw).hexdigest():
                continue
            if self._consume(index) != raw:
                continue
            if source_basename is not None:
                if Path(self._compile_by_call(index)["source_path"]).name != source_basename:
                    continue
            return index
        raise ValueError("frame artifact has no matching physical producer invocation in this run")

    def _register_generated_tool(self, tool):
        key = str(tool)
        if key in self._artifacts:
            return self._artifacts[key]
        _frame_require(tool.parent == self.output
                       and tool.name in ("seed-packer", "seed-word", "seed-cold-endian-shift", "seed-cold-bulk-word"),
                       "frame executable is not an admitted current-run tool")
        raw, _ = _frame_file(tool)
        index = self._find_output(raw, "flat-pack")
        produced = json.loads(self._proofs[index])
        source = self._compile_by_call(produced["dependencies"][0])
        expected = ("seed_backend_filter_packer.hepta" if tool.name == "seed-packer"
                    else "seed_" + tool.name.removeprefix("seed-").replace("-", "_") + "_backend.hepta")
        _frame_require(Path(source["source_path"]).name == expected,
                       "frame generated backend has a mixed source identity")
        self.custody.product(tool, raw, "generated-tool", index)
        row = {"kind": "generated-tool", "producer_call": index, "source_path": source["source_path"], **pin(raw)}
        self._artifacts[key] = row
        return row

    def _describe_input(self, tool, raw, args):
        name = tool.name
        context = self._stack[-1] if self._stack else None
        if name == "hia-seed-assembly":
            _frame_require(context is not None and tuple(args) == ("--agent-compact",),
                           "frame assembly input or argv differs from the original compiler entry")
            _frame_require(raw == self.custody.inputs.read(Path(context["source_path"])),
                           "frame assembly did not consume its held physical source")
            return "assembly", [], context["source_path"]
        _frame_require(not args, "frame native producer received undeclared arguments")
        if name == "hia-seed-projector":
            _frame_require(context is not None and "assembly_call" in context,
                           "frame projection lacks this compile's assembly invocation")
            dependency = context["assembly_call"]
            _frame_require(raw == b"[" + self._consume(dependency) + b',"f0",1]',
                           "frame projection input differs from its current assembly stdout")
            return "projection", [dependency], None
        if name == "hia-seed-backend" or name in ("seed-word", "seed-cold-endian-shift", "seed-cold-bulk-word"):
            _frame_require(context is not None and "projector_call" in context,
                           "frame backend lacks this compile's projection invocation")
            expected = "hia-seed-backend" if context["profile"] == "v1" else "seed-" + context["profile"]
            _frame_require(name == expected, "frame backend and complete source profile differ")
            dependency = context["projector_call"]
            _frame_require(raw == self._consume(dependency),
                           "frame backend input differs from its current projection stdout")
            return "backend", [dependency], None
        if name in ("hia-seed-filter-pack", "seed-packer"):
            _frame_require(len(raw) >= 16 and raw[:8] == b"HIAFLT01"
                           and struct.unpack_from("<Q", raw, 8)[0] == len(raw) - 16,
                           "frame flat pack input differs from its exact original framing")
            dependency = self._find_output(raw[16:], "backend")
            return "flat-pack", [dependency], None
        if name == "sha-packer":
            _frame_require(len(raw) >= 24 and raw[:8] == b"HIASHA01", "frame SHA pack framing differs")
            first, second = struct.unpack_from("<2Q", raw, 8)
            _frame_require(first > 0 and second > 0 and len(raw) == 24 + first + second,
                           "frame SHA pack lengths differ")
            dependencies = [
                self._find_output(raw[24:24 + first], "backend", "cold_sha256_stream.hepta"),
                self._find_output(raw[24 + first:], "backend", "cold_sha256_nonalias_rolling.hepta")]
            return "sha-pack", dependencies, None
        if name == "driver-packer":
            _frame_require(len(raw) >= 24 and raw[:8] == b"HIAQDP01", "frame driver pack framing differs")
            first, second = struct.unpack_from("<2Q", raw, 8)
            _frame_require(first > 0 and second > 0 and len(raw) == 24 + first + second,
                           "frame driver pack lengths differ")
            dependencies = [self._find_output(raw[24:24 + first], "backend"),
                            self._find_output(raw[24 + first:], "sha-pack")]
            source = self._compile_by_call(dependencies[0])
            _frame_require(Path(source["source_path"]).name in ("old-driver.hepta", "new-driver.hepta"),
                           "frame driver pack mixed an unrelated source domain")
            return "driver-pack", dependencies, None
        raise ValueError("frame producer is not in the original native call graph: " + name)

    def _artifact(self, tool):
        tool = Path(tool).absolute()
        row = self._register_generated_tool(tool)
        raw = self.custody.inputs.read(tool)
        _frame_require(pin(raw) == {"bytes": row["bytes"], "sha256": row["sha256"]},
                       "frame actual producer artifact changed")
        _frame_require(self.custody.inputs._snapshots[tool][1][3] & 0o7777 == 0o500,
                       "frame producer executable mode differs")
        if row["producer_call"] is not None:
            _frame_require(raw == self._consume(row["producer_call"]),
                           "frame producer no longer matches its current construction stdout")
        return tool, raw, row

    def invoke(self, tool, raw, *args):
        _frame_require(type(raw) is bytes, "frame invocation input must be complete immutable bytes")
        self.custody.check()
        tool, artifact, origin = self._artifact(tool)
        kind, dependencies, source_path = self._describe_input(tool, raw, args)
        index = len(self._proofs)
        input_path = self.physical_calls / ("call-%04d.input.bin" % index)
        with input_path.open("xb") as stream:
            stream.write(raw)
        input_path.chmod(0o400)
        self.custody.inputs.watch(input_path, raw)
        held = self.custody.inputs.read(input_path)
        descriptor = _frame_sealed(tool.name, artifact, executable=True)
        row = None
        try:
            argv = ["/proc/self/fd/" + str(descriptor), *args]
            result = subprocess.run(argv, input=held, capture_output=True, timeout=30,
                                    pass_fds=(descriptor,),
                                    env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"})
            _frame_check_fd(descriptor, artifact, True)
            stdout_path = self.physical_calls / ("call-%04d.stdout.bin" % index)
            stderr_path = self.physical_calls / ("call-%04d.stderr.bin" % index)
            for path, value in ((stdout_path, result.stdout), (stderr_path, result.stderr)):
                with path.open("xb") as stream:
                    stream.write(value)
                path.chmod(0o400)
                self.custody.inputs.watch(path, value)
            row = {"index": index, "tool": str(tool), "tool_sha256": sha256(artifact).hexdigest(),
                   "artifact_origin": json.loads(json.dumps(origin, sort_keys=True)),
                   "argv": [str(tool), *args], "executed_argv": argv,
                   "executed_fd": descriptor, "executed_fd_mode": 0o500, "executed_fd_seals": 15,
                   "input_kind": kind, "dependencies": dependencies, "source_path": source_path,
                   "input_path": str(input_path), "input_bytes": len(held), "input_sha256": sha256(held).hexdigest(),
                   "returncode": result.returncode, "stdout_bytes": len(result.stdout),
                   "stdout_sha256": sha256(result.stdout).hexdigest(), "stdout_path": str(stdout_path),
                   "stderr_bytes": len(result.stderr), "stderr_hex": result.stderr.hex(),
                   "stderr_path": str(stderr_path), "timeout_seconds": 30}
            self.calls.append(row)
            self._proofs.append(json.dumps(row, sort_keys=True, separators=(",", ":")))
            _frame_require(result.returncode == 0 and result.stdout and not result.stderr,
                           "frame actual native producer did not return its original successful shape")
            self.custody.check()
            self._artifact(tool)
            # The receiver's first use rereads the physical stdout of this call.
            return self._consume(index)
        finally:
            os.close(descriptor)

    def compile(self, source, profile="v1", *, source_path=None):
        source_path = self.custody.source(source, source_path=source_path)
        _frame_require(profile in ("v1", "word", "cold-endian-shift", "cold-bulk-word"),
                       "frame compile profile is outside the original finite domain")
        context = {"source_path": str(source_path), "source": pin(source), "profile": profile}
        self._stack.append(context)
        try:
            core = self.invoke(self.output / "hia-seed-assembly", source, "--agent-compact")
            context["assembly_call"] = len(self._proofs) - 1
            projected = self.invoke(self.output / "hia-seed-projector", b"[" + core + b',"f0",1]')
            context["projector_call"] = len(self._proofs) - 1
            backend = self.backend(profile)
            flat = self.invoke(backend, self._consume(context["projector_call"]))
            context["backend_call"] = len(self._proofs) - 1
            self._compiles.append(json.loads(json.dumps(context, sort_keys=True)))
            return flat
        finally:
            _frame_require(self._stack and self._stack[-1] is context,
                           "frame nested compile context was substituted")
            self._stack.pop()

    def record_product(self, path, raw, executable=False):
        path = Path(path).absolute()
        if path.suffix == ".hepta":
            self.custody.product(path, raw, "authored-source")
            return
        if path.name == "sha.flat":
            index = self._find_output(raw, "sha-pack")
        elif path.suffix == ".flat":
            index = self._find_output(raw, "backend", path.stem + ".hepta")
        elif path.name in ("driver-packer", "sha-packer"):
            index = self._find_output(raw, "flat-pack")
            frame = json.loads(self._proofs[index])
            source = self._compile_by_call(frame["dependencies"][0])
            expected = ("cold_qualification_driver_packer.hepta" if path.name == "driver-packer"
                        else "cold_sha256_alias_packer.hepta")
            _frame_require(Path(source["source_path"]).name == expected,
                           "frame packaged executable came from the wrong current compile")
        elif path.name in ("old-driver", "new-driver"):
            index = self._find_output(raw, "driver-pack")
            frame = json.loads(self._proofs[index])
            source = self._compile_by_call(frame["dependencies"][0])
            _frame_require(Path(source["source_path"]).name == path.name + ".hepta",
                           "frame paired driver and current source differ")
        else:
            raise ValueError("frame produced artifact has no declared current-run role")
        self.custody.product(path, raw, "native-product", index)
        self._products[str(path)] = index
        if executable:
            self._artifacts[str(path)] = {"kind": "native-product", "producer_call": index, **pin(raw)}

    def _reconstruct_input(self, row):
        kind, dependencies = row["input_kind"], row["dependencies"]
        if kind == "assembly":
            _frame_require(dependencies == [] and row["source_path"] is not None,
                           "frame assembly source receipt differs")
            return self.custody.inputs.read(Path(row["source_path"]))
        _frame_require(row["source_path"] is None, "frame non-source invocation claimed a direct source")
        if kind == "projection":
            _frame_require(len(dependencies) == 1
                           and json.loads(self._proofs[dependencies[0]])["input_kind"] == "assembly",
                           "frame projection predecessor differs")
            return b"[" + self._consume(dependencies[0]) + b',"f0",1]'
        if kind == "backend":
            _frame_require(len(dependencies) == 1
                           and json.loads(self._proofs[dependencies[0]])["input_kind"] == "projection",
                           "frame backend predecessor differs")
            return self._consume(dependencies[0])
        if kind == "flat-pack":
            _frame_require(len(dependencies) == 1, "frame flat pack predecessor count differs")
            self._compile_by_call(dependencies[0])
            value = self._consume(dependencies[0])
            return b"HIAFLT01" + struct.pack("<Q", len(value)) + value
        if kind in ("sha-pack", "driver-pack"):
            _frame_require(len(dependencies) == 2, "frame paired pack predecessor count differs")
            first, second = (self._consume(index) for index in dependencies)
            return (b"HIASHA01" if kind == "sha-pack" else b"HIAQDP01") + struct.pack("<2Q", len(first), len(second)) + first + second
        raise ValueError("frame receipt has an undeclared input kind")

    def verify(self, complete=False):
        for path, snapshot in self._saved.items():
            _frame_require(_frame_file(path) == snapshot, "frame persisted construction receipt changed")
        self.custody.check()
        _frame_require(len(self.calls) == len(self._proofs), "frame invocation ledger length changed")
        for index, frozen in enumerate(self._proofs):
            row = json.loads(frozen)
            _frame_require(self.calls[index] == row and row["index"] == index,
                           "frame invocation receipt or argv changed after execution")
            _frame_require(all(type(value) is int and 0 <= value < index for value in row["dependencies"]),
                           "frame invocation borrowed a future or foreign producer")
            tool, artifact, origin = self._artifact(Path(row["tool"]))
            _frame_require(row["artifact_origin"] == origin and row["tool_sha256"] == sha256(artifact).hexdigest(),
                           "frame invocation producer identity changed")
            expected_args = ["--agent-compact"] if row["input_kind"] == "assembly" else []
            _frame_require(row["argv"] == [str(tool), *expected_args]
                           and row["executed_argv"] == ["/proc/self/fd/" + str(row["executed_fd"]), *expected_args]
                           and type(row["executed_fd"]) is int and row["executed_fd"] >= 0
                           and row["executed_fd_mode"] == 0o500 and row["executed_fd_seals"] == 15
                           and row["timeout_seconds"] == 30,
                           "frame invocation argv, sealed descriptor or original budget differs")
            expected = self._reconstruct_input(row)
            physical = self.custody.inputs.read(self.physical_calls / ("call-%04d.input.bin" % index))
            _frame_require(physical == expected and len(physical) == row["input_bytes"]
                           and sha256(physical).hexdigest() == row["input_sha256"],
                           "frame invocation input differs from its actual current predecessors")
            self._consume(index)
            _frame_require(self.custody.inputs.read(self.physical_calls / ("call-%04d.stderr.bin" % index)) == b"",
                           "frame invocation stderr changed after success")
        for compile_row in self._compiles:
            source = self.custody.inputs.read(Path(compile_row["source_path"]))
            assembly, projector, backend = (json.loads(self._proofs[compile_row[key]])
                                           for key in ("assembly_call", "projector_call", "backend_call"))
            expected_backend = "hia-seed-backend" if compile_row["profile"] == "v1" else "seed-" + compile_row["profile"]
            _frame_require(compile_row["source"] == pin(source)
                           and assembly["input_kind"] == "assembly" and assembly["source_path"] == compile_row["source_path"]
                           and projector["input_kind"] == "projection" and projector["dependencies"] == [compile_row["assembly_call"]]
                           and backend["input_kind"] == "backend" and backend["dependencies"] == [compile_row["projector_call"]]
                           and Path(backend["tool"]).name == expected_backend,
                           "frame complete compile chain was substituted")
        for path, index in self._products.items():
            _frame_require(self.custody.inputs.read(Path(path)) == self._consume(index),
                           "frame public product differs from its actual invocation stdout")
            _frame_require(self.custody.products[path]["producer_call"] == index,
                           "frame product receipt origin changed")
        if complete:
            expected = [
                ("seed_cold_bulk_word_backend.hepta", "v1"), ("seed_backend_filter_packer.hepta", "v1"),
                ("old-frame.hepta", "cold-bulk-word"), ("new-frame.hepta", "cold-bulk-word"),
                ("old-benchmark.hepta", "cold-bulk-word"), ("new-benchmark.hepta", "cold-bulk-word"),
                ("cold_qualification_driver_packer.hepta", "v1"), ("seed_word_backend.hepta", "v1"),
                ("cold_sha256_stream.hepta", "word"), ("seed_cold_endian_shift_backend.hepta", "v1"),
                ("cold_sha256_nonalias_rolling.hepta", "cold-endian-shift"), ("cold_sha256_alias_packer.hepta", "word"),
                ("old-driver.hepta", "cold-bulk-word"), ("new-driver.hepta", "cold-bulk-word")]
            _frame_require([(Path(row["source_path"]).name, row["profile"]) for row in self._compiles] == expected
                           and len(self._proofs) == 51, "frame original 14-compile/51-invocation domain changed")
            _frame_require({row[key] for row in self._compiles
                            for key in ("assembly_call", "projector_call", "backend_call")}
                           == {index for index, frozen in enumerate(self._proofs)
                               if json.loads(frozen)["input_kind"] in ("assembly", "projection", "backend")},
                           "frame compilation omitted or borrowed a native invocation")
        return {"invocations": len(self._proofs), "compiles": len(self._compiles)}

    def save(self):
        from tools.hia_native_seed_test_support import PINS
        record = {"scope": "current physical producer component diagnostic; not complete cold qualification",
                  "root_pins": PINS, "calls": self.calls, "compiles": self._compiles,
                  "artifacts": self._artifacts, "products": self._products,
                  "original_native_image_qualified": False, "whole_cold_qualified": False,
                  "whole_native_delivery_qualified": False}
        for path, snapshot in self._saved.items():
            _frame_require(_frame_file(path) == snapshot, "frame persisted construction receipt changed before update")
        for name, value in (("construction.json", record), ("current-source-producer.json", self.custody.report())):
            path = self.output / name
            raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
            path.write_bytes(raw)
            observed = _frame_file(path)
            _frame_require(observed[0] == raw, "frame construction receipt publication changed")
            self._saved[path] = observed

def _frame_write_failure(output, report, error):
    report["passed"] = False
    report["original_native_image_qualified"] = False
    report["whole_cold_qualified"] = False
    report["whole_native_delivery_qualified"] = False
    report["finalization_error"] = type(error).__name__ + ": " + str(error)
    temporary = output / "qualification.failed.json"
    temporary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    os.replace(temporary, output / "qualification.json")


def _frame_save_current(output, report, seeds, custody):
    """Publish PASS only after complete live receipts and the terminal reread."""
    complete = report.get("passed") is True
    try:
        _frame_require(report.get("mode") == "current-source-compiler"
                       and report.get("original_native_image_qualified") is False
                       and report.get("whole_cold_qualified") is False
                       and report.get("whole_native_delivery_qualified") is False,
                       "frame qualification modes or authority claims were mixed")
        observed = seeds.verify(complete=complete)
        custody.verify_plans(complete=complete)
        if complete:
            _frame_require(report["counts"] == {
                "complete-overlap": 143, "source-argument-capture": 70,
                "short-views-and-partial-writes": 2340, "short-source-before-call": 216,
                "poisoned-owner-bytes": 45}, "frame original complete 2814-case domain changed")
            _frame_require([row["output_offset"] for row in report["benchmarks"]] == [128, 135, 192]
                           and all(row["calls_each_sample"] == 200000
                                   and set(row["process_time_ns"]) == {"old", "new"}
                                   and all(len(values) == 6 for values in row["process_time_ns"].values())
                                   for row in report["benchmarks"]),
                           "frame original benchmark rounds or call counts changed")
            _frame_require([row["group"] for row in report["plans"]] ==
                           ["boundaries", "zero", "random", "driver-code"],
                           "frame original sealed plan groups changed")
        report["current_source_compiler"] = {
            **observed, "source_files": len(custody.producer_paths),
            "bootstrap_files": len(custody.bootstrap_pins), "used_roots": list(custody.used_root_names),
            "unused_roots": [_FRAME_UNUSED_ROOT], "sealed_executions": len(custody.plan_records),
            "original_source_sha256": ORIGINAL_SOURCE_SHA256,
            "original_assembly_sha256": ORIGINAL_ASSEMBLY_SHA256,
            "original_native_image_qualified": False,
            "complete_physical_receipts_verified": True,
            "construction_receipts": {path.name: pin(snapshot[0]) for path, snapshot in seeds._saved.items()}}
        report["original_native_image_qualified"] = False
        temporary = output / "qualification.pending.json"
        temporary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        custody.check()
        seeds.verify(complete=complete)
        custody.verify_plans(complete=complete)
        os.replace(temporary, output / "qualification.json")
    except BaseException as error:
        _frame_write_failure(output, report, error)
        raise



def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def sources():
    framed = original_checked_driver_source(policy_source(digest_memo=False))
    tree = ast.parse(framed)
    call = next(node for node in tree.body if node.name == "call")
    call.body = call.body[1:]
    old = ast.unparse(tree) + "\n"
    assert sha256(old.encode()).hexdigest() == ORIGINAL_SOURCE_SHA256
    assert guarded_driver_frame(old) == framed
    new = policy_source()
    # The current whole driver may add a separately qualified memo,
    # while the exact frame helpers retain their original semantics.
    for helper in ("call", "put"):
        frame_node = next(node for node in ast.parse(framed).body if node.name == helper)
        current_node = next(node for node in ast.parse(new).body if node.name == helper)
        assert ast.dump(frame_node) == ast.dump(current_node)
    for name, digest in (("call", CALL_SHA256), ("put", PUT_SHA256)):
        node = next(node for node in ast.parse(old).body if node.name == name)
        assert sha256(ast.get_source_segment(old, node).encode()).hexdigest() == digest
    return {"old": old, "new": new}


def helpers(source, entry):
    nodes = {node.name: ast.get_source_segment(source, node) for node in ast.parse(source).body}
    return entry + "\n" + nodes["call"] + "\n\n" + nodes["put"]


def memory_call(image, before, source_at, source_size, output_at, output_size, work_at, work_size):
    # All three views share one allocation, so out-of-view writes and any
    # captured-argument reload after an overlapping write remain observable.
    shared = mmap.mmap(-1, len(before), flags=mmap.MAP_SHARED,
                       prot=mmap.PROT_READ | mmap.PROT_WRITE)
    shared[:] = before
    address = ctypes.addressof(ctypes.c_char.from_buffer(shared))
    # A pipe-based core collector may ignore RLIMIT_CORE=0.  Resolve the
    # Linux control before fork, then suppress dumps only in this owned child;
    # kernel SIGILL and the complete shared allocation remain observable.
    prctl = ctypes.CDLL(None, use_errno=True).prctl
    prctl.argtypes = (ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                     ctypes.c_ulong, ctypes.c_ulong)
    prctl.restype = ctypes.c_int
    pid = os.fork()
    if pid == 0:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        signal.alarm(3)
        if prctl(4, 0, 0, 0, 0) != 0 or prctl(3, 0, 0, 0, 0) != 0:
            os._exit(125)
        result = image._entry(address + source_at, source_size,
                              address + output_at, output_size,
                              address + work_at, work_size)
        struct.pack_into("<Q", shared, len(before) - 8, result)
        os._exit(0)
    _, status = os.waitpid(pid, 0)
    after = shared[:]
    shared.close()
    assert not (os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGALRM), "native frame did not terminate"
    return status, after


def expected_memory(before, source_at, source_size, output_at, output_size, work_at, work_size):
    expected = bytearray(before)
    if source_size < 72:
        # Each argument is one original atomic word load; call has not begun.
        return bytes(expected), {"view": "source", "offset": (source_size // 8) * 8,
                                 "completed_byte_stores": 0}
    captured = struct.unpack_from("<9Q", before, source_at)
    completed = 0
    for name, address, extent, offset, value in [
            ("work", work_at, work_size, 0, captured[0]),
            *(("output", output_at, output_size, i * 8, value)
              for i, value in enumerate(captured[1:]))]:
        for j, byte in enumerate(struct.pack("<Q", value)):
            if offset + j >= extent:
                return bytes(expected), {"view": name, "offset": offset + j,
                                         "completed_byte_stores": completed}
            expected[address + offset + j] = byte
            completed += 1
    struct.pack_into("<Q", expected, len(before) - 8, 1)
    return bytes(expected), None


def sealed(name, raw):
    fd = os.memfd_create(name, os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    with os.fdopen(os.dup(fd), "wb") as stream:
        stream.write(raw)
    os.lseek(fd, 0, 0)
    # Linux F_ADD_SEALS and all four immutable-file seals. Some supported
    # CPython distributions omit these names while exposing fcntl itself.
    fcntl.fcntl(fd, 1033, 15)
    return fd


def run_plan(output, executable, bootstrap, plan, sample, *, custody=None):
    output.mkdir(mode=0o700)
    fds = []
    held_descriptors = []
    try:
        directory = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
        fds.append(directory)
        imports = []
        if custody is not None:
            custody.check()
            executable = Path(executable).absolute()
            _frame_require(str(executable) in custody.products
                           and custody.products[str(executable)]["kind"] == "native-product"
                           and custody.products[str(executable)]["producer_call"] is not None,
                           "frame sealed driver was not produced by this run")
            executable_raw = custody.inputs.read(executable)
            executable_fd = _frame_sealed("driver", executable_raw, executable=True)
            fds.append(executable_fd)
            held_descriptors.append((executable_fd, executable_raw, True))
            command = ["/proc/self/fd/" + str(executable_fd)]
            original_imports = (("fast", custody.bootstrap_bytes("hia-independent-subprocess")),
                                ("cold", custody.bootstrap_bytes("hia-cold-process-owner")),
                                ("sample", sample))
        else:
            command = [str(executable)]
            original_imports = (("fast", (bootstrap / "hia-independent-subprocess").read_bytes()),
                                ("cold", (bootstrap / "hia-cold-process-owner").read_bytes()),
                                ("sample", sample))
        for alias, raw in original_imports:
            if custody is None:
                fd = sealed(alias, raw)
            else:
                is_executable = alias in ("fast", "cold")
                fd = _frame_sealed(alias, raw, executable=is_executable)
                held_descriptors.append((fd, raw, is_executable))
            fds.append(fd)
            imports.append((alias, fd, raw))
        plan_raw = plan.pack()
        plan_fd = sealed("plan", plan_raw) if custody is None else _frame_sealed("plan", plan_raw)
        if custody is not None:
            held_descriptors.append((plan_fd, plan_raw, False))
        journal_fd = os.open(output / "journal.hiaqj", os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        fds.extend((plan_fd, journal_fd))
        request = struct.pack("<11Q", int.from_bytes(b"HIAQDR01", "little"), os.getpid(),
                              time.monotonic_ns() + 180_000_000_000, directory,
                              imports[0][1], imports[1][1], plan_fd, journal_fd,
                              len(imports), len(plan_raw), len(plan.nodes))
        request += sha256(plan_raw).digest() + bytes(8)
        for alias, fd, raw in imports:
            request += struct.pack("<4Q", fd, len(raw), len(alias), 0)
            request += sha256(raw).digest() + alias.encode().ljust(128, b"\0")
        request_fd = sealed("request", request) if custody is None else _frame_sealed("request", request)
        if custody is not None:
            held_descriptors.append((request_fd, request, False))
            custody.check()
            for fd, raw, is_executable in held_descriptors:
                _frame_check_fd(fd, raw, is_executable)
        fds.append(request_fd)
        began = time.monotonic_ns()
        child = subprocess.run(command, stdin=request_fd,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               pass_fds=fds, timeout=183,
                               env={"PATH": "", "LANG": "C", "LC_ALL": "C"})
        elapsed = time.monotonic_ns() - began
        (output / "stdout.bin").write_bytes(child.stdout)
        (output / "stderr.bin").write_bytes(child.stderr)
        (output / "plan.bin").write_bytes(plan_raw)
        actual = (output / "journal.hiaqj").read_bytes()
        assert child.returncode == 0 and not child.stderr and len(child.stdout) == 64
        assert child.stdout[:8] == b"HIAQOK01" and child.stdout[32:] == sha256(actual).digest()
        result = {"nodes": len(plan.nodes), "plan": pin(plan_raw), "sample": pin(sample),
                  "elapsed_ns": elapsed, "returncode": child.returncode,
                  "journal": pin(actual), "receipt": pin(child.stdout)}
        if custody is not None:
            for fd, raw, is_executable in held_descriptors:
                _frame_check_fd(fd, raw, is_executable)
            (output / "request.bin").write_bytes(request)
            (output / "sample.bin").write_bytes(sample)
            group, lane = output.name.rsplit("-", 1)
            execution = {"schema": "hepta.hia.frame-sealed-execution.v1", "group": group, "lane": lane,
                         "output": str(output), "driver": str(executable), "driver_pin": pin(executable_raw),
                         "driver_producer_call": custody.products[str(executable)]["producer_call"],
                         "argv": command, "returncode": child.returncode,
                         "body_seconds": 180, "cleanup_seconds": 3, "subprocess_timeout_seconds": 183,
                         "imports": {alias: pin(raw) for alias, _, raw in imports},
                         "held_descriptors": [{"fd": fd, "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                                               "mode": 0o500 if is_executable else 0o400, "seals": 15}
                                              for fd, raw, is_executable in held_descriptors],
                         "whole_cold_qualified": False}
            (output / "execution.json").write_text(json.dumps(execution, sort_keys=True, indent=2) + "\n")
            names = ("journal.hiaqj", "stdout.bin", "stderr.bin", "plan.bin", "request.bin", "sample.bin", "execution.json")
            files = {name: pin(custody.inputs.watch(output / name)) for name in names}
            record = {"group": group, "lane": lane, "output": str(output), "files": files,
                      "returncode": child.returncode}
            custody.plan_records.append(record)
            custody._plan_frozen.append(json.dumps(record, sort_keys=True, separators=(",", ":")))
            custody.check()
            custody.verify_plans()
            result["current_physical_execution"] = pin((output / "execution.json").read_bytes())
        return result
    finally:
        for fd in reversed(fds):
            os.close(fd)


def qualify(bootstrap, output, *, mode="original"):
    if type(mode) is not str or mode not in ("original", "current-source-compiler"):
        raise ValueError("unknown cold frame qualification mode")
    if mode == "current-source-compiler" and sys.flags.optimize != 0:
        raise ValueError("current frame qualification requires all original assertions")
    bootstrap = Path(bootstrap).resolve()
    output = Path(output).resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.cold-driver-frame-qualification.v1", "passed": False,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "historical_qualification_reused": False,
              "budget_cleanup_and_trace_changed": False,
              "scope": __doc__, "products": {}, "counts": {}, "plans": [], "benchmarks": []}
    report["mode"] = mode
    report["original_native_image_qualified"] = False
    report["environment"] = {"python": sys.version, "executable": sys.executable,
                              "uname": tuple(os.uname()), "cpu_affinity": sorted(os.sched_getaffinity(0)),
                              "pid": os.getpid()}
    paths = ("tools/hia_cold_driver_frame.py", "tools/qualify_hia_cold_driver_frame.py",
             "tools/hia_cold_chunk_digest_memo.py",
             "tools/hia_cold_qualification_driver_syscalls.S",
             "tools/generate_hia_cold_qualification_driver.py", "tools/hia_cold_byte_loops.py",
             "tools/hia_cold_codec_loops.py", "tools/generate_hia_cold_document.py",
             "tools/hia_native_seed_test_support.py", "hepta/hia_json_preflight_native.py",
             "examples/hia_bootstrap/cold_qualification_driver.hepta",
             "examples/hia_bootstrap/cold_qualification_driver_packer.hepta",
             *("examples/hia_bootstrap/" + name + ".hepta" for name in
               ("cold_sha256_stream", "cold_sha256_nonalias_rolling", "cold_sha256_alias_packer",
                "seed_word_backend", "seed_cold_endian_shift_backend", "seed_cold_bulk_word_backend",
                "seed_backend_filter_packer")))
    captured = {name: (ROOT / name).read_bytes() for name in paths}
    report["source_pins"] = {name: pin(raw) for name, raw in captured.items()}
    report["process_roots"] = {name: pin((bootstrap / name).read_bytes()) for name in PROCESS_ROOTS}
    for name, digest in PROCESS_ROOTS.items():
        assert report["process_roots"][name]["sha256"] == digest, name
    custody = (CurrentFrameCustody(ROOT, bootstrap, output, paths)
               if mode == "current-source-compiler" else None)
    seeds = (CurrentFrameSeeds(ROOT, bootstrap, output / "construction", custody)
             if custody is not None else NativeSeeds(ROOT, bootstrap, output / "construction"))
    began = time.monotonic_ns()
    log = (output / "cases.jsonl").open("x", buffering=1)

    def save():
        seeds.save()
        report["elapsed_ns"] = time.monotonic_ns() - began
        if custody is None:
            report["original_native_image_qualified"] = report["passed"]
            (output / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        else:
            _frame_save_current(output, report, seeds, custody)

    def publish(name, raw, executable=False):
        path = output / name
        path.write_bytes(raw)
        path.chmod(0o500 if executable else 0o400)
        report["products"][name] = pin(raw)
        if custody is not None:
            seeds.record_product(path, raw, executable)
        return path

    def compile_source(name, text):
        raw = render_assembly(bulk_word_document(text, name.replace("-", "_"))).encode()
        source_path = publish(name + ".hepta", raw)
        flat = (seeds.compile(raw, "cold-bulk-word", source_path=source_path)
                if custody is not None else seeds.compile(raw, "cold-bulk-word"))
        publish(name + ".flat", flat)
        return NativeHiaJsonImage(flat, sha256(flat).hexdigest())

    try:
        source = sources()
        frames = {name: compile_source(name + "-frame", helpers(text, ENTRY)) for name, text in source.items()}
        benches = {name: compile_source(name + "-benchmark", helpers(text, BENCH)) for name, text in source.items()}
        drivers = {}
        packer = seeds.compile(captured["examples/hia_bootstrap/cold_qualification_driver_packer.hepta"], "v1")
        packer = seeds.invoke(output / "construction/hia-seed-filter-pack",
                              b"HIAFLT01" + struct.pack("<Q", len(packer)) + packer)
        packer = publish("driver-packer", packer, executable=True)
        fallback = seeds.compile(captured["examples/hia_bootstrap/cold_sha256_stream.hepta"], "word")
        fast = seeds.compile(captured["examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta"], "cold-endian-shift")
        sha_packer = seeds.compile(captured["examples/hia_bootstrap/cold_sha256_alias_packer.hepta"], "word")
        sha_packer = seeds.invoke(output / "construction/hia-seed-filter-pack",
                                  b"HIAFLT01" + struct.pack("<Q", len(sha_packer)) + sha_packer)
        sha_packer = publish("sha-packer", sha_packer, executable=True)
        sha = seeds.invoke(sha_packer, b"HIASHA01" + struct.pack("<2Q", len(fallback), len(fast)) + fallback + fast)
        publish("sha.flat", sha)
        for name, text in source.items():
            raw = render_assembly(bulk_word_document(text, "cold_qualification_driver")).encode()
            if name == "old":
                assert sha256(raw).hexdigest() == ORIGINAL_ASSEMBLY_SHA256
            else:
                assert raw == captured["examples/hia_bootstrap/cold_qualification_driver.hepta"]
            source_path = publish(name + "-driver.hepta", raw)
            flat = (seeds.compile(raw, "cold-bulk-word", source_path=source_path)
                    if custody is not None else seeds.compile(raw, "cold-bulk-word"))
            if name == "old" and mode == "original":
                assert sha256(flat).hexdigest() == ORIGINAL_NATIVE_SHA256
            publish(name + "-driver.flat", flat)
            packed = seeds.invoke(packer, b"HIAQDP01" + struct.pack("<2Q", len(flat), len(sha)) + flat + sha)
            prefix, holes = template()
            reference = bytearray(prefix + flat + sha)
            struct.pack_into("<Q", reference, 96, len(reference))
            struct.pack_into("<Q", reference, 104, len(reference))
            struct.pack_into("<I", reference, holes["policy_hole"], len(prefix) - holes["policy_hole"] - 4)
            struct.pack_into("<I", reference, holes["sha_hole"], len(prefix) + len(flat) - holes["sha_hole"] - 4)
            assert packed == reference
            drivers[name] = publish(name + "-driver", packed, executable=True)
        save()
        print("NATIVE_DRIVER_CONSTRUCTION_PASS", len(seeds.calls), flush=True)

        rng = random.Random(0xF24A9E)
        def one(group, source_at, source_size, output_at, output_size, work_at, work_size, poison=None):
            before = bytearray(rng.randbytes(512) if poison is None else bytes([poison]) * 512)
            # Unique nonzero bytes make each ordered write identifiable.
            before[source_at:source_at + 72] = bytes(range(1, 73))
            struct.pack_into("<Q", before, 504, MASK)
            before = bytes(before)
            args = source_at, source_size, output_at, output_size, work_at, work_size
            expected, trap = expected_memory(before, *args)
            outcomes = [memory_call(frames[name], before, *args) for name in ("old", "new")]
            assert outcomes[0] == outcomes[1], (group, args, "native mismatch")
            status, after = outcomes[0]
            assert after == expected, (group, args, trap, "full allocation differs from independent ordered-byte oracle")
            if trap is None:
                assert status == 0
            else:
                assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGILL, (group, args, status)
            report["counts"][group] = report["counts"].get(group, 0) + 1
            log.write(json.dumps({"group": group, "views": args, "poison": poison,
                                  "status": status, "first_trap": trap,
                                  "before": pin(before), "complete_after": pin(after)}, separators=(",", ":")) + "\n")

        for shift in range(-71, 72):
            one("complete-overlap", 384, 72, 192 + shift, 64, 192, 8)
        for source_at in (64, 121, 128, 135, 160, 191, 192, 199, 224, 384):
            for output_at in (121, 128, 135, 160, 192, 199, 224):
                one("source-argument-capture", source_at, 72, output_at, 80, 160, 16)
        for work_size in range(9):
            for output_size in range(65):
                for output_at in (121, 128, 135, 192):
                    one("short-views-and-partial-writes", 384, 72, output_at, output_size, 128, work_size)
        for source_size in range(72):
            for source_at in (128, 192, 384):
                one("short-source-before-call", source_at, source_size, 128, 64, 160, 8)
        for poison in (0, 0x6D, 0xFF):
            for work_size, output_size in ((8, 64), (7, 64), (8, 63), (0, 0), (9, 65)):
                for output_at in (128, 135, 192):
                    one("poisoned-owner-bytes", 384, 72, output_at, output_size, 128, work_size, poison)
        save()
        print("NATIVE_FRAME_MEMORY_TRAP_PASS", report["counts"], flush=True)

        for output_at in (128, 135, 192):
            per_image = {"old": [], "new": []}
            count = 200000
            for round_index in range(6):
                order = ("old", "new") if round_index % 2 == 0 else ("new", "old")
                for name in order:
                    memory = ctypes.create_string_buffer(bytes(512), 512)
                    struct.pack_into("<Q", memory, 384, count)
                    address = ctypes.addressof(memory)
                    start = time.process_time_ns()
                    assert benches[name]._entry(address + 384, 8, address + output_at, 64, address + 128, 8) == 1
                    elapsed = time.process_time_ns() - start
                    per_image[name].append(elapsed)
                    final = bytes(memory)
                    if name == order[0]:
                        observed = final
                    else:
                        assert final == observed
            report["benchmarks"].append({"calls_each_sample": count, "output_offset": output_at,
                                          "process_time_ns": per_image,
                                          "median_new_over_old": statistics.median(per_image["new"]) / statistics.median(per_image["old"])})
        save()
        print("NATIVE_FRAME_BENCHMARK_PASS", report["benchmarks"], flush=True)

        samples = (("boundaries", rng.randbytes(65536), (0, 1, 7, 8, 15, 31, 32, 63, 64, 65, 127, 128, 16383, 16384, 16385, 65504)),
                   ("zero", bytes(65536), (64,) * 128),
                   ("random", rng.randbytes(65536), (64,) * 128),
                   ("driver-code", (output / "old-driver.flat").read_bytes()[:65536], (64,) * 128))
        for group, sample, sizes in samples:
            plan = Plan()
            handle = plan.imported("sample")
            for size in sizes:
                child = plan.slice(handle, 0, size)
                plan.drop(child)
            plan.drop(handle)
            pair = {name: run_plan(output / (group + "-" + name), drivers[name], bootstrap, plan, sample, custody=custody)
                    for name in ("old", "new")}
            assert pair["old"]["journal"] == pair["new"]["journal"], group
            assert pair["old"]["receipt"] == pair["new"]["receipt"], group
            report["plans"].append({"group": group, "runs": pair})
            save()
            print("NATIVE_SEALED_PLAN_PASS", group, pair, flush=True)
        for name, raw in captured.items():
            assert (ROOT / name).read_bytes() == raw, name
        report["cases"] = pin((output / "cases.jsonl").read_bytes())
        report["passed"] = True
    finally:
        try:
            log.close()
            save()
        except BaseException as error:
            if custody is not None:
                _frame_write_failure(output, report, error)
            raise
    print("NATIVE_COLD_DRIVER_FRAME_PASS", output / "qualification.json", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("original", "current-source-compiler"), default="original")
    args = parser.parse_args()
    qualify(args.bootstrap, args.output, mode=args.mode)
