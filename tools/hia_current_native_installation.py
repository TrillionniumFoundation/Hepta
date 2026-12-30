"""Execute the explicit current release and Worker owners under one deadline.

This is a new public executor, not a replay of an unavailable private runner.
It consumes the separately admitted 8/27/21 input chain, constructs actual
native programs, then invokes HIAOWN01 and HIAWIN01/HIAWOP03. The two calls
and all construction share the original installation 3600-second deadline.
Three seconds are reserved for the unchanged descendant cleanup protocol.
Runtime MCP/SSH/device, recovery, upgrade and full mode2/37 remain separate.
"""
from __future__ import annotations
import argparse
import ast
from contextlib import ExitStack
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_current_installation_inputs as inputs
from tools import hia_current_release_source_view as sv
from tools.hia_current_long_process_owner_binding import (
    installation_owner_relation, require_completed_installation_owner)

SCHEMA = "hepta.hia.public-current-native-installation.v1"
OWNER_PATH = "tools/hia_current_installation_process_owner.py"
EXECUTOR_PATH = "tools/hia_current_native_installation.py"
IMAGE_LIMIT = 1 << 20
OWNER_IMAGE_LIMIT = 2 << 20
PACKAGE_LIMIT = 512 << 20
SEALS = fcntl.F_SEAL_SEAL | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE
PROTOCOLS = {"release": "HIAOWN01", "worker": "HIAWIN01",
             "worker_options": "HIAWOP03", "configuration": "HIAWCF01"}
FILE_ROLES = ("runner", "seed", "capture", "compiler", "cold_report")
SCOPE = {"new_public_executor": True, "private_historical_runner_replayed": False,
         "normal_source19_qualified": False, "runtime_mcp_ssh_qualified": False,
         "device_qualified": False, "recovery_upgrade_qualified": False,
         "configuration_mode2_37_qualified": False, "final_tuple": None}
require = inputs.require
exact = inputs.exact

def remaining(deadline_ns, required=0):
    require(type(deadline_ns) is int and deadline_ns > 0, "shared absolute installation deadline required")
    value = (deadline_ns - time.monotonic_ns()) / 1e9
    require(value > required, "shared installation deadline lacks the original operation remainder")
    return value

def checked_spec(spec):
    exact(spec, {"schema", "common", "dynamic_preparation", "source_view",
                 "artifact_roots", "configuration", "release_name",
                 "source_profile", "execution_protocols"}, "complete explicit installation input required")
    require(spec["schema"] == SCHEMA and spec["source_profile"] == "current-native-manifest-v1"
            and sv.same(spec["execution_protocols"], PROTOCOLS), "current installation source/transport differs")
    inputs.checked_common_shape(spec["common"])
    for name in ("dynamic_preparation", "source_view", "configuration"):
        sv.checked_pin(spec[name], empty=False)
    roots = spec["artifact_roots"]
    require(type(roots) is list and len(roots) <= 32 and all(type(x) is str for x in roots)
            and len(set(roots)) == len(roots), "explicit distinct artifact-root vector required")
    for value in roots:
        raw = value.encode("utf-8")
        require(1 <= len(raw) <= 4095 and b"\0" not in raw, "original artifact-root string bound")
    name = spec["release_name"]
    require(type(name) is str and 1 <= len(name.encode("ascii")) <= 255
            and name not in (".", "..") and all(33 <= ord(c) <= 126 and c != "/" for c in name)
            and name not in ("stage", "work"), "single explicit release directory name required")
    return spec

def byte_pin(raw):
    require(type(raw) is bytes, "complete byte observation required")
    return {"bytes":len(raw),"sha256":sv.digest(raw)}

def raw_ref(row):
    return {k: row[k] for k in ("path", "bytes", "sha256")}

def write_file(path, raw, mode=0o400):
    return sv.new_file(path, raw, mode=mode)

def fresh_directory(path):
    path = inputs.independent_output(path)
    path.mkdir(mode=0o700)
    return path
def admit_prepared_chain(binding, spec):
    cap = binding.capture
    outer = sv.document(cap.pinned(spec["dynamic_preparation"]))
    require(type(outer) is dict and outer.get("schema") == inputs.SCHEMA
            and outer.get("phase") == "dynamic21" and outer.get("status") == "PASS_PUBLIC_INPUT_PREPARATION"
            and outer.get("error") is None and outer.get("closure") == []
            and all(sv.same(outer.get(k), v) for k, v in inputs.SCOPE.items()),
            "complete successful dynamic21 preparation report required")
    inputs.same_common(outer.get("common"), spec["common"])
    selected = inputs.validate_phase_shape(sv.document(cap.pinned(outer["input"])))
    require(selected["phase"] == "dynamic21", "actual dynamic21 input required")
    inputs.same_common(selected["common"], spec["common"])
    parent = Path(spec["dynamic_preparation"]["path"]).parent
    require(Path(spec["dynamic_preparation"]["path"]).name == "REPORT.json",
            "original dynamic21 outer report path differs")
    paths = {k: str(parent / n) for k,n in (("stdout_path","stdout.bin"),
             ("stderr_path","stderr.bin"),("receipt_path","owner.json"))}
    locations = {**paths, "request": paths["receipt_path"] + ".request.json",
                 "owner_stdout": paths["receipt_path"] + ".stdout.log",
                 "owner_stderr": paths["receipt_path"] + ".stderr.log"}
    exact(outer["owner_files"], locations, "complete original dynamic21 owner files required")
    for name,path in locations.items():
        require(outer["owner_files"][name]["path"] == path, "original dynamic21 owner path differs")
        cap.pinned(outer["owner_files"][name])
    command = [spec["common"]["tools"]["python"]["path"], "-I", "-B",
               str(ROOT / "tools/hia_current_installation_inputs.py"), "--child",
               "--input", outer["input"]["path"], "--output", str(parent/"prepared"),
               "--owner-request", locations["request"]]
    sv.validate_owner(outer["owner_returned"],
        cap.pinned(outer["owner_files"]["request"]),
        cap.pinned(outer["owner_files"]["receipt_path"]), argv=command, cwd=ROOT,
        env=spec["common"]["environment"], seconds=180, cleanup=3,
        implementation=sv.digest(cap.read(ROOT/"tools/hia_selfhost_process_owner.py")), paths=paths)
    require(type(outer["elapsed_seconds"]) in (int,float) and 0 <= outer["elapsed_seconds"] <= 570,
            "original dynamic21 whole570 exceeded")
    child = sv.document(cap.pinned(outer["preparation"]))
    require(outer["preparation"]["path"] == str(parent/"prepared/PREPARATION.json")
            and child.get("schema") == inputs.SCHEMA and child.get("phase") == "dynamic21"
            and child.get("status") == "CURRENT_INPUTS_PREPARED"
            and child.get("error") is None and child.get("closure") == []
            and sv.same(child.get("input"), selected) and sv.same(child.get("result"), outer.get("result")),
            "complete original dynamic21 child relation differs")
    result = child["result"]
    require(result.get("initial_member_count") == 201 and result.get("prelude_stage_count") == 21
            and result.get("worker_stage_count") == 17 and result.get("native_invocation_ready") is False
            and sv.same(result.get("source_view"), spec["source_view"]),
            "complete explicit 201/21/17 input relation required")
    view = binding.observe("complete admitted source view", sv.admit_source_view(spec["source_view"], binding.context))
    require(sv.same(view.report["input"]["compiler"], spec["common"]["compiler"])
            and sv.same(view.report["input"]["cold_report"], spec["common"]["cold_report"])
            and sv.same(view.report["input"]["source_plan"], result["source_plan"]),
            "source view compiler/cold/plan differs")
    graph = view.report["relations"]["producer_graph"]
    require(len(graph["initial_products"]) == len(set(graph["initial_products"])) == 201
            and [r["stage"] for r in graph["stages"]] == selected["stage_order"]
            and len(view.report["relations"]["prepared_stage_pairs"]) == 8,
            "current member/prelude/eight-pair graph differs")
    installation, metadata = inputs.admit_source27(binding, result["source27_author"])
    require(sv.same(metadata["required_initial_products"], result["worker_required_initial_products"]),
            "actual installation initial-product declaration differs")
    return view, result, installation, metadata

def current_bytes(binding, name):
    sv.relative(name)
    require(name in binding.core.rows, "construction source absent from selected complete Core")
    raw = binding.capture.read(ROOT/name, limit=64<<20)
    row = binding.core.rows[name]
    require(len(raw) == row["bytes"] and sv.digest(raw) == row["sha256"],
            "construction source differs from selected Core row: " + name)
    return raw

def compile_captured(binding, folder, label, source, deadline_ns, *, executable=False):
    remaining(deadline_ns, 20)
    compiler = Path(binding.common["compiler"]["path"])
    module = binding.module("tools.qualify_hia_selfhost")
    checker = binding.module("tools.build_hia_source_build")
    path, receipt = module.compile_stage(folder, label, compiler, source,
                        output_extension=".elf" if executable else ".image.bin")
    raw = binding.capture.read(path, limit=IMAGE_LIMIT)
    checker._check_compile_receipt(receipt,
        compiler=binding.capture.pinned(binding.common["compiler"]), source=source, produced=raw)
    return raw_ref(sv.pin(raw, path)), receipt

def pack_captured(binding, folder, image, request, deadline_ns):
    remaining(deadline_ns, 20)
    invoke = binding.module("tools.qualify_hia_selfhost")
    checker = binding.module("tools.build_hia_installed_worker_entry")
    receipt, complete = invoke.invoke(folder, "pack", Path(image["path"]), request)
    binary = checker._check_pack_output(receipt, complete,
        artifact=binding.capture.pinned(image), source=request, capacity=IMAGE_LIMIT)
    binding.module("tools.qualify_hia_selfhost_cli").inspect_executable(binary)
    return binary, {"request": write_file(folder/"pack.complete-request.bin", request),
        "complete_output": write_file(folder/"pack.complete-output.bin", complete),
        "native_receipt": receipt}

