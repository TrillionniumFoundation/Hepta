"""Execute native construction-directory controls; never qualify whole cold.

The explicitly pinned compiler builds both current HIA policies and their
native packer. A two-stage fixture exercises the real entry, original seven
roots, driver, journal, owner and file publications. The only extra executable
is a named, fixed Linux nanosleep fixture used to make directory mutations
observable. It is not an installed product or a compiler implementation.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import stat
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

Q = lambda *values: struct.pack("<" + "Q" * len(values), *values)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_ordinary(path):
    path = Path(path)
    require(path.is_absolute(), "component input is not absolute")
    for parent in path.parents:
        require(stat.S_ISDIR(parent.lstat().st_mode), "component input ancestor is redirected")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "component input is not a single regular file")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read()
        after = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
                              value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    require(identity(before) == identity(opened) == identity(after) == identity(path.lstat()),
            "component input changed during readback")
    return raw


def flat_call(image, raw, *, output_bytes=1 << 20):
    source = ctypes.create_string_buffer(raw)
    output = ctypes.create_string_buffer(output_bytes)
    workspace = ctypes.create_string_buffer(1 << 20)
    size = int(image._entry(source, len(raw), output, len(output), workspace, len(workspace)))
    require(0 < size < output_bytes, "actual native component refused: " + str(size))
    return output.raw[:size]


def delay_fixture():
    # Linux x86-64: nanosleep(0.5 seconds), then exit(0); no interpreter or I/O.
    code = bytes.fromhex("4883ec1048c704240000000048c74424080065cd1db8230000004889e731f60f05b83c00000031ff0f050f0b")
    size = 176 + len(code)
    return (b"\x7fELF\x02\x01\x01" + bytes(9)
            + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
            + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
            + struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16) + code)


class Qualification:
    def __init__(self, compiler, compiler_sha256, output, scratch_parent, *, trace=False):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        from tools.generate_hia_cold_toolchain_build import BOOTSTRAP
        self.Image = NativeHiaJsonImage
        self.output, self.scratch_parent = Path(output), Path(scratch_parent)
        require(self.output.is_absolute() and self.scratch_parent.is_absolute(), "absolute control directories required")
        require(not self.output.exists(), "control output already exists")
        self.output.mkdir(mode=0o700)
        self.trace = trace
        raw = read_ordinary(compiler)
        require(sha256(raw).hexdigest() == compiler_sha256, "explicit component compiler differs")
        self.compiler = self.Image(raw, compiler_sha256)
        self.bootstrap = ROOT / "native/bootstrap/linux-x86_64/bin"
        self.roots = {name: read_ordinary(self.bootstrap / name) for name in BOOTSTRAP}
        self.source_inputs = {name: read_ordinary(ROOT / name) for name in (
            "tools/qualify_hia_cold_construction_scratch.py",
            "tools/generate_hia_cold_build_entry.py",
            "tools/hia_cold_construction_scratch.py",
            "tools/hia_cold_build_entry_syscalls.S",
            "tools/hia_construction_scratch_receipt.py",
            "examples/hia_bootstrap/cold_build_entry.hepta",
            "examples/hia_bootstrap/cold_construction_scratch.hepta",
            "examples/hia_bootstrap/cold_build_entry_packer.hepta",
        )}
        self.report = {"schema": "hepta.hia.construction-scratch-component.v1", "passed": False,
                       "scope": "actual native two-stage component and adverse directory controls",
                       "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
                       "compiler": {"path": str(compiler), **pin(raw)},
                       "bootstrap": {name: pin(body) for name, body in self.roots.items()},
                       "source_inputs": {name: pin(body) for name, body in self.source_inputs.items()},
                       "native_entry_limits": {"qualification_seconds": 180, "cleanup_seconds": 3},
                       "trace_requested": trace, "products": {}, "cases": []}
        self.save()

    def save(self):
        (self.output / "qualification.json").write_text(json.dumps(self.report, sort_keys=True, indent=2) + "\n")

    def compile(self):
        from tools.generate_hia_cold_build_entry import source, packer, template
        from tools.hia_cold_guarded_write import bulk_document
        from tools.generate_hia_cold_document import bulk_document as packer_document
        from hepta.hia_agent_assembly import render_assembly
        self.parts = {}
        for name, text, module, writer in (
                ("policy", source(), "cold_build_entry", bulk_document),
                ("scratch", source(scratch_policy=True), "cold_construction_scratch", bulk_document),
                ("packer", packer(), "cold_build_entry_packer", packer_document),
                ("legacy", source(construction_scratch=False), "cold_build_entry", bulk_document)):
            document = writer(text, module)
            blocks = sum(len(fn["blocks"]) for fn in document["functions"])
            operations = sum(len(block["ops"]) for fn in document["functions"] for block in fn["blocks"])
            require(len(document["functions"]) <= 128 and blocks <= 1536 and operations <= 8192,
                    "component exceeds an unchanged compiler limit")
            assembly = render_assembly(document).encode()
            if name != "legacy":
                source_path = "examples/hia_bootstrap/" + module + ".hepta"
                require(assembly == self.source_inputs[source_path],
                        "rendered component differs from its complete physical HIA source")
            flat = flat_call(self.compiler, assembly)
            (self.output / (name + ".hepta")).write_bytes(assembly)
            (self.output / (name + ".flat")).write_bytes(flat)
            self.parts[name] = flat
            self.report["products"][name] = {"source": pin(assembly), "image": pin(flat),
                                               "functions": len(document["functions"]),
                                               "blocks": blocks, "operations": operations}
        original = read_ordinary(self.bootstrap / "hia-cold-build")
        _, holes = template()
        offset = holes["sha_hole"] + 4 + struct.unpack_from("<i", original, holes["sha_hole"])[0]
        require(holes["entry_pins"] + 288 < offset < len(original), "original SHA image offset differs")
        self.parts["sha"] = original[offset:]
        self.packer = self.Image(self.parts["packer"], sha256(self.parts["packer"]).hexdigest())
        self.save()

    def dispatch_controls(self):
        source = ctypes.create_string_buffer(65536)
        argv = (b"hia-cold-build", b"--source", b"/source", b"--bootstrap", b"/bootstrap",
                b"--output", b"/output")
        raw = b"HIAARG01" + Q(len(argv)) + b"\x11" * 288
        raw += b"".join(Q(len(word)) + word + b"\0" for word in argv)
        ctypes.memmove(source, raw, len(raw))
        images = {name: self.Image(self.parts[name], sha256(self.parts[name]).hexdigest())
                  for name in ("legacy", "policy", "scratch")}
        old_work, work = ctypes.create_string_buffer(8 << 20), ctypes.create_string_buffer(8 << 20)
        old_out, out = ctypes.create_string_buffer(128), ctypes.create_string_buffer(128)
        def invoke(name, output=out, workspace=work):
            return int(images[name]._entry(source, len(source), output, len(output), workspace, len(workspace)))
        require(invoke("legacy", old_out, old_work) == 1, "original startup effect differs")
        require(invoke("policy") == 5 and work.raw == bytes(len(work)), "primary startup changed the carrier state")
        require(invoke("scratch") == 1 and out.raw == old_out.raw, "split startup changed original native effect")
        actual, expected = bytearray(work.raw), bytearray(old_work.raw)
        for start, size in ((61920, 24), (61952, 32), (62064, 24)):
            actual[start:start+size] = expected[start:start+size]
        require(actual == expected, "split startup changed original workspace outside explicit constants")
        checked = []
        for phase in (1, 199, 999, 1699, 1700, 1799, 1805, 1855, 1999, 2000, (1 << 64)-1):
            ctypes.memset(work, 0, len(work))
            struct.pack_into("<Q", work, 0, phase)
            if 1700 <= phase < 2000:
                require(invoke("policy") == 5, "primary extension phase lost explicit dispatch")
            if phase not in (1700,):
                require(invoke("scratch") == 1 and struct.unpack_from("<QQ", out) == (60, 65),
                        "secondary accepted an unknown/common continuation phase")
            checked.append(phase)
        self.report["native_dispatch"] = {"default_startup_complete_original_state_equal": True,
                                           "unknown_and_boundary_phases": checked,
                                           "secondary_reentry_loop": False}
        self.save()

    def fixture(self, label, *, failure=False, pause=False, legacy=False, stages=2):
        from tools.generate_hia_cold_build_entry import template
        from tools.generate_hia_cold_toolchain_build import Build, encode_metadata, BUNDLE_RECIPE
        from tools.hia_cold_qualification_plan_parts import call
        base = self.output / label
        base.mkdir(mode=0o700)
        source = base / "source"
        source.mkdir(mode=0o700)
        (source / "examples/hia_bootstrap/cold_build_plans").mkdir(parents=True, mode=0o700)
        (source / BUNDLE_RECIPE).write_bytes(b"component fixture; no complete cold qualification")
        build = Build(source)
        for number in range(stages):
            stage = build.stage("fixture-" + str(number))
            value = stage.p.literal(b"source-bound fixture publication\n")
            if number:
                prior = stage.prior("temporary")
                stage.p.compare(prior, value, label="captured-prior-publication")
            else:
                stage.publish(value, "temporary")
            stage.publish(value, "installed-" + str(number), "products/" + str(number), executable=False)
            if pause:
                (source / "delay.elf").write_bytes(delay_fixture())
                result = call(stage.p, stage.source("delay.elf"), stage.p.literal(b""),
                              label="native-delay-fixture", seconds=15)
                stage.p.compare(result, stage.p.literal(b""), label="native-delay-empty-output")
            if failure and number == 0:
                stage.p.compare(value, stage.p.literal(b"deliberate unequal bytes"), label="deliberate-native-failure")
        topology = build.finish(source / "examples/hia_bootstrap/cold_build_plans")
        encode_metadata(source, topology, [])
        inputs = [(source / "examples/hia_bootstrap/cold_build_sources.hiadat").read_bytes(),
                  (source / "examples/hia_bootstrap/cold_build_recipe.hiadat").read_bytes(),
                  *self.roots.values()]
        pins = b"".join(sha256(raw).digest() for raw in inputs)
        prefix, holes = template(construction_scratch=not legacy)
        parts = [self.parts["legacy"], self.parts["sha"]] if legacy else [self.parts["policy"], self.parts["scratch"], self.parts["sha"]]
        expected = bytearray(prefix + b"".join(parts))
        struct.pack_into("<QQ", expected, 96, len(expected), len(expected))
        targets = {"policy_hole": len(prefix), "sha_hole": len(expected) - len(parts[-1])}
        if not legacy:
            targets["scratch_hole"] = len(prefix) + len(parts[0])
        for name, at in targets.items():
            struct.pack_into("<i", expected, holes[name], at-holes[name]-4)
        expected[holes["entry_pins"]:holes["entry_pins"]+288] = pins
        if legacy:
            image = bytes(expected)
        else:
            frame = b"HIAQBE02" + Q(*(len(part) for part in parts)) + pins + b"".join(parts)
            image = flat_call(self.packer, frame)
            require(image == expected, "native packer differs from complete independent ELF")
        require(len(image) <= 1 << 20, "entry capsule exceeds its original limit")
        entry = base / "hia-cold-build"
        entry.write_bytes(image)
        entry.chmod(0o500)
        return base, source, entry

    def execute(self, label, *, selected=True, setup=None, mutate=None,
                failure=False, legacy=False, expected_success=False, reuse=None, pause=False,
                stages=2, distribution=False):
        base, source, entry = self.fixture(label, failure=failure, pause=pause or mutate is not None,
                                           legacy=legacy, stages=stages)
        scratch = self.scratch_parent / (self.output.name + "-" + label)
        if selected:
            if reuse is not None:
                scratch = reuse
            else:
                scratch.mkdir(mode=0o700)
        if setup is not None:
            scratch = setup(base, source, scratch)
        output = base / "durable"
        if distribution:
            output.mkdir(mode=0o700)
            output = output / "toolchain"
        argv = [str(entry), "--source", str(source), "--bootstrap", str(self.bootstrap), "--output", str(output)]
        if selected:
            argv += ["--construction-scratch", str(scratch)]
        command = argv
        if self.trace:
            command = ["/usr/bin/strace", "-f", "-qq", "-yy", "-o", str(base / "exec.trace"),
                       "-e", "trace=execve,execveat", *argv]
        started = time.monotonic()
        child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"},
                                 start_new_session=True)
        mutation_observed = False
        try:
            if mutate is not None:
                deadline = time.monotonic() + 10
                while child.poll() is None and time.monotonic() < deadline:
                    if mutate(base, scratch):
                        mutation_observed = True
                        break
                    time.sleep(0.002)
            stdout, stderr = child.communicate(timeout=20)
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
        (base / "stdout.bin").write_bytes(stdout)
        (base / "stderr.bin").write_bytes(stderr)
        require(mutate is None or mutation_observed, "native mutation barrier did not execute")
        require(stderr == b"", "native fixture emitted stderr")
        if expected_success:
            require(child.returncode == 0 and len(stdout) == 128 and stdout[:8] == b"HIATBOK1",
                    "native valid construction did not succeed")
            require((output / "build.receipt").read_bytes() == stdout, "original build receipt differs")
            if selected:
                raw = (output / "construction-scratch.receipt").read_bytes()
                require(raw[:8] == b"HIACSR01" and struct.unpack_from("<QQ", raw, 48) == (180, 3_000_000_000),
                        "native scratch receipt changed original limits")
                require(raw[512:640] == stdout and raw[64:96] == sha256((output / "source.manifest.hiasxm").read_bytes()).digest()
                        and raw[96:128] == sha256((output / "toolchain.manifest.hiasxm").read_bytes()).digest(),
                        "native scratch receipt lost original manifest/build bindings")
                require(struct.unpack_from("<QQ", raw, 128) == (scratch.stat().st_dev, scratch.stat().st_ino),
                        "native scratch receipt names another real directory")
                require(scratch.stat().st_dev != output.stat().st_dev, "positive fixture did not cross filesystems")
                require(set(p.name for p in scratch.iterdir()) == {"construction.claim", *("s"+str(i) for i in range(stages))},
                        "scratch root has unexpected terminal contents")
                require(all(list((scratch / ("s"+str(i))).iterdir()) == [] for i in range(stages)),
                        "temporary publications leaked into terminal scratch")
            else:
                require(not (output / "construction-scratch.receipt").exists(), "default mode gained a receipt")
        else:
            require(child.returncode != 0 and stdout == b"", "adverse native case gained a success result")
            require(not (output / "build.receipt").exists(), "failed native case published a build receipt")
        if failure or mutation_observed:
            journal = output / "build-evidence/s0/evidence.hiaqj"
            require(journal.is_file() and journal.stat().st_size > 0,
                    "failed native case lost its original durable journal")
            require((output / "process-owner.receipt").is_file(), "failed native case lost original owner evidence")
        row = {"name": label, "passed": True, "returncode": child.returncode,
               "seconds": time.monotonic()-started, "stdout": pin(stdout), "stderr": pin(stderr),
               "entry": pin(entry.read_bytes()), "output": str(output), "scratch": str(scratch) if selected else None,
               "mutation_observed": mutation_observed, "expected_success": expected_success}
        if self.trace:
            raw = (base / "exec.trace").read_bytes()
            lines = raw.decode("utf-8", "strict").splitlines()
            direct = [line for line in lines if "execve(" in line]
            descriptors = [line for line in lines if "execveat(" in line]
            require(len(direct) == 1 and 'execve(' + json.dumps(str(entry)) + ',' in direct[0],
                    "native control executed an unbound pathname")
            require(all("memfd:" in line and ', "", [' in line and "AT_EMPTY_PATH" in line
                        for line in descriptors), "native child escaped its descriptor-only execution domain")
            if expected_success:
                require(descriptors, "successful native control has no real child execution trace")
            row["actual_execution_trace"] = {"path": str(base / "exec.trace"), **pin(raw),
                                               "root_execve": len(direct), "child_execveat": len(descriptors),
                                               "hosted_executable_calls": 0}
        self.report["cases"].append(row)
        self.save()
        print(json.dumps(row), flush=True)
        return output, scratch

    def run(self):
        self.compile()
        self.dispatch_controls()
        old, _ = self.execute("legacy-default", selected=False, legacy=True, expected_success=True)
        current, _ = self.execute("current-default", selected=False, expected_success=True)
        selected, root = self.execute("cross-filesystem", expected_success=True)
        names = ("build.receipt", "source.manifest.hiasxm", "toolchain.manifest.hiasxm",
                 "build-evidence/s0/driver.receipt", "build-evidence/s0/evidence.hiaqj",
                 "build-evidence/s1/driver.receipt", "build-evidence/s1/evidence.hiaqj", "products/0", "products/1")
        for name in names:
            require((old/name).read_bytes() == (current/name).read_bytes() == (selected/name).read_bytes(),
                    "default/selected original output differs: " + name)
        self.report["complete_original_output_equalities"] = list(names)
        self.execute("unmodified-delayed-cross-filesystem", pause=True, expected_success=True)
        self.execute("repeated-claim", reuse=root)
        self.execute("plan-failure", failure=True)
        for mode in (0o750, 0o777, 0o1700):
            def changed_mode(base, source, scratch, mode=mode):
                scratch.chmod(mode)
                return scratch
            self.execute("mode-"+oct(mode)[2:], setup=changed_mode)
        def nonempty(base, source, scratch):
            (scratch/"unowned").write_bytes(b"must be retained")
            return scratch
        self.execute("nonempty", setup=nonempty)
        self.execute("source-alias", setup=lambda base, source, scratch: source)
        self.execute("output-alias", setup=lambda base, source, scratch: base/"durable")
        def symlink(base, source, scratch):
            link=base/"redirect";link.symlink_to(scratch, target_is_directory=True)
            return link
        self.execute("symlink", setup=symlink)
        def ancestor(base, source, scratch):
            nested=scratch/"nested";nested.mkdir(mode=0o700)
            link=base/"redirect";link.symlink_to(scratch, target_is_directory=True)
            return link/"nested"
        self.execute("symlink-ancestor", setup=ancestor)
        def root_mutation(kind):
            def mutate(base, scratch):
                if not (scratch/"s0").is_dir():
                    return False
                if kind == "replace":
                    scratch.rename(scratch.with_name(scratch.name+"-held"));scratch.mkdir(mode=0o700)
                elif kind == "mode":
                    scratch.chmod(0o750)
                elif kind == "claim":
                    claim=scratch/"construction.claim";claim.chmod(0o600);claim.write_bytes(b"x"*64);claim.chmod(0o400)
                elif kind == "link":
                    os.link(scratch/"construction.claim",scratch.with_name(scratch.name+"-claim-link"))
                elif kind == "extra":
                    (scratch/"unowned").write_bytes(b"unexpected")
                return True
            return mutate
        for kind in ("replace", "mode", "claim", "link", "extra"):
            self.execute("terminal-root-"+kind, mutate=root_mutation(kind))
        def stage_mutation(kind):
            def mutate(base, scratch):
                first=scratch/"s0"
                if not (scratch/"s1").is_dir() or not first.is_dir() or stat.S_IMODE(first.stat().st_mode) != 0o500:
                    return False
                if kind == "replace":
                    first.rename(scratch/"held-s0");first.mkdir(mode=0o500)
                elif kind == "mode":
                    first.chmod(0o700)
                else:
                    first.chmod(0o700);(first/"unexpected").write_bytes(b"unexpected");first.chmod(0o500)
                return True
            return mutate
        for kind in ("replace", "mode", "content"):
            self.execute("terminal-stage-"+kind, mutate=stage_mutation(kind))
        durable, root = self.execute("seven-stage-receipt", stages=7, distribution=True, expected_success=True)
        from tools.build_hia_native_distribution import _read_bound_file
        from tools.hia_construction_scratch_receipt import verify
        def row(path):
            return {"path": str(path), **pin(path.read_bytes()), "mode": stat.S_IMODE(path.stat().st_mode)}
        captured = {}
        observed = verify(root, {"path": str(root), "receipt": row(durable / "construction-scratch.receipt")},
                          output=durable.parent, source_manifest=row(durable / "source.manifest.hiasxm"),
                          tool_manifest=row(durable / "toolchain.manifest.hiasxm"),
                          read_file=_read_bound_file, captured=captured)
        self.report["seven_stage_native_receipt_readback"] = {
            "passed": True, "native_product": False, "receipt": observed,
            "captured": {path: {key: value[key] for key in ("bytes", "sha256", "mode")}
                         for path, value in captured.items()}}
        for name, raw in self.source_inputs.items():
            require(read_ordinary(ROOT / name) == raw, "complete component source changed: " + name)
        for name, raw in self.roots.items():
            require(read_ordinary(self.bootstrap / name) == raw, "original bootstrap root changed: " + name)
        self.report["complete_source_terminal_readback_equal"] = True
        self.report["passed"] = True
        self.report["case_count"] = len(self.report["cases"])
        self.save()
        return self.report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--compiler-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scratch-parent", type=Path, default=Path("/dev/shm"))
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    qualification = Qualification(args.compiler, args.compiler_sha256, args.output, args.scratch_parent, trace=args.trace)
    try:
        qualification.run()
    except BaseException as error:
        qualification.report["error"] = type(error).__name__ + ": " + str(error)
        qualification.save()
        raise


if __name__ == "__main__":
    main()
