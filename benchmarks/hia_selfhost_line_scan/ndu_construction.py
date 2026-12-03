"""Observe complete NDU construction with the isolated line-scan compiler.

This is a development observer, not cold admission or a package publisher.
The historical leaf and rank contracts stay byte-for-byte unchanged. All
current production constructors are retained; the only source difference
permitted in the original 89-entry rank view is the frozen compiler source.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import platform
import stat
import struct
import subprocess
import sys
import time
import traceback

SOURCE_HEAD = "3534e7285bf30e8c66f9776052dd71c2cb7bf60f"
SOURCE_TREE = "8e65e3fbecb5c16e53ce0001748266f6180eb143"
SELFHOST = "examples/hia_bootstrap/selfhost.hepta"
CANDIDATE_SOURCE = {"bytes": 474369, "sha256": "0b0ddafaa053e93023f7aafb91150c55ce3d242044c1a3add8e80f7559223315"}
CANDIDATE_COMPILER = {"bytes": 639666, "sha256": "d6e24541d0c922f2de424ed400e8540971d2d76c187410b6dfcbcf6a9896c60c"}
BASELINE_COMPILER = {"bytes": 641344, "sha256": "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"}
CONTRACTS = {
    "docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json": "9d04ec9fab8a0f0ce2d467a951793fc92a890baae8cae985ab9cbfe7476b89a2",
    "docs/HIA_NATIVE_NDU_RANK_BUILD.json": "d0a4b5d83dd0f6802728adf19cd4b2e2349af72416c894420e612cb1fdd232fd",
}
PROGRAMS = "examples/hia_bootstrap/"
STEP_SECONDS = 120


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def write_json(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with Path(path).open("xb") as stream:
        stream.write(raw)
    return pin(raw)


def read_regular(path):
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("input is not a regular file: " + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        parts = []
        while True:
            block = os.read(fd, 1 << 20)
            if not block:
                break
            parts.append(block)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    final = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_size", "st_mtime_ns", "st_ctime_ns")
    observed = [tuple(getattr(s, k) for k in fields) for s in (before, opened, after, final)]
    raw = b"".join(parts)
    if len(set(observed)) != 1 or len(raw) != before.st_size:
        raise ValueError("input changed during capture: " + str(path))
    return raw


class Observation:
    def __init__(self, args, plan):
        self.source = args.source.resolve(strict=True)
        self.output = args.output
        self.output.mkdir(mode=0o700)
        self.plan = plan
        self.inputs, self.native_calls, self.flat_calls = {}, [], []
        self.captures = self.output / "captured"
        self.captures.mkdir(mode=0o700)
        self.images = self.output / "executables"
        self.images.mkdir(mode=0o700)
        self.oracle_dir = self.output / "baseline-oracle"
        self.oracle_dir.mkdir(mode=0o700)
        self.oracle = {}
        self.source_before = self.identity()
        index = self.git("ls-files", "-s", "-z")
        self.tracked = {}
        for row in index.split(b"\0"):
            if not row:
                continue
            metadata, path = row.split(b"\t", 1)
            mode, blob, stage = metadata.split()
            if stage != b"0" or mode not in (b"100644", b"100755"):
                raise ValueError("non-regular or unmerged tracked source")
            self.tracked[path.decode()] = (mode.decode(), blob.decode())
        if any(self.source.rglob("*.pyc")):
            raise ValueError("source tree contains pre-existing Python bytecode")
        self.compiler = read_regular(args.compiler)
        self.baseline = read_regular(args.baseline_compiler)
        if pin(self.compiler) != CANDIDATE_COMPILER or pin(self.baseline) != BASELINE_COMPILER:
            raise ValueError("actual component compiler differs from the frozen images")
        self.compiler_path = self.output / "captured-candidate-B2.flat"
        self.baseline_path = self.output / "captured-baseline-B2.flat"
        self.compiler_path.write_bytes(self.compiler)
        self.baseline_path.write_bytes(self.baseline)
        self.compiler_path.chmod(0o400)
        self.baseline_path.chmod(0o400)
        sys.path.insert(0, str(self.source))
        from tools.hia_native_worker_source_authority import parse_native_source_authority
        self.authority = set(parse_native_source_authority(self.capture("docs/HIA_NATIVE_SOURCE_AUTHORITY.json")))
        if len(self.authority) != 1882:
            raise ValueError("original 1882 native paths changed")
        if pin(self.capture(SELFHOST)) != CANDIDATE_SOURCE:
            raise ValueError("line-scan source differs")
        self.contract_raw = {name: self.capture(name) for name in CONTRACTS}
        if {name: sha256(raw).hexdigest() for name, raw in self.contract_raw.items()} != CONTRACTS:
            raise ValueError("historical NDU contracts changed before observation")
        self.leaf = json.loads(self.contract_raw["docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json"])
        self.rank = json.loads(self.contract_raw["docs/HIA_NATIVE_NDU_RANK_BUILD.json"])
        if len(self.rank["source_files"]) != 89:
            raise ValueError("original rank source inventory changed")
        changes = []
        for name, expected in self.rank["source_files"].items():
            raw = self.capture(name)
            actual = sha256(raw).hexdigest()
            if actual != expected:
                changes.append({"path": name, "before_sha256": expected, "after": pin(raw)})
        if changes != [{"path": SELFHOST, "before_sha256": "4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359", "after": CANDIDATE_SOURCE}]:
            raise ValueError("undeclared source difference in the 89-entry construction view")
        self.source_changes = changes
        for name, expected in self.leaf["source_files"].items():
            if sha256(self.capture(name)).hexdigest() != expected:
                raise ValueError("historical leaf source changed: " + name)
        write_json(self.output / "SOURCE-BEFORE.json", self.source_before)

    def git(self, *args):
        result = subprocess.run(["git", *args], cwd=self.source,
                                capture_output=True, timeout=20, check=False)
        if result.returncode:
            raise ValueError("Git source read failed: " + result.stderr.decode(errors="replace"))
        return result.stdout

    def identity(self):
        head = self.git("rev-parse", "HEAD").decode().strip()
        tree = self.git("rev-parse", "HEAD^{tree}").decode().strip()
        if (head != SOURCE_HEAD or tree != SOURCE_TREE or
                self.git("status", "--porcelain") or
                (self.source / ".git/objects/info/alternates").exists()):
            raise ValueError("the complete isolated source identity changed")
        return {"head": head, "tree": tree, "clean": True, "alternates": False}

    def capture(self, name):
        if name not in self.tracked:
            raise ValueError("input is outside the exact tracked source: " + name)
        path = self.source / name
        parent = path.parent
        while True:
            s = parent.lstat()
            if not stat.S_ISDIR(s.st_mode) or s.st_uid != os.getuid() or stat.S_IMODE(s.st_mode) & 0o022:
                raise ValueError("source parent is not protected: " + str(parent))
            if parent == self.source:
                break
            parent = parent.parent
        raw = read_regular(path)
        mode, expected_blob = self.tracked[name]
        actual_blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        s = path.lstat()
        expected_mode = 0o755 if mode == "100755" else 0o644
        if (actual_blob != expected_blob or stat.S_IMODE(s.st_mode) != expected_mode or
                s.st_uid != os.getuid()):
            raise ValueError("physical tracked bytes or mode changed: " + name)
        if name in self.inputs and self.inputs[name] != raw:
            raise ValueError("source changed after its first capture: " + name)
        if name not in self.inputs:
            self.inputs[name] = raw
            target = self.captures / sha256(raw).hexdigest()
            if target.exists():
                if read_regular(target) != raw:
                    raise ValueError("captured-source content address collision")
            else:
                target.write_bytes(raw)
                target.chmod(0o400)
        return raw

    def capture_sources(self, named):
        result = {}
        for alias, path in named.items():
            name = path if path.startswith(("examples/", "tools/", "docs/")) else PROGRAMS + path
            if name not in self.authority:
                raise ValueError("native input is outside the 1882-path authority: " + name)
            result[alias] = self.capture(name)
        return result

    def cli(self, program, operation, wire, directory):
        from tools.build_hia_source_build import _run_captured
        import inspect
        if inspect.signature(_run_captured).parameters["timeout"].default != STEP_SECONDS:
            raise ValueError("observer limit differs from the original current release native runner")
        if type(program) is not bytes or type(wire) is not bytes or not program.startswith(b"\x7fELF"):
            raise ValueError("native call requires captured ELF and input bytes")
        ordinal = len(self.native_calls) + 1
        target = directory / ("call-%04d" % ordinal)
        target.mkdir(mode=0o700)
        image_pin = pin(program)
        image = self.images / (image_pin["sha256"] + ".elf")
        if image.exists():
            if read_regular(image) != program:
                raise ValueError("executable content address collision")
        else:
            image.write_bytes(program)
            image.chmod(0o500)
        (target / "stdin.bin").write_bytes(wire)
        command = ["/proc/self/fd/<sealed>"]
        if isinstance(operation, tuple):
            command.extend(operation)
        elif operation is not None:
            command.append(operation)
        record = {"ordinal": ordinal, "directory": str(target), "executable": image_pin,
                  "executable_path": str(image), "operation": operation, "argv_shape": command,
                  "stdin": pin(wire), "timeout_seconds": STEP_SECONDS,
                  "original_captured_ELF_runner": "tools.build_hia_source_build._run_captured",
                  "empty_PATH": True, "status": "HOLD", "sealed_descriptor": True}
        began = time.monotonic_ns()
        out = err = b""
        try:
            result = _run_captured(program, operation, wire, target, timeout=STEP_SECONDS)
            out, err = result.stdout, result.stderr
            record.update(status="exited", returncode=result.returncode, output_complete=True)
        except subprocess.TimeoutExpired as error:
            out, err = error.stdout or b"", error.stderr or b""
            record.update(status="timed_out", returncode=None, output_complete=False)
            raise
        finally:
            record.update(wall_elapsed_ns=time.monotonic_ns()-began, stdout=pin(out), stderr=pin(err))
            (target / "stdout.bin").write_bytes(out)
            (target / "stderr.bin").write_bytes(err)
            write_json(target / "terminal.json", record)
            self.native_calls.append(record)
        if result.returncode or err or not out:
            raise ValueError("native call failed at %d: %r rc=%d" % (ordinal, operation, result.returncode))
        if read_regular(image) != program:
            raise ValueError("captured executable changed")
        return out

    def flat_compile(self, directory, label, source, compiler_path):
        from tools.qualify_hia_selfhost import compile_stage
        from tools.build_hia_source_build import _check_compile_receipt
        compiler = read_regular(compiler_path)
        row = {"directory": str(directory), "label": label, "source": pin(source),
               "compiler": pin(compiler), "status": "HOLD"}
        self.flat_calls.append(row)
        try:
            image, receipt = compile_stage(directory, label, compiler_path, source)
            raw = read_regular(image)
            _check_compile_receipt(receipt, compiler=compiler, source=source, produced=raw)
            row.update(status="returned", image=pin(raw), receipt=receipt)
            return image, raw
        except BaseException as error:
            row["error"] = repr(error)
            raise

    def oracle_image(self, source, actual):
        digest = sha256(source).hexdigest()
        if digest not in self.oracle:
            directory = self.oracle_dir / digest
            directory.mkdir(mode=0o700)
            _, produced = self.flat_compile(directory, "baseline-compile", source, self.baseline_path)
            self.oracle[digest] = produced
        if self.oracle[digest] != actual:
            raise ValueError("baseline and candidate complete machine code differ for source " + digest)

    def bootstrap(self, directory):
        from tools import build_hia_source_build as source_build
        from tools.qualify_hia_selfhost import invoke
        from tools.qualify_hia_selfhost_cli import inspect_executable
        source_bytes = {name: self.capture(name) for name in source_build.SOURCES}
        images = {}
        for label, name in (("policy", source_build.SOURCES[0]), ("packer", source_build.SOURCES[2])):
            path, raw = self.flat_compile(directory, label, source_bytes[name], self.compiler_path)
            self.oracle_image(source_bytes[name], raw)
            images[label] = (path, raw)
        policy, packer = images["policy"][1], images["packer"][1]
        frame = struct.pack("<4Q", source_build.PACK_MAGIC, len(policy), len(self.compiler), len(packer))
        frame += policy + self.compiler + packer
        if len(frame) > 1 << 20:
            raise ValueError("ordinary 1MiB bootstrap pack input exceeded")
        receipt, packed = invoke(directory, "bootstrap-pack", images["packer"][0], frame)
        pack_row = {"directory": str(directory), "label": "bootstrap-pack",
                    "artifact": pin(packer), "input": pin(frame), "receipt": receipt, "status": "HOLD"}
        self.flat_calls.append(pack_row)
        executable = source_build._check_pack_output(receipt, packed, artifact=packer, source=frame)
        inspect_executable(executable)
        pack_row.update(status="returned", image=pin(executable))
        if self.cli(executable, "compile", source_bytes[SELFHOST], directory) != self.compiler:
            raise ValueError("actual raw-source builder did not reproduce the new compiler")
        source_values = [source_bytes[name] for name in source_build.SOURCES[:3]]
        wire = source_build._source_bundle(source_values)
        named = dict(zip(source_build.ROLE_NAMES, source_values, strict=True))
        expected = dict(zip(source_build.ROLE_NAMES, (policy, self.compiler, packer), strict=True))
        previous = executable
        prior_kit = None
        generations = []
        for generation in (1, 2):
            kit = self.cli(previous, "build", wire, directory)
            if source_build._compiled_sources(kit, named) != expected:
                raise ValueError("actual source-builder generation images differ")
            if prior_kit is not None and kit != prior_kit:
                raise ValueError("two source-builder source-kit generations differ")
            rebuilt = self.cli(previous, "pack", kit, directory)
            if rebuilt != previous:
                raise ValueError("actual source-builder self-repack differs")
            generations.append({"generation": generation, "executable": pin(rebuilt), "sourcekit": pin(kit)})
            previous, prior_kit = rebuilt, kit
        (directory / "hia-source-build").write_bytes(previous)
        (directory / "hia-source-build").chmod(0o500)
        write_json(directory / "GENERATIONS.json", generations)
        return previous, generations

    def construct_rank(self, directory, builds, call, normalizer):
        from tools import hia_ndu_rank_release as rank
        from tools.build_hia_source_build import _named_source_request
        from tools.build_hia_native_store_release import _kit_with_objects
        contract = rank.checked_contract(self.contract_raw[rank.CONTRACT])
        # The original contract is provenance here, not admission for the new
        # source. Its one declared source change was checked before any native call.
        named = {name+".hepta": rank.PROGRAMS+name+".hepta" for name in rank.NATIVE_NAMES}
        _, flats, source_raw = builds(named)
        raws = {name: flats[name+".hepta"] for name in rank.NATIVE_NAMES}
        chunks = builds.capture_sources({str(i): name for i, name in enumerate(rank.THRESHOLD_SOURCES)})
        threshold = b"".join(chunks[str(i)] for i in range(11))
        if len(threshold) != rank.THRESHOLD_BYTES or sha256(threshold).hexdigest() != rank.THRESHOLD_SHA256:
            raise ValueError("complete original threshold changed")
        composer, composer_images, _ = builds.kit_objects(rank.KIT_POLICY, rank.KIT_PACKER)
        if composer_images["selfhost.hepta"] != self.compiler:
            raise ValueError("rank source-kit composer selected a different compiler")
        kits = {}
        def pack(name, magic, parts, **options):
            if name not in kits:
                sources = builds.capture_sources({"source_build_policy.hepta": PROGRAMS+rank.POLICY,
                    "selfhost.hepta": SELFHOST, "source_build_packer.hepta": PROGRAMS+name+".hepta"})
                kit, images = _kit_with_objects(call(composer, "build", _named_source_request(sources, tag=b"HIAKOBJ1")))
                if images["selfhost.hepta"] != self.compiler:
                    raise ValueError("rank member kit selected a different compiler")
                for alias, raw in images.items():
                    self.oracle_image(sources[alias], raw)
                kits[name] = kit
            wire = rank.frame(magic, parts, **options)
            first = call(kits[name], "build", wire)
            second = call(kits[name], "build", wire)
            if first != second:
                raise ValueError("two complete native rank constructions differ")
            return first
        roles = {role: raws[name] for role, name in rank.ROLE_SOURCES.items()}
        roles["r17"] = pack("ndu_rank_native_owner_packer", b"HIANOP02", [raws[n] for n in rank.OWNER], owner=True)
        roles["r19"] = pack("ndu_rank_native_owner_error_packer", b"HIAERR01", [raws["ndu_rank_native_owner_error"]])
        engine = pack("ndu_rank_engine_packer", b"HIANEP02", [roles[n] for n in rank.ROLES], engine=True)
        scalar = pack("native_scalar_proof_packer", b"HIAMVK02", [raws[n] for n in rank.SCALAR])
        calls = pack("native_call_proof_packer", b"HIAMCK01", [raws[n] for n in rank.CALL])
        normal_record = struct.pack("<8sQQ32sQ", b"HIANRM01", len(normalizer), 0o500, sha256(normalizer).digest(), 0)
        extra = {"normalizer_record": normal_record, "scalar_image": scalar, "call_image": calls}
        proof = pack("ndu_rank_proof_facade_packer", b"HIANFP01", [extra[n] if n in extra else raws[n] for n in rank.FACADE])
        payload = pack("ndu_rank_context_payload_packer", b"HIANKPL1", [raws["multiversion_background_payload"]], payload=True)
        records = b"".join(rank.identity_record(k, v) for k, v in ((0, normalizer), (1, proof), (3, threshold)))
        context = pack("ndu_rank_context_records_packer", b"HIANKP02",
                       [raws["ndu_rank_context_records"], raws["ndu_rank_sha_stream_private"], payload], records=records)
        products = {"engine": engine, "context": context, "normalizer": normalizer, "proof": proof, "threshold": threshold}
        for role, raw in products.items():
            row = contract["products"][role]
            if pin(raw) != {"bytes": row["bytes"], "sha256": row["sha256"]}:
                raise ValueError("complete rank product changed: " + role)
        for role, row in zip(rank.ROLES, contract["rank_roles"], strict=True):
            if pin(roles[role]) != {"bytes": row["bytes"], "sha256": row["sha256"]}:
                raise ValueError("complete native rank role changed: " + role)
        if builds.capture_sources(named) != source_raw:
            raise ValueError("rank source changed during actual construction")
        for name, raw in products.items():
            (directory / (name + ".bin")).write_bytes(raw)
        role_directory = directory / "roles"
        role_directory.mkdir(mode=0o700)
        for name, raw in roles.items():
            (role_directory / (name + ".bin")).write_bytes(raw)
        return products, roles

    def one_construction(self, number):
        from tools.build_hia_source_build import _named_source_request, _compiled_sources
        from tools.build_hia_native_store_release import NativeReleaseSources
        from tools.build_hia_core_static import source_constructor
        from tools.build_hia_nominal_constructor import TRANSPORT_ROLES
        from tools.hia_ndu_evaluator_release import stage_ndu_evaluator, PUBLIC_PRODUCT, PUBLIC_CONTRACT_PRODUCT
        directory = self.output / ("construction-%d" % number)
        directory.mkdir(mode=0o700)
        bootstrap = directory / "bootstrap"
        bootstrap.mkdir(mode=0o700)
        seed, generations = self.bootstrap(bootstrap)
        calls_dir = directory / "native"
        calls_dir.mkdir(mode=0o700)
        def call(program, operation, wire):
            return self.cli(program, operation, wire, calls_dir)
        def compile_sources(named):
            sources = self.capture_sources(named)
            compiled = call(seed, "sources", _named_source_request(sources))
            images = _compiled_sources(compiled, sources)
            for alias, raw in images.items():
                self.oracle_image(sources[alias], raw)
            return compiled, images, sources
        builds = NativeReleaseSources(seed, compile_sources, self.capture_sources, call)
        source_pins = {path: sha256(self.capture(path)).hexdigest() for path in TRANSPORT_ROLES}
        normalizer_path = source_constructor(directory / "normalizer", (seed, builds, call), source_pins)
        normalizer = read_regular(normalizer_path)
        expected_normalizer = self.rank["products"]["normalizer"]
        if pin(normalizer) != {"bytes": expected_normalizer["bytes"], "sha256": expected_normalizer["sha256"]}:
            raise ValueError("complete source-built normalizer changed")
        rank_dir = directory / "rank"
        rank_dir.mkdir(mode=0o700)
        products, roles = self.construct_rank(rank_dir, builds, call, normalizer)
        leaf_dir = directory / "leaf"
        leaf_dir.mkdir(mode=0o700)
        def publication(path, *, expected):
            if sha256(read_regular(path)).hexdigest() != expected:
                raise ValueError("production leaf publication changed")
        # This is the existing ordinary-release route, unmodified. It does not
        # claim the old 813129-byte bootstrap compiler/filter was executed.
        stage_ndu_evaluator(leaf_dir, seed, builds, call, self.compiler, publication)
        leaf = read_regular(leaf_dir / PUBLIC_PRODUCT)
        leaf_contract = read_regular(leaf_dir / PUBLIC_CONTRACT_PRODUCT)
        if pin(leaf) != {"bytes": self.leaf["binary_bytes"], "sha256": self.leaf["binary_sha256"]}:
            raise ValueError("complete historical leaf image changed")
        if leaf_contract != self.contract_raw["docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json"]:
            raise ValueError("immutable leaf contract changed")
        self.unchanged()
        record = {"number": number, "source_builder": pin(seed), "generations": generations,
                  "rank_products": {k: pin(v) for k, v in products.items()},
                  "rank_roles": {k: pin(v) for k, v in roles.items()},
                  "leaf": pin(leaf), "leaf_contract": pin(leaf_contract)}
        write_json(directory / "CONSTRUCTION.json", record)
        print(json.dumps({"event": "CONSTRUCTION_PASS", **record}, sort_keys=True), flush=True)
        return {"source_builder": seed, "leaf": leaf, **products}, roles, record

    def unchanged(self):
        for name, raw in tuple(self.inputs.items()):
            if self.capture(name) != raw:
                raise ValueError("source changed at terminal capture")
        if read_regular(self.compiler_path) != self.compiler or read_regular(self.baseline_path) != self.baseline:
            raise ValueError("captured compiler changed")
        if self.identity() != self.source_before:
            raise ValueError("source identity changed at terminal capture")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--baseline-compiler", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    began = time.monotonic_ns()
    plan_raw = read_regular(args.plan)
    plan = json.loads(plan_raw)
    if (plan.get("schema") != "hepta.hia.line-scan-ndu-construction-plan.v2" or
            plan.get("driver") != pin(read_regular(__file__)) or
            plan.get("native_per_call_seconds") != STEP_SECONDS or
            plan.get("independent_constructions") != 2 or
            plan.get("source_head") != SOURCE_HEAD or plan.get("source_tree") != SOURCE_TREE):
        raise ValueError("frozen observer plan does not match this executable source")
    report = {"schema": "hepta.hia.line-scan-ndu-construction-observation.v2",
              "status": "HOLD", "matching_cold_qualified_here": False,
              "whole_package_published": False, "historical_contracts_modified": False,
              "native_authority_paths": 1882, "plan": pin(plan_raw),
              "driver": pin(read_regular(__file__)), "source_head": SOURCE_HEAD,
              "source_tree": SOURCE_TREE, "source_root": str(args.source),
              "original_current_release_native_per_call_seconds": STEP_SECONDS,
              "historical_20_second_leaf_bootstrap_recipe_executed": False,
              "authoring_cost": "unknown; not zero", "model": "not-executed",
              "deployment": "not-executed",
              "scope": "Two real complete constructions under the frozen compiler component; construction evidence only"}
    observer = None
    try:
        observer = Observation(args, plan)
        report["source_before"] = observer.source_before
        report["source_changes"] = observer.source_changes
        report["machine"] = {"uname": list(platform.uname()), "python": sys.version,
                             "python_executable": str(Path(sys.executable).resolve()),
                             "python_image": pin(read_regular(Path(sys.executable).resolve())),
                             "affinity": sorted(os.sched_getaffinity(0)),
                             "cpuinfo": Path("/proc/cpuinfo").read_text(),
                             "headless_bus_absent": "DBUS_SESSION_BUS_ADDRESS" not in os.environ}
        first, first_roles, r1 = observer.one_construction(1)
        second, second_roles, r2 = observer.one_construction(2)
        if first != second or first_roles != second_roles:
            raise ValueError("the two complete independent product and role byte sets differ")
        executed_sources = {}
        for module in tuple(sys.modules.values()):
            file = getattr(module, "__file__", None)
            if file is None:
                continue
            path = Path(file).resolve()
            if path.is_relative_to(observer.source):
                rel = path.relative_to(observer.source).as_posix()
                if rel.endswith(".pyc"):
                    raise ValueError("bytecode was imported from the product source")
                executed_sources[rel] = pin(observer.capture(rel))
        observer.unchanged()
        report.update(status="TWO_COMPLETE_NATIVE_NDU_CONSTRUCTIONS_PASS", constructions=[r1, r2],
                      complete_product_bytes_equal=True, complete_21_role_bytes_equal=True,
                      historical_leaf_contract_unchanged=True, original_88_other_rank_sources_unchanged=True,
                      full_source_unchanged=True, source_after=observer.identity(),
                      executed_host_sources=executed_sources, compiled_reference_sources=len(observer.oracle))
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    finally:
        report["wall_elapsed_ns"] = time.monotonic_ns() - began
        if observer is not None:
            report["native_calls"] = observer.native_calls
            report["flat_calls"] = observer.flat_calls
            report["captured_sources"] = {k: pin(v) for k, v in sorted(observer.inputs.items())}
        if args.output.exists():
            write_json(args.output / "REPORT.json", report)
        print(json.dumps({k: v for k, v in report.items() if k not in
              ("native_calls", "flat_calls", "captured_sources", "machine", "executed_host_sources")},
              sort_keys=True), flush=True)
    if report["status"] != "TWO_COMPLETE_NATIVE_NDU_CONSTRUCTIONS_PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