def construct_seed(binding, folder, deadline_ns):
    """Use the current public bootstrap and its exact seventeen-command reader."""
    folder.mkdir(mode=0o700)
    names = binding.module("tools.hia_selfhost_names")
    bootstrap = binding.module("tools.hia_source_build_bootstrap")
    source = current_bytes(binding, "examples/hia_bootstrap/selfhost.hepta")
    executable_source = names.profile_source(source, "selfhost_exec")
    require(type(executable_source) is bytes, "current executable-compiler source profile differs")
    compiler, receipt = compile_captured(binding, folder, "executable-compiler",
                                        executable_source, deadline_ns, executable=True)
    require(compiler["sha256"] == bootstrap.NATIVE_COMPILER,
            "actual executable compiler differs from current reviewed bootstrap")
    build = binding.module("tools.build_hia_source_build")
    for name in build.SOURCES:
        current_bytes(binding, name)
    current_bytes(binding, bootstrap.HELPER)
    remaining(deadline_ns, 20)
    program = build.build(folder/"source-builder", Path(binding.common["compiler"]["path"]),
        Path(binding.common["cold_report"]["path"]), native_compiler=Path(compiler["path"]),
        native_compiler_sha256=compiler["sha256"])
    raw = binding.capture.read(program, limit=IMAGE_LIMIT)
    report_ref = sv.pin(binding.capture.read(program.parent/"build.json"), program.parent/"build.json")
    report = sv.document(binding.capture.pinned(report_ref))
    require(report["executable_sha256"] == sv.digest(raw)
            and len(report["native_bootstrap"]["commands"]) == 17
            and report["native_self_repack_equal"] is True, "complete original bootstrap relation differs")
    remaining(deadline_ns, 120)
    process = build._run_captured(raw, "compile", source, folder)
    require(process.returncode == 0 and process.stderr == b""
            and process.stdout == binding.capture.pinned(binding.common["compiler"]),
            "native source-build compile does not reproduce actual cold compiler")
    control = {"operation": "compile", "input": byte_pin(source), "output": byte_pin(process.stdout),
               "returncode": process.returncode, "stderr": byte_pin(process.stderr), "maximum_seconds": 120}
    return sv.pin(raw, program), {"compiler": compiler, "compiler_receipt": receipt,
        "source_builder_report": report_ref, "bootstrap_commands": 17,
        "build_and_self_pack_controls": 2, "compile_control": control}

def construct_capture(binding, folder, deadline_ns):
    """Compile current policies; retained adapter bytes are a mechanical input only."""
    folder.mkdir(mode=0o700)
    policy_name = "examples/hia_bootstrap/source_capture.hepta"
    sha_name = "examples/hia_bootstrap/sha256_stream.hepta"
    packer_name = "examples/hia_bootstrap/source_capture_packer.hepta"
    retained = "experiments/hia_native_worker_entry_recovery_v1/historical/"
    adapter_name = retained + "tools/hia_source_capture_syscalls.S"
    sources = {name: current_bytes(binding, name) for name in (policy_name, sha_name, packer_name, adapter_name)}
    for name in (policy_name, packer_name):
        require(sources[name] == current_bytes(binding, retained+name),
                "current source-capture source differs from retained mechanical template")
    images, receipts = {}, {}
    for label,name in (("policy",policy_name),("sha",sha_name),("packer",packer_name)):
        images[label], receipts[label] = compile_captured(binding, folder, label, sources[name], deadline_ns)
    parts = tuple(binding.capture.pinned(images[name]) for name in ("policy","sha"))
    request = b"HIACAPK1" + struct.pack("<2Q", *map(len,parts)) + b"".join(parts)
    binary, packed = pack_captured(binding, folder, images["packer"], request, deadline_ns)
    layout = binding.module("tools.build_hia_agent_batch_commit")
    native = binding.module("tools.hia_native_adapter_binding")
    mechanical = folder/"mechanical"; mechanical.mkdir(mode=0o700)
    remaining(deadline_ns, 40)
    code, holes, object_sha = layout.adapter_layout(mechanical, adapter_name, sources[adapter_name],
                                                   {"policy":"policy_hole","sha":"sha_hole"})
    prefix = native.elf_header() + code
    expected = bytearray(prefix + b"".join(parts))
    struct.pack_into("<2Q", expected, 96, len(expected), len(expected))
    for index,name in enumerate(("policy","sha")):
        at = 176 + holes[name]
        require(prefix[at-1:at+4] == b"\xe8\0\0\0\0", "capture relocation preimage differs")
        target = len(prefix) + sum(len(raw) for raw in parts[:index])
        struct.pack_into("<i", expected, at, target-at-4)
    require(binary == bytes(expected), "complete source-capture ELF/prefix/holes differ")
    program = write_file(folder/"hia-source-capture", binary, 0o500)
    return program, {"program":program,"sources":{k:byte_pin(v) for k,v in sources.items()},
        "compile_receipts":receipts,"pack":packed,"adapter_object_sha256":object_sha,
        "adapter_source":adapter_name,"historical_execution_qualification_inherited":False,
        "complete_executable_comparison":True}

def construct_runner(binding, folder, deadline_ns):
    folder.mkdir(mode=0o700)
    generator = binding.module("tools.generate_hia_subprocess")
    sources = {name: current_bytes(binding,name) for name in
               (generator.SOURCE_PATH,generator.PACKER_PATH,generator.ADAPTER_PATH)}
    images, receipts = {}, {}
    for label,name in (("policy",generator.SOURCE_PATH),("packer",generator.PACKER_PATH)):
        images[label],receipts[label] = compile_captured(binding,folder,label,sources[name],deadline_ns)
    policy = binding.capture.pinned(images["policy"])
    request = b"HIASUPK1" + struct.pack("<Q",len(policy)) + policy
    binary,packed = pack_captured(binding,folder,images["packer"],request,deadline_ns)
    native = binding.module("tools.hia_native_adapter_binding")
    relation = native.read_adapter_binding(sources[generator.PACKER_PATH],sources[generator.ADAPTER_PATH],calls=1)
    native.verify_adapter(binary,policy,relation,entries=(0,))
    program = write_file(folder/"hia-subprocess",binary,0o500)
    return program, {"program":program,"sources":{k:byte_pin(v) for k,v in sources.items()},
        "compile_receipts":receipts,"pack":packed,"complete_executable_comparison":True}

def construct_owner(binding, view, result, kind, folder, capsule, deadline_ns):
    folder.mkdir(mode=0o700)
    module = binding.module("tools.build_hia_release_owner" if kind == "release"
                            else "tools.build_hia_worker_install_owner")
    stem = "release" if kind == "release" else "worker_install"
    mapping = {
        module.SOURCE: "examples/hia_bootstrap/current_"+stem+"_owner.hepta",
        module.STAGE: "examples/hia_bootstrap/current_"+stem+"_dag.hepta",
        module.PACKER: "examples/hia_bootstrap/current_"+stem+"_owner_packer.hepta",
        module.SHA: module.SHA,
    }
    sources = {}
    for role, logical in mapping.items():
        require(logical in view.report["source_view_files"], "dynamic native owner role absent")
        row = view.report["source_view_files"][logical]
        require(row["authority_domain"] == ("core-source" if role == module.SHA else "generated-native-recipe"),
                "dynamic native owner role authority differs")
        raw = binding.capture.pinned(raw_ref(row))
        if role != module.SHA:
            require(sv.same(raw_ref(row["original"]), result["dynamic_owner_sources"][logical]),
                    "dynamic owner does not match complete current author")
        sources[role] = raw
    auxiliary = module.AUXILIARY_SOURCES if kind == "release" else module.SOURCE_INPUTS
    for logical in auxiliary:
        if logical in mapping and logical != module.SHA:
            continue
        raw = current_bytes(binding,logical)
        require(capsule.read(ROOT/logical) == raw, "owner builder auxiliary capture differs")
    remaining(deadline_ns,20)
    binary,detail = module.assemble(folder,Path(binding.common["compiler"]["path"]),sources,capsule)
    require(0 < len(binary) <= OWNER_IMAGE_LIMIT, "actual owner exceeds original two MiB bound")
    program = write_file(folder/("hia-"+kind+"-owner"),binary,0o500)
    return program, {"program":program,"source_role_mapping":mapping,
        "source_sha256":{role:sv.digest(raw) for role,raw in sources.items()},
        "construction":detail,"installation_authorized":False}

