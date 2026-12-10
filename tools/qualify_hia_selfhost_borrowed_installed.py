"""Observe the explicit borrowed compiler through real isolated wheel installs.

The small source stage uses the actual setup.py build hook. After its ordinary
Python/resource wheel and optional component wheel are installed by pip, that
private source stage is unavailable. Fresh -I children have an empty PATH and
refuse all authoring/compiler modules. They use only installed sources and the
packaged native selection. This is component evidence, never a cold release.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback

from hepta.hia_selfhost_borrowed_native import NativeBorrowedCompiler, SOURCE_FILES
from tools.package_hia_selfhost_borrowed import package, pin, read_wheel, RESOURCE

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/qualify_hia_selfhost_borrowed_installed.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()

PROBE = r'''
import ctypes, hashlib, importlib, importlib.abc, json, os, pathlib, sys
installed, source, fixtures, output = (pathlib.Path(p).absolute() for p in sys.argv[1:5])
manifest_relative, expected_sha256, mode = sys.argv[5:8]
assert sys.flags.isolated and sys.flags.dont_write_bytecode and os.environ["PATH"] == ""
assert not source.exists() and not (installed / "pyproject.toml").exists()
sys.path.insert(0, str(installed))
forbidden = ("tools", "tests", "hepta.hia_agent_assembly", "hepta.hia_program",
    "hepta.hia_program_native", "hepta.hia_program_llvm", "hepta.hia_core",
    "hepta.hia_program_composite", "hepta.compiler", "hepta.parser", "hepta.checker", "hepta.lowering")
mechanical = {"hepta.artifact_publication", "hepta.clang_capture", "hepta.hia_json_preflight_native",
    "hepta.hia_loaded_source", "hepta.hia_native_admission_io", "hepta.hia_program_selfhost",
    "hepta.hia_scalar_reference_native", "hepta.hia_selfhost_borrowed_native",
    "hepta.object_structure", "hepta.object_symbols"}
attempts, calls, controls = [], [], []
def denied(name):
    return (any(name == prefix or name.startswith(prefix + ".") for prefix in forbidden)
            or name.startswith("hepta.") and name not in mechanical)
class RefuseAuthors(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if denied(fullname):
            attempts.append(fullname)
            raise ImportError("installed component forbids authoring: " + fullname)
sys.meta_path.insert(0, RefuseAuthors())
for name in forbidden:
    try:
        importlib.import_module(name)
    except ImportError:
        assert attempts[-1] == name
    else:
        raise AssertionError("authoring import succeeded: " + name)
probes = tuple(attempts)
def audit(event, args):
    if event == "subprocess.Popen":
        executable, argv, cwd, env = args
        assert type(executable) is str and executable.startswith("/proc/self/fd/")
        assert argv == [executable] and env == {"PATH": ""}
        calls.append(executable)
sys.addaudithook(audit)
from hepta import hia_selfhost_borrowed_native as runtime
assert pathlib.Path(runtime.__file__).resolve() == installed / "hepta/hia_selfhost_borrowed_native.py"
selection = installed / manifest_relative
if mode != "positive":
    try:
        runtime.NativeBorrowedCompiler(selection, expected_sha256)
    except (ValueError, OSError) as error:
        if mode == "loaded-adapter-differs":
            assert "executed adapter source differs from its manifest" in str(error), str(error)
        elif mode == "missing-source":
            assert isinstance(error, FileNotFoundError), repr(error)
        elif mode == "changed-container":
            assert "native executable differs" in str(error), str(error)
        else:
            raise AssertionError(mode)
        assert not calls and tuple(attempts) == probes
        print(json.dumps({"passed": True, "mode": mode, "refusal": str(error),
                          "native_calls": 0, "authoring_imports": []}, sort_keys=True))
    else:
        print(json.dumps({"passed": False, "mode": mode, "unexpected_acceptance": True}, sort_keys=True))
        raise AssertionError("installed selection accepted " + mode)
    raise SystemExit(0)
selected = runtime.NativeBorrowedCompiler(selection, expected_sha256)
assert all(item.path.is_relative_to(installed) for item in selected._snapshots)
def check(name, value):
    assert value, name
    controls.append(name)
def compile(name, exports):
    payload = (fixtures / (name + ".hepta")).read_bytes()
    raw = selected.compile(payload, exports)
    path = output / (name + ".so")
    with path.open("xb") as handle:
        handle.write(raw)
    return ctypes.CDLL(str(path)), {"name": name, "source": hashlib.sha256(payload).hexdigest(),
        "image_bytes": len(raw), "image_sha256": hashlib.sha256(raw).hexdigest()}
basic, basic_pin = compile("basic", tuple((name, 1 << 20) for name in
                                        ("copy_bytes", "echo_status", "readonly", "mixed")))
copy = basic.copy_bytes
copy.argtypes = [ctypes.c_void_p, ctypes.c_uint64] * 2
copy.restype = ctypes.c_uint64
data = bytes((n * 137 + 23) & 255 for n in range(4097))
original = ctypes.create_string_buffer(b"S" + data + b"s")
target = ctypes.create_string_buffer(b"D" + b"\xa5" * len(data) + b"d")
check("installed-copy-canaries", copy(ctypes.addressof(original) + 1, len(data),
    ctypes.addressof(target) + 1, len(data)) == 0 and original.raw == b"S" + data + b"s\0"
    and target.raw == b"D" + data + b"d\0")
before = target.raw
check("installed-copy-mutable-alias-refused", copy(ctypes.addressof(target) + 1, 3,
    ctypes.addressof(target) + 2, 3) == 4 << 32 and target.raw == before)
echo = basic.echo_status
echo.argtypes = [ctypes.c_void_p, ctypes.c_uint64] * 2 + [ctypes.c_uint64]
echo.restype = ctypes.c_uint64
check("installed-full-u32", echo(None, 0, None, 0, 0xffff0000fedcba98) == 0xfedcba98)
check("installed-u32-nonempty-null-refused", echo(None, 1, None, 0, 7) == 2 << 32)
library, loans_pin = compile("loans-8", (("many", 1 << 20),))
many = library.many
many.argtypes = [ctypes.c_uint64] * 24
many.restype = ctypes.c_uint64
buffers = [ctypes.create_string_buffer(b"L\xa5R") for _ in range(8)]
args = []
for index, buffer in enumerate(buffers):
    args += [0xffff000080000003 + index * 17, ctypes.addressof(buffer) + 1, 1]
check("installed-eight-loans-24-register-stack-words", many(*args) == sum(args[::3]) & 0xffffffff
    and all(buffer.raw == bytes((76, args[index * 3] & 255, 82, 0))
            for index, buffer in enumerate(buffers)))
before = [buffer.raw for buffer in buffers]
bad = list(args); bad[-2] = bad[1]
check("installed-last-loan-alias-before-writes", many(*bad) == 4 << 32
    and [buffer.raw for buffer in buffers] == before)
bad[-2:] = [0, 1]
check("installed-last-loan-null-before-writes", many(*bad) == 2 << 32
    and [buffer.raw for buffer in buffers] == before)
for label, payload, exports, stage in (
    ("installed-public-u64-refused", (fixtures / "public-u64.hepta").read_bytes(), (("entry", 32),), 4),
    ("installed-wrong-profile-refused", (fixtures / "basic.hepta").read_bytes().replace(
        b"selfhost_borrowed_bytes", b"ordinary", 1), (("copy_bytes", 32),), 2),
):
    try:
        selected.compile(payload, exports)
    except runtime.BorrowedCompileRejected as error:
        check(label, error.stage == stage and error.status == 0xffffffff)
    else:
        raise AssertionError(label)
selected._check()
check("all-authoring-modules-unloaded", tuple(attempts) == probes
    and not any(denied(name) for name in sys.modules))
modules = {name: str(pathlib.Path(module.__file__).resolve())
    for name, module in sys.modules.items() if name == "hepta" or name.startswith("hepta.")}
check("all-hepta-code-from-installed-package", all(pathlib.Path(path).is_relative_to(installed)
    for path in modules.values()))
check("four-real-native-compiler-invocations", len(calls) == 4)
print(json.dumps({"passed": True, "mode": mode, "controls": controls,
    "native_calls": len(calls), "products": [basic_pin, loans_pin], "modules": modules,
    "sources": {str(item.path.relative_to(installed)): hashlib.sha256(item.raw).hexdigest()
                for item in selected._snapshots}, "authoring_imports": [],
    "authoring_imports_actually_refused": list(probes), "empty_PATH": True,
    "mechanical_module_allowlist": sorted(mechanical),
    "private_checkout_unavailable": True, "isolated_python": True}, sort_keys=True))
'''


def setup_inputs(root):
    """Obtain data names from the actual, unmodified build hook's resource loop.

    This selects only literal data declarations and its resource-list helpers.
    The full setup.py still executes normally in the real wheel build below.
    No product module or compiler author runs while collecting source files.
    """
    root = Path(root)
    tree = ast.parse((root / "setup.py").read_bytes())
    scope = {"ast": ast, "Path": Path, "ROOT": root}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.endswith("_resources"):
            exec(compile(ast.Module(body=[node], type_ignores=[]), "setup.py", "exec"), scope)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id.endswith("_RESOURCES"):
                scope[node.targets[0].id] = ast.literal_eval(node.value)
    owner, = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "AgentResourceBuild"]
    method, = [node for node in owner.body if isinstance(node, ast.FunctionDef) and node.name == "run"]
    loop, = [node for node in method.body if isinstance(node, ast.For)]
    for node in method.body[:method.body.index(loop)]:
        if isinstance(node, ast.Assign) and all(isinstance(target, ast.Name) for target in node.targets):
            exec(compile(ast.Module(body=[node], type_ignores=[]), "setup.py", "exec"), scope)
    resources = eval(compile(ast.Expression(loop.iter), "setup.py", "eval"), scope)
    calls = [node.value for node in tree.body if isinstance(node, ast.Expr)
             and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
             and node.value.func.id == "setup"]
    call, = calls
    data, = [ast.literal_eval(item.value) for item in call.keywords if item.arg == "package_data"]
    names = (set(resources) | {"setup.py", "pyproject.toml"}
             | {str(path.relative_to(root)) for path in (root / "hepta").glob("*.py")}
             | {"hepta/" + name for name in data["hepta"]})
    if not set(SOURCE_FILES) <= names or any(Path(name).is_absolute() or ".." in Path(name).parts for name in names):
        raise ValueError("installed source stage is incomplete or noncanonical")
    return tuple(sorted(names))


def qualify(manifest, expected_sha256, output):
    if not __debug__:
        raise ValueError("installed qualification requires enabled assertions")
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    selected = NativeBorrowedCompiler(manifest, expected_sha256)
    names = setup_inputs(ROOT)
    captured = {name: (ROOT / name).read_bytes() for name in names}
    source = output / "source"
    source.mkdir(mode=0o700)
    for name, raw in captured.items():
        path = source / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_bytes(raw)
    wheels = output / "base-wheels"; wheels.mkdir(mode=0o700)
    installed = output / "installed"
    environment = {key: value for key, value in os.environ.items()
                   if key not in {"PYTHONPATH", "PYTHONHOME"} and not key.startswith("HEPTA_HIA_")}
    environment.update(PYTHONDONTWRITEBYTECODE="1", HEPTA_HIA_STRICT_NATIVE_STORE_WHEEL="1",
                       PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_NO_CACHE_DIR="1")
    report = {"schema": "hepta.hia.selfhost-borrowed-installed-controls.v1", "passed": False,
        "scope": "EXPLICIT_COMPONENT_INSTALLATION_ONLY", "manifest_sha256": expected_sha256,
        "producer": {SELF: pin(EXECUTED_SOURCE)},
        "source_inputs": {name: pin(raw) for name, raw in captured.items()}, "observations": [],
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        "default_profile_changed": False}

    def save():
        (output / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    def command(label, argv, *, cwd, env, timeout):
        run = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=timeout)
        (output / (label + ".stdout.log")).write_bytes(run.stdout)
        (output / (label + ".stderr.log")).write_bytes(run.stderr)
        if run.returncode:
            raise ValueError(label + " failed: " + str(run.returncode))
        return run.stdout

    def unchanged():
        selected._check()
        if any((ROOT / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError("actual package source changed")
        if (ROOT / SELF).read_bytes() != EXECUTED_SOURCE:
            raise ValueError("installed qualifier source changed")

    save()
    try:
        command("base-wheel-build", [sys.executable, "-B", "-c",
            "from setuptools.build_meta import build_wheel; import sys; print(build_wheel(sys.argv[1]))",
            str(wheels)], cwd=source, env=environment, timeout=60)
        base, = wheels.glob("*.whl")
        base_raw, base_files = read_wheel(base)
        for name in SOURCE_FILES:
            if base_files.get("hepta/_data/" + name) != captured[name]:
                raise ValueError("base wheel omitted or changed source resource: " + name)
        if base_files.get("hepta/hia_selfhost_borrowed_native.py") != captured["hepta/hia_selfhost_borrowed_native.py"]:
            raise ValueError("base wheel changed the executed adapter")
        optional = package(manifest, expected_sha256, output / "component-wheel")
        optional_raw, optional_files = read_wheel(optional)
        if set(base_files) & set(optional_files):
            raise ValueError("optional wheel overwrites a base wheel member")
        command("pip-install", [sys.executable, "-I", "-B", "-m", "pip", "install", "--no-index",
            "--no-deps", "--no-compile", "--target", str(installed), str(base), str(optional)],
            cwd=output, env=environment, timeout=60)
        for name, raw in {**base_files, **optional_files}.items():
            if name.endswith(".dist-info/RECORD"):
                continue  # pip records its own INSTALLER/direct_url additions.
            if (installed / name).read_bytes() != raw:
                raise ValueError("installed wheel member differs: " + name)
        report["base_wheel"] = {"name": base.name, **pin(base_raw)}
        report["component_wheel"] = {"name": optional.name, **pin(optional_raw)}
        report["complete_installed_resource_count"] = len(SOURCE_FILES)
        # Author fixtures before entering the fresh installed process. These
        # authoring imports and their source checkout are not present there.
        from tools.qualify_hia_selfhost_borrowed import many_loans, public_case, source as authored
        from tests.test_hia_native_byte_abi import byte_program
        fixtures = output / "fixtures"; fixtures.mkdir(mode=0o700)
        for name, document in (("basic", byte_program()), ("loans-8", many_loans(8)),
                               ("public-u64", public_case([("loan", "readbuf")], "u64"))):
            (fixtures / (name + ".hepta")).write_bytes(authored(document))
        source.rename(output / "unavailable-source")
        assert not source.exists()
        unchanged()
        child_environment = {"PATH": "", "PYTHONDONTWRITEBYTECODE": "1"}

        def probe(mode):
            destination = output / mode; destination.mkdir(mode=0o700)
            raw = command(mode, [sys.executable, "-I", "-B", "-c", PROBE, str(installed),
                str(source), str(fixtures), str(destination), RESOURCE + "/manifest.json", expected_sha256, mode],
                cwd=output, env=child_environment, timeout=60)
            result = json.loads(raw)
            if result.get("passed") is not True:
                raise ValueError("installed observer did not pass: " + mode)
            report["observations"].append(result)
            save()

        probe("positive")
        missing = installed / "hepta/_data/examples/hia_bootstrap/selfhost_borrowed_projector.hepta"
        parked = output / "parked-projector.hepta"
        missing.rename(parked)
        try:
            probe("missing-source")
        finally:
            parked.rename(missing)
        executable = installed / RESOURCE / json.loads(Path(manifest).read_bytes())["executable_path"]
        original = executable.read_bytes()
        try:
            executable.write_bytes(original[:176] + bytes((original[176] ^ 1,)) + original[177:])
            probe("changed-container")
        finally:
            executable.write_bytes(original)
        adapter = installed / "hepta/hia_selfhost_borrowed_native.py"
        original = adapter.read_bytes()
        try:
            adapter.write_bytes(original + b"\n# Deliberately different executing adapter source.\n")
            probe("loaded-adapter-differs")
        finally:
            adapter.write_bytes(original)
        for name, raw in {**base_files, **optional_files}.items():
            if not name.endswith(".dist-info/RECORD") and (installed / name).read_bytes() != raw:
                raise ValueError("terminal installed member changed: " + name)
        unchanged()
        report.update(passed=True, private_checkout_unavailable=True, terminal_sources_unchanged=True,
            terminal_installed_bytes_unchanged=True, source_resource_no_fallback=True,
            actual_pip_install=True, actual_native_compiler_invocations=4,
            successful_native_source_compilations=2, native_source_refusals=2,
            native_shared_products=2, whole_cold_qualified=False)
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        save()
        # The stage is only our fresh input copy; retain its complete source
        # inventory in the report and keep wheels/installed products/evidence.
        shutil.rmtree(output / "unavailable-source", ignore_errors=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.manifest, args.manifest_sha256, args.output)
    print(json.dumps({key: report[key] for key in ("passed", "actual_pip_install",
        "actual_native_compiler_invocations", "native_shared_products")}, sort_keys=True))


if __name__ == "__main__":
    main()