class Descriptors:
    """Own every FD until actual close; immutable bytes are checked in finally."""
    def __init__(self):
        self.entries = {}
        self.raw = {}
        self.after = {}
        self.closed = []
    def sealed(self, label, raw, *, executable=False, maximum=64<<20):
        require(type(raw) is bytes and 0 < len(raw) <= maximum, "bounded complete sealed input required")
        fd = os.memfd_create("hia-current-"+label, os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
        self.entries[fd] = {"kind":"sealed","label":label,"path":None}
        self.raw[fd] = raw
        at = 0
        while at < len(raw):
            count = os.write(fd,raw[at:])
            require(count > 0,"short sealed input write")
            at += count
        os.fchmod(fd,0o500 if executable else 0o400)
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,SEALS)
        os.lseek(fd,0,os.SEEK_SET)
        require(fcntl.fcntl(fd,fcntl.F_GET_SEALS) == SEALS
                and os.pread(fd,len(raw)+1,0) == raw,"sealed input full readback differs")
        self.entries[fd].update(pin=byte_pin(raw),native9=sv.physical(os.fstat(fd)),seals=SEALS)
        return fd
    def directory(self,label,path,*,immutable=False):
        path = sv.canonical(path)
        before = path.lstat()
        require(stat.S_ISDIR(before.st_mode) and before.st_uid == os.geteuid()
                and not stat.S_IMODE(before.st_mode)&0o022,"owned non-writable directory required")
        fd = os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        self.entries[fd] = {"kind":"directory","label":label,"path":str(path),"immutable":immutable,
                            "native9":sv.physical(before)}
        require(sv.physical(os.fstat(fd)) == sv.physical(path.lstat()) == sv.physical(before),
                "directory changed during open")
        return fd
    def check(self):
        errors = []
        for fd,row in self.entries.items():
            try:
                now = sv.physical(os.fstat(fd))
                if row["kind"] == "sealed":
                    raw = self.raw[fd]
                    require(now == row["native9"] and fcntl.fcntl(fd,fcntl.F_GET_SEALS) == SEALS
                            and os.pread(fd,len(raw)+1,0) == raw,"sealed FD/complete bytes changed")
                else:
                    named = sv.physical(Path(row["path"]).lstat())
                    require(now == named,"directory FD no longer names its retained path")
                    keys = tuple(now) if row["immutable"] else ("st_dev","st_ino","st_mode","st_uid","st_gid")
                    require(all(now[k] == row["native9"][k] for k in keys),"retained directory identity changed")
                self.after[fd] = now
            except BaseException as error:
                errors.append({"fd":fd,"label":row["label"],"error":repr(error)})
        require(not errors,{"descriptor_closure":errors})
    def close(self):
        errors = []
        try:
            self.check()
        except BaseException as error:
            errors.append(repr(error))
        finally:
            for fd in tuple(self.entries):
                try:
                    os.close(fd)
                    self.closed.append(fd)
                except BaseException as error:
                    errors.append(repr(error))
        require(not errors,{"descriptor_close":errors})
    def record(self):
        return {"before":{str(k):v for k,v in self.entries.items()},
                "after":{str(k):v for k,v in self.after.items()},
                "closed":sorted(self.closed)}

def frame_input(kind,parent,deadline,descriptors,file_bytes,name,inventory,*,package=None,roots=None,config=None):
    require(kind in ("release","worker") and type(parent) is int and parent > 0,
            "actual native caller PID and closed owner kind required")
    require(type(deadline) is int and deadline > time.monotonic_ns(),"actual shared native deadline required")
    require(len(descriptors) == len(set(descriptors)) == 10
            and all(type(fd) is int and 3 <= fd <= 2147483647 for fd in descriptors),
            "ten distinct retained owner descriptors required")
    require(set(file_bytes) == set(FILE_ROLES),"five complete original owner files required")
    raw_name = name.encode("ascii")
    require(1 <= len(raw_name) <= 255 and b"/" not in raw_name and b"\0" not in raw_name,"native name differs")
    require(type(inventory) is bytes and inventory[:8] == b"HIASPI01" and len(inventory) <= IMAGE_LIMIT,
            "complete native source inventory required")
    header = struct.pack("<8s15Q",PROTOCOLS[kind].encode("ascii"),parent,deadline,*descriptors,
                         len(raw_name),len(inventory),201)
    frame = header+b"".join(bytes.fromhex(sv.digest(file_bytes[k])) for k in FILE_ROLES)+raw_name+inventory
    require(len(header) == 128 and len(frame) <= IMAGE_LIMIT,"original owner frame bound exceeded")
    if kind == "worker":
        require(type(package) is tuple and len(package) == 2 and type(config) is tuple and len(config) == 2,
                "explicit sealed package and configuration required")
        require(package[0] not in descriptors and config[0] not in (*descriptors,package[0])
                and 3 <= package[0] <= 2147483647 and 3 <= config[0] <= 2147483647,
                "Worker option FDs alias original owner descriptors")
        require(type(roots) is bytes and 8 <= len(roots) <= 131304,"original Worker roots frame bound")
        frame += struct.pack("<8s3Q",b"HIAWOP03",package[0],len(roots),1)+bytes.fromhex(package[1])+roots
        frame += struct.pack("<8sQ",b"HIAWCF01",config[0])+bytes.fromhex(config[1])
        require(len(frame) <= OWNER_IMAGE_LIMIT,"original Worker frame bound exceeded")
    return frame

def tree_observation(capture, root, deadline_ns):
    root = sv.canonical(root)
    files, directories = {}, {}
    total = 0
    for directory, names, leaves in os.walk(root, followlinks=False):
        remaining(deadline_ns)
        here = Path(directory)
        before = sv.physical(here.lstat())
        require(stat.S_ISDIR(before["st_mode"]) and before["st_uid"] == os.geteuid()
                and not stat.S_IMODE(before["st_mode"]) & 0o022,
                "native output directory is shared or not owned")
        names.sort(); leaves.sort()
        directories[here.relative_to(root).as_posix()] = before
        for name in names:
            child = here/name
            require(not child.is_symlink() and child.is_dir(), "native output contains a symlink or special directory")
        for name in leaves:
            remaining(deadline_ns)
            path = here/name
            raw = capture.read(path, limit=PACKAGE_LIMIT)
            total += len(raw)
            require(len(files) < 16384 and total <= 8 << 30, "complete native output observation exceeds declared bound")
            files[path.relative_to(root).as_posix()] = dict(capture.records[str(path)])
        require(sv.physical(here.lstat()) == before, "native output membership changed during complete read")
    return {"root":str(root),"files":files,"directories":directories,"total_bytes":total}

def invoke_owner(binding, view, spec, kind, program, files, folder, deadline_ns, *, package=None):
    """Create all descriptors here, inside the 3600-second qualification child."""
    started = time.monotonic_ns()
    remaining(deadline_ns)
    folder.mkdir(mode=0o700)
    fs = folder/"filesystem"; fs.mkdir(mode=0o700)
    stage = fs/"stage"; work = fs/"work"; installed = fs/spec["release_name"]
    for path in (stage,work,installed):
        path.mkdir(mode=0o700)
    descriptors = Descriptors()
    process = None
    report = {"schema":SCHEMA,"kind":kind,"status":"FAIL","started_ns":started,
              "deadline_ns":deadline_ns,"actual_parent_pid":os.getpid(),"process":None,
              "returncode":None,"frame":None,"stdout":None,"stderr":None,
              "filesystem":None,"error":None,"closure":[]}
    native_env = {"PATH":"","LANG":"C","LC_ALL":"C","TZ":"UTC"}
    stream_paths = {name:folder/(name+".bin") for name in ("stdout","stderr")}
    try:
        exact(files,FILE_ROLES,"five exact file-role pins required")
        raw_files = {key:binding.capture.pinned(files[key]) for key in FILE_ROLES}
        require(all(0 < len(raw) <= 64 << 20 for raw in raw_files.values()),
                "native owner input exceeds its original file limit")
        source = descriptors.directory("source",view.report["source_view"],immutable=True)
        stage_fd = descriptors.directory("stage",stage)
        work_fd = descriptors.directory("work",work)
        fds = [source,stage_fd,work_fd]
        fds.extend(descriptors.sealed(key,raw_files[key],executable=key in ("runner","seed","capture","compiler"))
                   for key in FILE_ROLES)
        fds.extend((descriptors.directory("root",fs),descriptors.directory("installation",installed)))
        require(len(fds) == 10, "actual native descriptor order differs")
        inventory = binding.capture.pinned(view.report["source_inventory"])
        package_option = config_option = roots = None
        options = []
        if kind == "worker":
            sv.checked_pin(package,maximum=PACKAGE_LIMIT,empty=False)
            package_raw = binding.capture.read(package["path"],expected=package,limit=PACKAGE_LIMIT)
            package_fd = descriptors.sealed("package",package_raw,maximum=PACKAGE_LIMIT)
            configuration = binding.capture.pinned(spec["configuration"])
            config_fd = descriptors.sealed("configuration",configuration)
            package_option = (package_fd,sv.digest(package_raw))
            config_option = (config_fd,sv.digest(configuration))
            encoded = tuple(x.encode("utf-8") for x in spec["artifact_roots"])
            roots = struct.pack("<Q",len(encoded))+b"".join(struct.pack("<Q",len(x))+x for x in encoded)
            options = [package_fd,config_fd]
            report.update(package=package,configuration=spec["configuration"],artifact_roots=spec["artifact_roots"])
        else:
            require(package is None, "release must not inherit a previous package")
        frame = frame_input(kind,os.getpid(),deadline_ns,fds,raw_files,spec["release_name"],inventory,
                            package=package_option,roots=roots,config=config_option)
        report["frame"] = write_file(folder/"NATIVE_INPUT.bin",frame)
        request_fd = descriptors.sealed("request",frame,maximum=OWNER_IMAGE_LIMIT)
        executable_raw = binding.capture.pinned(program)
        program_fd = descriptors.sealed("program",executable_raw,executable=True,maximum=OWNER_IMAGE_LIMIT)
        passed = tuple(sorted((*fds,*options,program_fd)))
        require(len(passed) == len(set(passed)), "native pass_fds aliases an input")
        argv = [program["path"]]
        report.update(program=program,files=files,source_inventory=view.report["source_inventory"],
                      argv=argv,executable="/proc/self/fd/"+str(program_fd),pass_fds=list(passed),
                      environment=native_env,parent_process_group=os.getpgrp(),
                      descriptors=descriptors.record())
        report["request"] = write_file(folder/"NATIVE_REQUEST.json",sv.wire(dict(report)))
        with ExitStack() as streams:
            stdout = streams.enter_context(open(stream_paths["stdout"],"xb",buffering=0))
            stderr = streams.enter_context(open(stream_paths["stderr"],"xb",buffering=0))
            os.fchmod(stdout.fileno(),0o600); os.fchmod(stderr.fileno(),0o600)
            remaining(deadline_ns)
            process = subprocess.Popen(argv,executable=report["executable"],cwd=fs,env=native_env,
                stdin=request_fd,stdout=stdout,stderr=stderr,close_fds=True,pass_fds=passed,
                start_new_session=False)
            report["process"] = {"pid":process.pid,"caller_pid":os.getpid(),
                                 "caller_parent_pid":os.getppid(),"new_session":False,
                                 "process_group":os.getpgid(process.pid)}
            require(report["process"]["process_group"] == os.getpgrp(),
                    "native owner escaped the original process group")
            process.wait(timeout=remaining(deadline_ns))
            report["returncode"] = process.returncode
            report["exit_observed_ns"] = time.monotonic_ns()
        require(report["exit_observed_ns"] < deadline_ns,"native exit observed after shared deadline")
        out = binding.capture.read(stream_paths["stdout"],limit=262144)
        err = binding.capture.read(stream_paths["stderr"],limit=64<<20)
        report["stdout"] = sv.pin(out,stream_paths["stdout"])
        report["stderr"] = sv.pin(err,stream_paths["stderr"])
        report["filesystem"] = tree_observation(binding.capture,fs,deadline_ns)
        require(process.returncode == 0 and not err,"actual native owner failed: "+str(process.returncode))
        require(out and len(out) <= (4096 if kind == "release" else 262144),
                "original native owner result bound differs")
        report["native_result"] = sv.document(out)
        report["status"] = "NATIVE_OWNER_COMPLETED"
    except BaseException as error:
        report["error"] = repr(error)
        report["traceback"] = traceback.format_exc()
    finally:
        if process is not None and process.poll() is None:
            try:
                process.kill()
                process.wait(timeout=3)
                report["returncode"] = process.returncode
            except BaseException as error:
                report["closure"].append({"native_leader_cleanup":repr(error)})
        try:
            descriptors.close()
        except BaseException as error:
            report["closure"].append({"descriptors":repr(error)})
        report["descriptors"] = descriptors.record()
        for name,path in stream_paths.items():
            if report[name] is None and path.is_file() and (process is None or process.returncode is not None):
                try:
                    raw = binding.capture.read(path,limit=64<<20)
                    report[name] = sv.pin(raw,path)
                except BaseException as error:
                    report["closure"].append({name:repr(error)})
        if report["closure"]:
            report["status"] = "FAIL"
        report["finished_ns"] = time.monotonic_ns()
        report["elapsed_seconds"] = (report["finished_ns"]-started)/1e9
        if report["finished_ns"] >= deadline_ns:
            report["status"] = "FAIL"
            report["closure"].append({"shared_deadline":"native observation or closure exceeded deadline"})
        report_ref = write_file(folder/"NATIVE_RESULT.json",sv.wire(report))
    require(report["status"] == "NATIVE_OWNER_COMPLETED",
            {"native_owner_failed":report_ref,"returncode":report["returncode"],"error":report["error"]})
    return report, report_ref, installed
# Complete ordered publish calls from the current release policy and DAG.
_PUBLICATION_CALLS = [
    [
        "business",
        "publish(o, w, get(w, 216), get(w, 152), C_SEED_NAME, L_SEED_NAME, 320, 1010)"
    ],
    [
        "business",
        "publish(o, w, get(w, 144), get(w, 152), get(w, row + 16), get(w, row + 24), 256, 1303)"
    ],
    [
        "cold_admission",
        "publish(o, w, get(w, 1531024), get(w, 1531032), C_COLD_NAME, L_COLD_NAME, 320, 4313)"
    ],
    [
        "frontend",
        "publish(o, w, get(w, 144), get(w, 152), C_ENTRY_NAME, L_ENTRY_NAME, 320, 6017)"
    ],
    [
        "worker_frontend",
        "publish(o, w, get(w, 144), get(w, 152), C_WORKER_ENTRY_NAME, L_WORKER_ENTRY_NAME, 320, 6117)"
    ],
    [
        "member_loop",
        "publish(o, w, get(w, 144), get(w, 152), get(w, 176), get(w, 184), 320, 1212)"
    ],
    [
        "compiler_manifest",
        "publish(o, w, get(w, 144), get(w, 152), C_MANIFEST_NAME, L_MANIFEST_NAME, 256, 2008)"
    ],
    [
        "binding_check",
        "publish(o, w, get(w, 144), get(w, 152), get(w, 176), get(w, 184), 320, 1212)"
    ],
    [
        "dag_check",
        "publish(o, w, get(w, 144), get(w, 152), row + 32, get(w, row + 16), choose(getn(w, 49152, 4) == 1179403647, 320, 256), 5523)"
    ]
]

def publication_model(owner):
    observed = []
    sources = (owner.POLICY, owner.DAG_POLICY)
    for source in sources:
        for function in ast.parse(source).body:
            if not isinstance(function, ast.FunctionDef):
                continue
            for node in ast.walk(function):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "publish":
                    observed.append([function.name, ast.unparse(node)])
    expected = [[name, ast.unparse(ast.parse(call, mode="eval").body)]
                for name,call in _PUBLICATION_CALLS]
    require(observed == expected, "complete configured owner publication call domain differs")
    constants = {"SEED_NAME": b"hia-source-build", "COLD_NAME": b"hia-release-cold-admit",
                 "MANIFEST_NAME": b"compiler-manifest.json", "ENTRY_NAME": b"hia-release-build",
                 "WORKER_ENTRY_NAME": b"hia-worker-install",
                 "COMPILER_NAME": b"selfhost.image.bin",
                 "COLD_REPORT_IMPORT": b"hia-release-cold-report.json"}
    require(all(owner.TEXT.get(key) == value for key,value in constants.items()),
            "original explicit owner publication/import names differ")
    resources = (
        "examples/hia_bootstrap/selfhost.hepta",
        "examples/hia_bootstrap/source_build_packer.hepta",
        "examples/hia_bootstrap/source_filter_member.hepta",
        "examples/hia_bootstrap/source_build_policy.hepta",
        "examples/hia_bootstrap/core_json_cli_packer.hepta",
        "examples/hia_bootstrap/core_json_frontend.hepta",
        "docs/HIA_SELFHOST_CORE_SUPPORT.json",
        "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")
    require(tuple(owner.RESOURCES) == resources, "complete original resource publication domain differs")
    return {"ordered_calls":observed, "policy_sha256":sv.digest(owner.POLICY.encode()),
            "dag_policy_sha256":sv.digest(owner.DAG_POLICY.encode()),
            "names":{key:value.decode("ascii") for key,value in constants.items()},
            "resources":list(resources)}

def owner_stage_contract(binding, view, files):
    owner = binding.module("tools.generate_hia_release_owner")
    planner = binding.module("tools.hia_release_source_plan")
    binding.module("tools.hia_release_current_cold")
    plan_ref = view.report["input"]["source_plan"]
    plan_raw = binding.capture.pinned(plan_ref)
    with planner.configured_owner(owner,ROOT,Path(plan_ref["path"]),current_core_inventory=True) as plan:
        require(sv.same(plan.document(),sv.document(plan_raw)), "actual owner source plan differs")
        model = publication_model(owner)
    require(binding.capture.pinned(plan_ref) == plan_raw, "publication source plan changed")
    def source(logical):
        require(logical in view.report["source_view_files"], "owner publication source absent: "+logical)
        row = view.report["source_view_files"][logical]
        reference = raw_ref(row)
        binding.capture.pinned(reference)
        return {"logical":logical,"authority_domain":row["authority_domain"],"reference":reference}
    rows = {}
    def add(name,mode,phase,kind,*,expected=None,sources=()):
        require(name not in rows and name not in (".","..") and "/" not in name,
                "explicit owner publication name aliases another output")
        rows[name] = {"mode":mode,"phase":phase,"byte_relation":kind,
                      "sources":[source(logical) for logical in sources]}
        if expected is not None:
            binding.capture.pinned(expected)
            rows[name]["expected_complete_input"] = expected
    add(model["names"]["SEED_NAME"],0o500,1007,"complete-seed-input-equality",expected=files["seed"])
    boot = "examples/hia_bootstrap/"
    add(model["names"]["COLD_NAME"],0o500,4309,"native-derived-output",
        sources=(boot+"source_release_cold_admit.hepta",boot+"source_build_packer.hepta",
                 boot+"selfhost.hepta",boot+"source_current_release_inventory.hepta",
                 "docs/HIA_SELFHOST_CORE_SUPPORT.json"))
    for logical in model["resources"]:
        selected = source(logical)
        add(Path(logical).name,0o400,1302,"complete-source-view-equality",
            expected=selected["reference"],sources=(logical,))
    add(model["names"]["MANIFEST_NAME"],0o400,2007,"native-derived-output",
        sources=(boot+"source_compiler_manifest.hepta",boot+"core_json_cli_packer.hepta",
                 boot+"selfhost.hepta"))
    for key,prefix,phase in (("ENTRY_NAME","release_build_entry",6016),
                             ("WORKER_ENTRY_NAME","worker_install_entry",6116)):
        add(model["names"][key],0o500,phase,"native-derived-output",
            sources=tuple(boot+name+".hepta" for name in
                ("source_filter_member",prefix,prefix+"_packer",prefix+"_bind",
                 "source_build_packer","selfhost","sha256_stream")))
    require(len(rows) == 13,"complete owner publication domain differs")
    return {"model":model,"publications":rows,
            "compiler_and_cold_report_are_imported_fds_not_extra_stage_publications":True,
            "native_derived_bytes_independently_recompiled":False}

def exact_stage_domain(graph, owner_publications, stage):
    initial = graph["initial_products"]
    products = graph["all_products"]
    require(len(initial) == len(set(initial)) == 201
            and len(products) == len(set(products))
            and set(initial) <= set(products), "complete current product graph differs")
    require(not set(products).intersection(owner_publications),
            "product graph aliases an original owner publication")
    expected = set(products) | set(owner_publications)
    require(set(stage) == expected, {"complete_stage_domain":{
        "missing":sorted(expected-set(stage)), "unexpected":sorted(set(stage)-expected)}})
    return sorted(expected)

def observe_stage_contract(binding, view, report, stage, deadline_ns):
    graph = view.report["relations"]["producer_graph"]
    contract = owner_stage_contract(binding,view,report["files"])
    domain = exact_stage_domain(graph,contract["publications"],stage)
    initial = set(graph["initial_products"])
    observations = {}
    for name in domain:
        remaining(deadline_ns)
        row = stage[name]
        raw = binding.capture.read(row["path"],expected=raw_ref(row),limit=PACKAGE_LIMIT)
        mode = stat.S_IMODE(row["physical"]["st_mode"])
        if name in contract["publications"]:
            authority = contract["publications"][name]
            require(mode == authority["mode"], "owner publication mode differs: "+name)
            if "expected_complete_input" in authority:
                require(raw == binding.capture.pinned(authority["expected_complete_input"]),
                        "complete owner publication bytes differ: "+name)
            observations[name] = {**authority,"actual_file":raw_ref(row)}
        else:
            expected_mode = 0o500 if name in initial or raw[:4] == b"\x7fELF" else 0o400
            require(len(raw) >= 4 and mode == expected_mode,
                    "original member/DAG publication mode differs: "+name)
            observations[name] = {"mode":mode,"actual_file":raw_ref(row),
                "byte_relation":"native-owner-product-observed-and-compared-to-entire-package"}
    return {"expected_stage":domain,"owner_contract":contract,"publications":observations}


def package_observation(raw, stage_files, capture, deadline_ns):
    """Read every HIASET01/member byte; native admission remains in the owner."""
    require(type(raw) is bytes and 64 <= len(raw) <= PACKAGE_LIMIT,"complete bounded release set required")
    magic,version,nvol,nmem,manifest,total,payload,reserved = struct.unpack_from("<8s7Q",raw)
    require(magic == b"HIASET01" and version == 1 and 1 <= nvol <= 4
            and 1 <= nmem <= 1024 and reserved == 0 and total == len(raw)
            and 64+nvol*64 <= manifest <= total,"complete native release-set header differs")
    rows,volumes = [], []
    cursor = manifest
    for number in range(nvol):
        remaining(deadline_ns)
        at,size,first,count = struct.unpack_from("<4Q",raw,64+number*64)
        digest = raw[96+number*64:128+number*64]
        require(at == cursor and 24 <= size <= total-at and first == len(rows)
                and count > 0 and count <= nmem-first,"release volume extent/index differs")
        volume = raw[at:at+size]
        require(hashlib.sha256(volume).digest() == digest,"complete release volume digest differs")
        vmagic,vcount,vreserved = struct.unpack_from("<8s2Q",volume)
        require(vmagic in (b"HIAREL01",b"HIAREL02") and vcount == count and vreserved == 0,
                "native release-volume header differs")
        offset = 24
        for _ in range(count):
            require(offset <= size-24,"truncated release member header")
            length,mode,extent = struct.unpack_from("<3Q",volume,offset)
            offset += 24
            require(1 <= length <= 127 and length <= size-offset and mode in (0o400,0o500),
                    "release member name or mode differs")
            name = volume[offset:offset+length].decode("ascii")
            require(name not in (".","..") and "/" not in name and "\0" not in name,
                    "release member is not a plain source-bound basename")
            offset += length
            require(extent <= size-offset,"truncated release member bytes")
            member = volume[offset:offset+extent]
            require(not rows or rows[-1]["name"] < name,"release member order/uniqueness differs")
            rows.append({"name":name,"mode":mode,"bytes":extent,"volume":number,
                         "offset":offset,"sha256":sv.digest(member)})
            require(name in stage_files,"release set contains a member absent from actual stage")
            original = stage_files[name]
            observed = capture.read(original["path"],expected=raw_ref(original),limit=PACKAGE_LIMIT)
            require(observed == member and stat.S_IMODE(original["physical"]["st_mode"]) == mode,
                    "complete package member differs from actual published stage")
            offset += extent
        require(offset == size,"release volume has unexplained trailing bytes")
        volumes.append({"offset":at,"bytes":size,"first":first,"count":count,"sha256":digest.hex()})
        cursor += size
    require(cursor == total and len(rows) == nmem and set(stage_files) == {x["name"] for x in rows}
            and sum(x["bytes"] for x in rows) == payload,"complete package/stage membership differs")
    cursor = 64+nvol*64
    for row in rows:
        require(cursor <= manifest-72,"truncated release-set member directory")
        length,mode,extent,volume,offset = struct.unpack_from("<5Q",raw,cursor)
        digest = raw[cursor+40:cursor+72]
        require(length <= manifest-cursor-72,"truncated release-set member name")
        name = raw[cursor+72:cursor+72+length].decode("ascii")
        require((name,mode,extent,volume,offset,digest.hex()) ==
                (row["name"],row["mode"],row["bytes"],row["volume"],row["offset"],row["sha256"]),
                "complete release-set directory and embedded member differ")
        cursor += 72+length
    require(cursor == manifest,"release-set directory extent differs")
    return {"schema":"hepta.hia.release-set-byte-observation.v1","bytes":len(raw),
            "sha256":sv.digest(raw),"files":len(rows),"volumes":len(volumes),
            "payload_bytes":payload,"members":rows,"volume_rows":volumes,
            "native_admission_replaced":False}

def release_observation(binding, view, report, installed, deadline_ns):
    result = report["native_result"]
    exact(result,{"schema","sha256","bytes","files","volumes","published","source_attested"},
          "complete original release finalizer result required")
    require(result["schema"] == "hepta.hia.release-set-finalize.v1"
            and result["published"] is True and result["source_attested"] is True,
            "native release did not reach its final attested success boundary")
    observed = report["filesystem"]["files"]
    stage = {name[6:]:row for name,row in observed.items() if name.startswith("stage/")}
    stage_contract = observe_stage_contract(binding,view,report,stage,deadline_ns)
    path = installed/"store.hiapack"
    raw = binding.capture.read(path,limit=PACKAGE_LIMIT)
    package = sv.pin(raw,path)
    observation = package_observation(raw,stage,binding.capture,deadline_ns)
    require(all(result[key] == observation[key] for key in ("sha256","bytes","files","volumes")),
            "native finalizer result differs from full actual package")
    return package, {"native_result":result,"package":package,"package_observation":observation,
        "complete_stage_contract":stage_contract,
        "actual_initial_members":list(view.report["relations"]["producer_graph"]["initial_products"]),
        "actual_prelude_outputs":[{"stage":row["stage"],"outputs":row["outputs"]}
            for row in view.report["relations"]["producer_graph"]["stages"]]}

def worker_observation(binding, view, source27, metadata, report, installed, package, deadline_ns):
    result = report["native_result"]
    fields = {"schema","installed","source_attested","production_activated","package_sha256",
              "native_helpers_manifest","native_helpers_sha256","python_executable",
              "native_worker_executable_sha256","runtime_config",
              "hia_controller_manifest","hia_controller_sha256"}
    kinds = ("read","readonly","native","evaluate-replay","evaluate-intake","evaluate-full")
    for kind in kinds:
        label = kind.replace("-","_")
        fields.update(("native_"+label+"_worker_manifest","native_"+label+"_worker_sha256"))
    exact(result,fields,"complete actual mode1 native Worker success fields required")
    require(result["schema"] == "hepta.hia.native-worker-install.v1"
            and result["installed"] is True and result["source_attested"] is True
            and result["production_activated"] is False and result["package_sha256"] == package["sha256"],
            "Worker did not reach the actual source-attested success boundary")
    files = report["filesystem"]["files"]
    prefix = installed.name+"/"
    installed_files = {name[len(prefix):]:row for name,row in files.items() if name.startswith(prefix)}
    native_pins = {}
    def emitted(field,relative,digest_field=None):
        require(result[field] == str(installed/relative) and relative in installed_files,
                "actual Worker result path escaped its fixed installation slot: "+field)
        row = installed_files[relative]
        raw = binding.capture.read(row["path"],expected=raw_ref(row),limit=PACKAGE_LIMIT)
        if digest_field is not None:
            require(sv.hexadecimal(result[digest_field]) and sv.digest(raw) == result[digest_field],
                    "actual Worker result digest differs: "+field)
        native_pins[field] = raw_ref(row)
        return raw
    emitted("native_helpers_manifest","worker.json","native_helpers_sha256")
    worker = emitted("python_executable","hia-agent-worker","native_worker_executable_sha256")
    binding.module("tools.qualify_hia_selfhost_cli").inspect_executable(worker)
    emitted("runtime_config","runtime-config.json")
    for kind in kinds:
        label = kind.replace("-","_")
        emitted("native_"+label+"_worker_manifest",kind+"-worker.json","native_"+label+"_worker_sha256")
    controller = Path(result["hia_controller_manifest"])
    require(controller.parent.parent == installed/"controller"
            and sv.hexadecimal(controller.parent.name)
            and controller.name == "hia-controller.json","actual native controller result path differs")
    emitted("hia_controller_manifest",controller.relative_to(installed).as_posix(),"hia_controller_sha256")
    worker_package = binding.capture.read(installed/"store.hiapack",limit=PACKAGE_LIMIT)
    original_package = binding.capture.read(package["path"],expected=package,limit=PACKAGE_LIMIT)
    require(worker_package == original_package,"Worker's independently reconstructed complete package differs")
    stage = {name[6:]:row for name,row in files.items() if name.startswith("stage/")}
    package_readback = package_observation(worker_package,stage,binding.capture,deadline_ns)
    for member in package_readback["members"]:
        key = "store/"+package["sha256"]+"/"+member["name"]
        require(key in installed_files,"actual installed store member absent")
        raw = binding.capture.read(installed_files[key]["path"],expected=raw_ref(installed_files[key]),limit=PACKAGE_LIMIT)
        require(len(raw) == member["bytes"] and sv.digest(raw) == member["sha256"]
                and stat.S_IMODE(installed_files[key]["physical"]["st_mode"]) == member["mode"],
                "actual installed store member bytes or mode differ")
    decoder = binding.module("tools.hia_worker_install_recipe_admission")
    author = binding.module("tools.generate_hia_worker_install_recipes")
    stages = []
    require(len(metadata["stages"]) == 17,"complete current seventeen installation stages required")
    for stage in metadata["stages"]:
        remaining(deadline_ns)
        logical = author.recipe_path("03",stage["kind"])
        ref = source27.report["outputs"][logical]
        decoded = decoder.decode_installation_recipe(binding.capture.pinned(ref))
        publications,retained = [],[]
        for operation,identity,args,payload in decoded["nodes"]:
            if operation not in (20,21,23):
                continue
            if operation == 21:
                retained.append(payload.decode("ascii"))
                continue
            name = (payload.split(b"\0")[1] if operation == 23 else payload).decode("ascii")
            require(name in installed_files,"actual decoded Worker publication is absent: "+name)
            row = installed_files[name]
            require(stat.S_IMODE(row["physical"]["st_mode"]) == args[1],"actual decoded Worker publication mode differs")
            binding.capture.read(row["path"],expected=raw_ref(row),limit=PACKAGE_LIMIT)
            publications.append({"path":name,"mode":args[1],"file":raw_ref(row),"operation":operation})
        stages.append({"kind":stage["kind"],"recipe":ref,"nodes":len(decoded["nodes"]),
                       "actual_publications":publications,"retained_names":retained,
                       "retained_bytes_observed_after_exit":False})
    require([row["kind"] for row in stages] == list(inputs.STAGES),
            "actual source-bound Worker stage order differs")
    return {"native_result":result,"installed_files":native_pins,"stages":stages,
            "package_readback":package_readback,"complete_native_success_boundary":True,
            "configuration_mode":1,"configuration_mode2_37_qualified":False,
            "installed_native_worker_not_python_reference":True}

def admit_native_tools(binding):
    """Bind every executable alias used by the unchanged mechanical builders."""
    by_path = {ref["path"]:ref for ref in binding.common["tools"].values()}
    relations = []
    for name in ("as","objcopy","nm","objdump","readelf"):
        located = shutil.which(name,path=binding.common["environment"].get("PATH",""))
        require(located is not None,"explicit native mechanical tool is absent: "+name)
        for invoked in dict.fromkeys((located,"/usr/bin/"+name)):
            path = Path(invoked)
            resolved = path.resolve(strict=True)
            require(str(resolved) in by_path,"invoked native tool lacks an explicit complete pin: "+str(path))
            binding.capture.pinned(by_path[str(resolved)])
            relations.append({"invoked":str(path),"resolved":str(resolved),
                              "native9":sv.physical(path.lstat()),"tool":by_path[str(resolved)]})
    return relations

def recheck_native_tools(binding, relations):
    for row in relations:
        path = Path(row["invoked"])
        require(sv.physical(path.lstat()) == row["native9"]
                and str(path.resolve(strict=True)) == row["resolved"],"mechanical tool alias changed")
        binding.capture.pinned(row["tool"])

def installation_command(common,input_path,output,request_path):
    return [common["tools"]["python"]["path"],"-I","-B",str(ROOT/EXECUTOR_PATH),
            "--child","--input",str(input_path),"--output",str(output),
            "--owner-request",str(request_path)]

def checked_transport_request(binding, request, input_path, output):
    fields = {"schema","command","cwd","env","stdout_path","stderr_path","receipt_path",
              "parent_pid","started_ns","deadline_ns","qualification_seconds","cleanup_seconds",
              "implementation_sha256"}
    exact(request,fields,"complete explicit 3600 process-owner request required")
    require(request["schema"] == "hepta.hia.current-installation-process-owner.v1"
            and request["qualification_seconds"] == 3600 and request["cleanup_seconds"] == 3
            and type(request["started_ns"]) is int and request["started_ns"] > 0
            and request["deadline_ns"] == request["started_ns"]+3600_000_000_000
            and type(request["parent_pid"]) is int and request["parent_pid"] > 0
            and request["cwd"] == str(ROOT)
            and sv.same(request["env"],binding.common["environment"]),
            "explicit installation owner identity/deadline/environment differs")
    parent = Path(output).parent
    paths = {key:str(parent/name) for key,name in
             (("stdout_path","stdout.bin"),("stderr_path","stderr.bin"),("receipt_path","owner.json"))}
    require(all(request[key] == value for key,value in paths.items())
            and request["command"] == installation_command(binding.common,input_path,output,
                    paths["receipt_path"]+".request.json")
            and sys.argv == request["command"][3:]
            and request["implementation_sha256"] == sv.digest(current_bytes(binding,OWNER_PATH)),
            "actual child argv or installation-owner implementation differs")
    remaining(request["deadline_ns"])
    return request["deadline_ns"]

def installation_child(input_path, output, owner_request):
    started = time.monotonic_ns()
    cap = sv.Capture()
    binding = capsule = None
    deadline_ns = None
    created = False
    tool_aliases = []
    artifact_roots = []
    report = {"schema":SCHEMA,"status":"FAIL","input":None,"common":None,
              "actual_pid":os.getpid(),"actual_parent_pid":os.getppid(),
              "owner_request":None,"deadline_ns":None,"construction":{},"sequence":[],
              "release":None,"worker":None,"error":None,"closure":[],
              "complete_201_member_release_executed":False,
              "complete_17_stage_worker_installation_executed":False,**SCOPE}
    try:
        input_path = sv.canonical(input_path)
        raw = cap.read(input_path,limit=64<<20)
        report["input"] = sv.pin(raw,input_path)
        spec = checked_spec(sv.document(raw))
        report["common"] = spec["common"]
        request_raw = cap.read(owner_request,limit=4<<20)
        report["owner_request"] = sv.pin(request_raw,owner_request)
        request = sv.document(request_raw)
        require(type(request.get("deadline_ns")) is int
                and request.get("qualification_seconds") == 3600 and request.get("cleanup_seconds") == 3,
                "complete installation transport request required before admission")
        deadline_ns = request["deadline_ns"]; remaining(deadline_ns)
        output = fresh_directory(output); created = True
        binding = inputs.Binding(spec["common"]); binding.admit()
        checked_transport_request(binding,request,input_path,output)
        report["deadline_ns"] = deadline_ns
        tool_aliases = admit_native_tools(binding)
        report["mechanical_tools"] = tool_aliases
        view, relation, source27, metadata = admit_prepared_chain(binding,spec)
        report["admission"] = {"source_view":spec["source_view"],
                              "dynamic_preparation":spec["dynamic_preparation"],
                              "source27_author":source27.reference,
                              "source_plan":relation["source_plan"]}
        worker_author = binding.module("tools.generate_hia_worker_install_owner")
        supplied = sorted(worker_author.TEXT[key].decode("ascii") for key in ("PACKAGE_PIN","INVENTORY","ROOTS"))
        require(relation["worker_owner_supplied_inputs_still_required"] == supplied,
                "Worker supplied-input domain differs from actual current owner")
        binding.capture.pinned(spec["configuration"])
        for name in spec["artifact_roots"]:
            path = sv.canonical(name)
            require(path.is_dir(),"explicit Worker artifact root must be an existing ordinary directory")
            artifact_roots.append({"path":str(path),"native9":sv.physical(path.lstat())})
        report["artifact_root_observations"] = artifact_roots
        capsule = binding.module("tools.generate_hia_current_worker_capsule_recipes").Capture()
        construction = output/"construction"; construction.mkdir(mode=0o700)
        seed,seed_report = construct_seed(binding,construction/"seed",deadline_ns)
        report["construction"]["seed"] = seed_report
        capture,capture_report = construct_capture(binding,construction/"capture",deadline_ns)
        report["construction"]["capture"] = capture_report
        runner,runner_report = construct_runner(binding,construction/"runner",deadline_ns)
        report["construction"]["runner"] = runner_report
        release_owner,release_build = construct_owner(binding,view,relation,"release",
                                                       construction/"release-owner",capsule,deadline_ns)
        report["construction"]["release_owner"] = release_build
        worker_owner,worker_build = construct_owner(binding,view,relation,"worker",
                                                      construction/"worker-owner",capsule,deadline_ns)
        report["construction"]["worker_owner"] = worker_build
        report["construction_tree"] = tree_observation(binding.capture,construction,deadline_ns)
        files = {"runner":runner,"seed":seed,"capture":capture,
                 "cold_report":binding.common["cold_report"],"compiler":binding.common["compiler"]}
        report["native_files"] = files
        native = output/"native"; native.mkdir(mode=0o700)
        release,release_ref,release_root = invoke_owner(binding,view,spec,"release",release_owner,
                                                        files,native/"release",deadline_ns)
        report["sequence"].append({"kind":"release","report":release_ref})
        package,release_result = release_observation(binding,view,release,release_root,deadline_ns)
        report["release"] = release_result
        report["complete_201_member_release_executed"] = True
        worker,worker_ref,worker_root = invoke_owner(binding,view,spec,"worker",worker_owner,
                                                    files,native/"worker",deadline_ns,package=package)
        report["sequence"].append({"kind":"worker","report":worker_ref})
        report["worker"] = worker_observation(binding,view,source27,metadata,worker,worker_root,package,deadline_ns)
        report["complete_17_stage_worker_installation_executed"] = True
        remaining(deadline_ns)
        report["status"] = "CURRENT_NATIVE_INSTALLATION_COMPLETED"
    except BaseException as error:
        report["error"] = repr(error)
        report["traceback"] = traceback.format_exc()
    finally:
        if created and binding is not None:
            for kind in ("release","worker"):
                path = output/"native"/kind/"NATIVE_RESULT.json"
                if path.is_file() and not any(x["kind"] == kind for x in report["sequence"]):
                    try:
                        raw = binding.capture.read(path,limit=64<<20)
                        report["sequence"].append({"kind":kind,"report":sv.pin(raw,path)})
                    except BaseException as error:
                        report["closure"].append({"native_result":repr(error)})
            for entry in report["sequence"]:
                try:
                    observed = sv.document(binding.capture.pinned(entry["report"]))
                    if observed.get("filesystem") is not None:
                        require(deadline_ns is not None,"actual shared deadline unavailable")
                        again = tree_observation(binding.capture,observed["filesystem"]["root"],deadline_ns)
                        require(sv.same(again,observed["filesystem"]),"complete native output tree changed")
                except BaseException as error:
                    report["closure"].append({entry["kind"]:repr(error)})
            if report.get("construction_tree") is not None:
                try:
                    again = tree_observation(binding.capture,report["construction_tree"]["root"],deadline_ns)
                    require(sv.same(again,report["construction_tree"]),"complete construction output tree changed")
                except BaseException as error:
                    report["closure"].append({"construction":repr(error)})
        if capsule is not None:
            try:
                capsule.close()
            except BaseException as error:
                report["closure"].append({"native_construction_inputs":repr(error)})
        if binding is not None:
            try:
                recheck_native_tools(binding,tool_aliases)
            except BaseException as error:
                report["closure"].append({"mechanical_tools":repr(error)})
            for row in artifact_roots:
                try:
                    require(sv.physical(Path(row["path"]).lstat()) == row["native9"],
                            "explicit Worker artifact root changed")
                except BaseException as error:
                    report["closure"].append({"artifact_root":repr(error)})
            report["closure"].extend(binding.close())
        try:
            cap.close()
        except BaseException as error:
            report["closure"].append({"request_and_input":repr(error)})
        report["finished_ns"] = time.monotonic_ns()
        report["elapsed_seconds"] = (report["finished_ns"]-started)/1e9
        if deadline_ns is None or report["finished_ns"] >= deadline_ns:
            report["closure"].append({"shared_deadline":"absent or exceeded"})
        if report["closure"]:
            report["status"] = "FAIL"
        if created:
            reference = write_file(output/"NATIVE_INSTALLATION.json",sv.wire(report))
            print(sv.wire({"schema":SCHEMA,"status":report["status"],"report":reference}).decode(),end="",flush=True)
        else:
            print(sv.wire(report).decode(),end="",flush=True)
    return 0 if report["status"] == "CURRENT_NATIVE_INSTALLATION_COMPLETED" else 1

def installation_outer(input_path,output):
    started_ns = time.monotonic_ns()
    whole_deadline_ns = started_ns+3660_000_000_000
    cap = sv.Capture()
    binding = None
    created = False
    originals = {}
    child_output = None
    report = {"schema":SCHEMA,"status":"FAIL","input":None,"common":None,"owner_returned":None,
              "owner_files":{},"owner_relation":None,"native_installation":None,
              "qualification_seconds":3600,"cleanup_seconds":3,"outer_transport_seconds":3660,
              "outer_started_ns":started_ns,"outer_deadline_ns":whole_deadline_ns,
              "error":None,"closure":[],**SCOPE}
    try:
        input_path = sv.canonical(input_path)
        raw = cap.read(input_path,limit=64<<20)
        report["input"] = sv.pin(raw,input_path)
        spec = checked_spec(sv.document(raw))
        report["common"] = spec["common"]
        output = fresh_directory(output); created = True
        binding = inputs.Binding(spec["common"]); binding.admit()
        report["core_capture"] = write_file(output/"CORE_CAPTURE.json",sv.wire({
            "context":binding.context,"source":binding.core.snapshot,"git":binding.core.git,
            "cold_selected_source_relation":binding.cold_relation}))
        owner = binding.module("tools.hia_current_installation_process_owner")
        implementation = sv.digest(current_bytes(binding,OWNER_PATH))
        require(owner.QUALIFICATION_SECONDS == 3600 and owner.CLEANUP_SECONDS == 3,
                "new installation transport profile changed")
        require(binding.module("tools.hia_selfhost_process_owner").QUALIFICATION_SECONDS == 180,
                "original preparation process owner was changed")
        paths = {key:str(output/name) for key,name in
                 (("stdout_path","stdout.bin"),("stderr_path","stderr.bin"),("receipt_path","owner.json"))}
        originals = {**paths,"request":paths["receipt_path"]+".request.json",
                     "owner_stdout":paths["receipt_path"]+".stdout.log",
                     "owner_stderr":paths["receipt_path"]+".stderr.log"}
        child_output = output/"installation"
        command = installation_command(spec["common"],input_path,child_output,originals["request"])
        require(whole_deadline_ns-time.monotonic_ns() >= 3605_000_000_000,
                "full 3600/3 transport and original owner observation wait do not fit outer3660")
        returned = owner.run_owned(command,cwd=ROOT,env=spec["common"]["environment"],
                                   **paths,qualification_seconds=3600,cleanup_seconds=3)
        report["owner_returned"] = returned
        material = {}
        for name,path in originals.items():
            material[name] = cap.read(path,limit=64<<20)
            report["owner_files"][name] = sv.pin(material[name],path)
        report["returned_file"] = write_file(output/"RETURNED.json",sv.wire(returned))
        cap.pinned(report["returned_file"])
        native_path = child_output/"NATIVE_INSTALLATION.json"
        native = None
        if native_path.is_file():
            native_raw = cap.read(native_path,limit=64<<20)
            report["native_installation"] = sv.pin(native_raw,native_path)
            native = sv.document(native_raw)
            report["native_observed_status"] = native.get("status")
            report["native_observed_error"] = native.get("error")
        request,receipt = installation_owner_relation(returned,material["request"],material["receipt_path"],
            cwd=ROOT,command=command,environment=spec["common"]["environment"],paths=paths,
            implementation=implementation)
        report["owner_relation"] = {"entire_raw_receipt_matches":True,"request":report["owner_files"]["request"],
            "receipt":report["owner_files"]["receipt_path"],"actual_parent_pid":request["parent_pid"],
            "actual_supervisor_pid":receipt["supervisor_pid"],"deadline_ns":request["deadline_ns"]}
        require(started_ns <= request["started_ns"] < request["deadline_ns"]
                and request["deadline_ns"]+3_000_000_000 <= whole_deadline_ns,
                "actual installation deadline falls outside the explicit outer transport")
        require_completed_installation_owner(returned,receipt)
        require(type(native) is dict and native["schema"] == SCHEMA
                and native["status"] == "CURRENT_NATIVE_INSTALLATION_COMPLETED"
                and native["error"] is None and native["closure"] == []
                and native["actual_pid"] == receipt["qualification_pid"]
                and native["actual_parent_pid"] == receipt["supervisor_pid"]
                and native["deadline_ns"] == request["deadline_ns"]
                and request["started_ns"] < native["finished_ns"] < request["deadline_ns"]
                and sv.same(native["input"],report["input"])
                and sv.same(native["owner_request"],report["owner_files"]["request"])
                and sv.same(native["common"],spec["common"])
                and all(sv.same(native[k],v) for k,v in SCOPE.items()),
                "complete actual child identity/result/deadline relation differs")
        require(material["stderr_path"] == b""
                and material["stdout_path"] == sv.wire({"schema":SCHEMA,
                    "status":native["status"],"report":report["native_installation"]}),
                "actual installation child streams differ from its complete report")
        view,relation,source27,metadata = admit_prepared_chain(binding,spec)
        require(sv.same(native["admission"],{"source_view":spec["source_view"],
                    "dynamic_preparation":spec["dynamic_preparation"],
                    "source27_author":source27.reference,"source_plan":relation["source_plan"]}),
                "installation admission differs from the independently reread chain")
        require([entry["kind"] for entry in native["sequence"]] == ["release","worker"],
                "both original native owners must have completed in order")
        native_results = {}
        for entry in native["sequence"]:
            observed = sv.document(cap.pinned(entry["report"]))
            observed_native_relation(binding,cap,spec,view,native,observed,
                expected_kind=entry["kind"],deadline_ns=request["deadline_ns"],
                outer_deadline_ns=whole_deadline_ns,child_output=child_output)
            native_results[entry["kind"]] = observed
        release_root = child_output/"native"/"release"/"filesystem"/spec["release_name"]
        package,release_detail = release_observation(binding,view,native_results["release"],
                                                     release_root,whole_deadline_ns)
        worker_root = child_output/"native"/"worker"/"filesystem"/spec["release_name"]
        worker_detail = worker_observation(binding,view,source27,metadata,native_results["worker"],
                                            worker_root,package,whole_deadline_ns)
        require(sv.same(release_detail,native["release"]) and sv.same(worker_detail,native["worker"])
                and native["complete_201_member_release_executed"] is True
                and native["complete_17_stage_worker_installation_executed"] is True,
                "complete package/installed member/readback relation differs")
        whole_tree = tree_observation(cap,child_output,whole_deadline_ns)
        report["complete_child_tree"] = write_file(output/"CHILD_FILES.json",sv.wire(whole_tree))
        cap.pinned(report["complete_child_tree"])
        report["actual_release"] = native["release"]
        report["actual_worker"] = native["worker"]
        report["complete_201_member_release_executed"] = True
        report["complete_17_stage_worker_installation_executed"] = True
        report["status"] = "PASS_CURRENT_NATIVE_INSTALLATION"
    except BaseException as error:
        report["error"] = repr(error)
        report["traceback"] = traceback.format_exc()
    finally:
        if created:
            if child_output is not None and (child_output/"NATIVE_INSTALLATION.json").is_file():
                try:
                    path = child_output/"NATIVE_INSTALLATION.json"
                    raw = cap.read(path,limit=64<<20)
                    observed = sv.document(raw)
                    report["native_installation"] = sv.pin(raw,path)
                    report["native_observed_status"] = observed.get("status")
                    report["native_observed_error"] = observed.get("error")
                except BaseException as error:
                    report["closure"].append({"native_failure_original":repr(error)})
            for name,path in originals.items():
                try:
                    if Path(path).is_file():
                        raw = cap.read(path,limit=64<<20)
                        if name not in report["owner_files"]:
                            report["owner_files"][name] = sv.pin(raw,path)
                except BaseException as error:
                    report["closure"].append({name:repr(error)})
            if report.get("complete_child_tree") is not None:
                try:
                    before = sv.document(cap.pinned(report["complete_child_tree"]))
                    again = tree_observation(cap,child_output,whole_deadline_ns)
                    require(sv.same(before,again),"complete native installation originals changed")
                except BaseException as error:
                    report["closure"].append({"native_originals":repr(error)})
        if binding is not None:
            report["closure"].extend(binding.close())
        try:
            cap.close()
        except BaseException as error:
            report["closure"].append({"captured_materials":repr(error)})
        report["finished_ns"] = time.monotonic_ns()
        report["elapsed_seconds"] = (report["finished_ns"]-started_ns)/1e9
        if report["finished_ns"] >= whole_deadline_ns:
            report["closure"].append({"outer_transport":"3660 seconds exceeded"})
        if report["closure"]:
            report["status"] = "FAIL"
        if created:
            reference = write_file(output/"REPORT.json",sv.wire(report))
            print(sv.wire({"schema":SCHEMA,"status":report["status"],"report":reference}).decode(),end="",flush=True)
        else:
            print(sv.wire(report).decode(),end="",flush=True)
    return 0 if report["status"] == "PASS_CURRENT_NATIVE_INSTALLATION" and time.monotonic_ns() < whole_deadline_ns else 1

def observed_native_relation(binding,cap,spec,view,child,observed,*,expected_kind,
                             deadline_ns,outer_deadline_ns,child_output):
    kind = expected_kind
    folder = child_output/"native"/kind
    fs = folder/"filesystem"
    require(observed["schema"] == SCHEMA and observed["kind"] == kind
            and observed["status"] == "NATIVE_OWNER_COMPLETED" and observed["returncode"] == 0
            and observed["error"] is None and observed["closure"] == []
            and observed["actual_parent_pid"] == child["actual_pid"]
            and observed["deadline_ns"] == deadline_ns
            and 0 < observed["started_ns"] <= observed["exit_observed_ns"] <= observed["finished_ns"] < deadline_ns,
            "actual native result, PID or original deadline differs")
    process = observed["process"]
    require(type(process) is dict and type(process["pid"]) is int and process["pid"] > 0
            and process["pid"] != child["actual_pid"] and process["caller_pid"] == child["actual_pid"]
            and process["caller_parent_pid"] == child["actual_parent_pid"]
            and process["new_session"] is False
            and process["process_group"] == observed["parent_process_group"],
            "actual native caller/process-group relation differs")
    program = child["construction"][kind+"_owner"]["program"]
    require(sv.same(observed["program"],program) and observed["argv"] == [program["path"]]
            and sv.same(observed["files"],child["native_files"])
            and sv.same(observed["source_inventory"],view.report["source_inventory"])
            and observed["environment"] == {"PATH":"","LANG":"C","LC_ALL":"C","TZ":"UTC"},
            "actual native program, files, inventory or environment differs")
    require(sv.same(observed["files"]["compiler"],spec["common"]["compiler"])
            and sv.same(observed["files"]["cold_report"],spec["common"]["cold_report"]),
            "native call used another cold compiler/report")
    records = observed["descriptors"]
    exact(records,{"before","after","closed"},"complete native descriptor record required")
    before,after = records["before"],records["after"]
    require(type(before) is dict and type(after) is dict and set(before) == set(after)
            and all(str(int(k)) == k and 3 <= int(k) <= 2147483647 for k in before)
            and records["closed"] == sorted(int(k) for k in before),
            "every retained descriptor must have a final observation and actual close")
    rows = {row["label"]:(int(fd),row) for fd,row in before.items()}
    labels = ["source","stage","work",*FILE_ROLES,"root","installation","request","program"]
    if kind == "worker":
        labels += ["package","configuration"]
    require(len(rows) == len(before) and set(rows) == set(labels),"native descriptor label domain differs")
    fds = [rows[label][0] for label in ("source","stage","work",*FILE_ROLES,"root","installation")]
    inventory = cap.pinned(view.report["source_inventory"])
    raw_files = {key:cap.pinned(observed["files"][key]) for key in FILE_ROLES}
    name = spec["release_name"].encode("ascii")
    expected_frame = struct.pack("<8s15Q",PROTOCOLS[kind].encode("ascii"),child["actual_pid"],deadline_ns,
        *fds,len(name),len(inventory),201)
    expected_frame += b"".join(bytes.fromhex(sv.digest(raw_files[k])) for k in FILE_ROLES)+name+inventory
    immutable = {**raw_files,"program":cap.pinned(program)}
    options = []
    if kind == "worker":
        require(sv.same(observed["package"],child["release"]["package"])
                and sv.same(observed["configuration"],spec["configuration"])
                and observed["artifact_roots"] == spec["artifact_roots"],"actual Worker options differ")
        package = cap.read(observed["package"]["path"],expected=observed["package"],limit=PACKAGE_LIMIT)
        configuration = cap.pinned(spec["configuration"])
        roots = [x.encode("utf-8") for x in spec["artifact_roots"]]
        encoded = struct.pack("<Q",len(roots))+b"".join(struct.pack("<Q",len(x))+x for x in roots)
        package_fd,configuration_fd = rows["package"][0],rows["configuration"][0]
        expected_frame += struct.pack("<8s3Q",b"HIAWOP03",package_fd,len(encoded),1)+bytes.fromhex(sv.digest(package))+encoded
        expected_frame += struct.pack("<8sQ",b"HIAWCF01",configuration_fd)+bytes.fromhex(sv.digest(configuration))
        immutable.update(package=package,configuration=configuration)
        options = [package_fd,configuration_fd]
    immutable["request"] = expected_frame
    require(observed["frame"]["path"] == str(folder/"NATIVE_INPUT.bin")
            and cap.pinned(observed["frame"]) == expected_frame,
            "complete native frame differs from actual PID/deadline/FD/full-input bindings")
    for label,raw in immutable.items():
        fd,row = rows[label]
        require(row["kind"] == "sealed" and row["path"] is None and row["seals"] == SEALS
                and sv.same(row["pin"],byte_pin(raw)) and row["native9"] == after[str(fd)]
                and row["native9"]["st_size"] == len(raw)
                and stat.S_ISREG(row["native9"]["st_mode"])
                and stat.S_IMODE(row["native9"]["st_mode"]) == (
                    0o500 if label in ("runner","seed","capture","compiler","program") else 0o400),
                "complete sealed descriptor relation differs: "+label)
    directories = {"source":Path(view.report["source_view"]),"stage":fs/"stage","work":fs/"work",
                   "root":fs,"installation":fs/spec["release_name"]}
    for label,path in directories.items():
        fd,row = rows[label]
        current = sv.physical(path.lstat())
        require(row["kind"] == "directory" and row["path"] == str(path)
                and row["immutable"] is (label == "source") and current == after[str(fd)]
                and all(current[k] == row["native9"][k] for k in
                    (tuple(current) if label == "source" else ("st_dev","st_ino","st_mode","st_uid","st_gid"))),
                "complete retained directory relation differs: "+label)
    passed = sorted([*fds,*options,rows["program"][0]])
    require(observed["pass_fds"] == passed and len(passed) == len(set(passed))
            and rows["request"][0] not in passed
            and observed["executable"] == "/proc/self/fd/"+str(rows["program"][0]),
            "actual inherited descriptors or sealed native executable differ")
    expected_request = {key:observed[key] for key in (
        "schema","kind","started_ns","deadline_ns","actual_parent_pid","frame",
        "program","files","source_inventory","argv","executable","pass_fds","environment","parent_process_group")}
    expected_request.update(status="FAIL",process=None,returncode=None,stdout=None,stderr=None,
        filesystem=None,error=None,closure=[],descriptors={"before":before,"after":{},"closed":[]})
    if kind == "worker":
        expected_request.update(package=observed["package"],configuration=spec["configuration"],
                                artifact_roots=spec["artifact_roots"])
    require(observed["request"]["path"] == str(folder/"NATIVE_REQUEST.json")
            and cap.pinned(observed["request"]) == sv.wire(expected_request),
            "entire original native request differs from the actual invocation")
    require(observed["stdout"]["path"] == str(folder/"stdout.bin")
            and observed["stderr"]["path"] == str(folder/"stderr.bin")
            and cap.pinned(observed["stderr"]) == b""
            and sv.same(sv.document(cap.pinned(observed["stdout"])),observed["native_result"]),
            "complete native original streams differ")
    require(observed["filesystem"]["root"] == str(fs)
            and sv.same(tree_observation(cap,fs,outer_deadline_ns),observed["filesystem"]),
            "complete actual native filesystem differs")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--child",action="store_true")
    parser.add_argument("--owner-request",type=Path)
    args = parser.parse_args()
    require(args.child == (args.owner_request is not None),
            "only the installation qualification child accepts an explicit owner request")
    if args.child:
        return installation_child(args.input,args.output,args.owner_request)
    return installation_outer(args.input,args.output)

if __name__ == "__main__":
    raise SystemExit(main())
