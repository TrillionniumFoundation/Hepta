"""Build a source-qualified, wholly native command wheel from HIASET01.

Python is the development custody controller and independent ZIP observer.
The original HIA owners qualify and transform the dispatcher; the supplied
native B3 compiles the checked wheel source; the compiled HIA ELF packer emits
the streaming executable; that native executable emits every final ZIP byte.
No Python package member or Python ZIP writer participates in the product.
"""
from __future__ import annotations

from pathlib import Path
from hashlib import sha256
import argparse
import base64
import csv
import ctypes
import io
import json
import os
import re
import resource
import stat
import struct
import subprocess
import sys
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CATALOG = "examples/hia_bootstrap/release_stage_sources.tsv"
STAGE = "examples/hia_bootstrap/release_stage_collection.hiastd"
POLICY = "examples/hia_bootstrap/native_wheel_collection.hepta"
PACKER = "examples/hia_bootstrap/native_wheel_collection_packer.hepta"
CARRIER = "tools/hia_native_wheel_collection_syscalls.S"
SET_LIMIT = 1073872896
DISPATCH_LIMIT = 4194304
REQUEST_LIMIT = 128 + SET_LIMIT + DISPATCH_LIMIT
ZIP_LIMIT = SET_LIMIT + DISPATCH_LIMIT + 1048576
ADDRESS_SPACE_LIMIT = 2 << 30
WHEEL_NAME = "hia_core-0.3.0-py3-none-linux_x86_64.whl"
PREFIX = "hia_core-0.3.0.data/scripts/"
DIST = "hia_core-0.3.0.dist-info/"
METADATA = b"Metadata-Version: 2.1\nName: hia-core\nVersion: 0.3.0\nSummary: HIA Core\nRequires-Python: >=3.11\n\n"
WHEEL = b"Wheel-Version: 1.0\nGenerator: hepta.hia.native-wheel-set.v1\nRoot-Is-Purelib: false\nTag: py3-none-linux_x86_64\n"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _object(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def pin(path):
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(descriptor)
        _require(stat.S_ISREG(before.st_mode), "input is not a regular file: " + str(path))
        digest, size = sha256(), 0
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            while raw := stream.read(1 << 20):
                digest.update(raw)
                size += len(raw)
        after = os.fstat(descriptor)
        _require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                 == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
                 and size == before.st_size, "input changed while being captured: " + str(path))
        named = path.stat(follow_symlinks=False)
        _require((named.st_dev, named.st_ino) == (before.st_dev, before.st_ino),
                 "input path changed while being captured: " + str(path))
        return {"bytes": size, "sha256": digest.hexdigest()}
    finally:
        os.close(descriptor)


def _checked_source(source):
    from tools.hia_release_contract import validate_release_contract
    from tools.generate_hia_source_release_cold_admit import CONTRACT_PATH
    source = Path(source).resolve(strict=True)
    _require(source == ROOT, "native wheel controller must run from the selected source tree")
    contract = validate_release_contract(source)
    files = contract["source_identity"]["files"]
    _require(isinstance(files, dict) and not any(name.endswith((".py", ".pyc", ".pyo", ".pth")) for name in files),
             "native wheel requires a complete native source domain")
    for name in (CATALOG, STAGE, POLICY, PACKER, CARRIER):
        _require(name in files and pin(source / name)["sha256"] == files[name],
                 "selected collection wheel source is absent or stale: " + name)
    rows = [line.split("\t") for line in (source / CATALOG).read_text("ascii").splitlines()]
    stage_ids = [row[1] for row in rows
                 if len(row) == 3 and row[0] == "stage" and row[2] == "native-release-dag-collection"]
    _require(len(stage_ids) == 1, "release catalog does not select one collection stage")
    stage = stage_ids[0]
    _require(["resource", stage, STAGE] in rows, "collection recipe is not selected by the release catalog")
    products = [row[2] for row in rows if len(row) == 3 and row[:2] == ["output", stage]]
    _require(products == ["hia-release-set", "hia-directory-release-set",
                           "hia-release-set-finalize", "hia-subprocess-set"],
             "selected collection publication contract differs")
    contract_pin = pin(source / CONTRACT_PATH)
    admitted = dict(files)
    admitted[CONTRACT_PATH] = contract_pin["sha256"]
    return source, contract, admitted


def expected_wheel_metadata(source=ROOT):
    """Return the actual collection profile metadata after source admission.

    There is no user-controlled format declaration and no dependency on an
    untracked development plan. The checked native contract and selected
    collection catalog row determine the only supported default profile.
    """
    _checked_source(source)
    return METADATA, WHEEL


def _save(path, value):
    pending = path.with_suffix(path.suffix + ".pending")
    with pending.open("w") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(pending, path)


def _construct_writer(source, compiler, output, admitted, *, flat_observer=None):
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools.qualify_hia_selfhost import compile_stage
    from tools.build_hia_source_build import _check_compile_receipt
    compiler_bytes = Path(compiler).read_bytes()
    compiler_pin = {"bytes":len(compiler_bytes),"sha256":sha256(compiler_bytes).hexdigest()}
    _require(pin(compiler) == compiler_pin, "compiler changed before native construction")
    output.mkdir(mode=0o700, exist_ok=False)
    images, receipts, source_pins = {}, {}, {}
    for relative, label in ((POLICY, "native_wheel_collection"),
                            (PACKER, "native_wheel_collection_packer")):
        path = source / relative
        raw = path.read_bytes()
        _require(sha256(raw).hexdigest() == admitted[relative],
                 "native writer source changed before compilation")
        source_pins[relative] = {"bytes":len(raw), "sha256":sha256(raw).hexdigest()}
        _require(Path(compiler).read_bytes() == compiler_bytes, "compiler changed before native compilation")
        image, receipt = compile_stage(output, label, compiler, raw, flat_observer=flat_observer)
        produced = image.read_bytes()
        _check_compile_receipt(receipt, compiler=compiler_bytes, source=raw, produced=produced)
        _require(Path(compiler).read_bytes() == compiler_bytes
                 and path.read_bytes() == raw, "native compilation inputs changed")
        images[label] = produced
        receipts[label] = receipt
    policy = images["native_wheel_collection"]
    compiled_packer = images["native_wheel_collection_packer"]
    _require(0 < len(policy) <= 1048576, "compiled wheel owner exceeds its explicit packer domain")
    wire = b"HIAWSP01" + struct.pack("<3Q", len(policy), 0, 0) + policy
    capacity = len(policy) + 65536
    source_buffer = ctypes.create_string_buffer(b"S"*16 + wire + b"S"*16, len(wire)+32)
    target = ctypes.create_string_buffer(b"O"*16 + b"\xa7"*capacity + b"O"*16, capacity+32)
    workspace = ctypes.create_string_buffer(8)
    owner = NativeHiaJsonImage(compiled_packer, sha256(compiled_packer).hexdigest())
    result = owner._entry(ctypes.addressof(source_buffer)+16, len(wire),
                          ctypes.addressof(target)+16, capacity,
                          ctypes.addressof(workspace), 8)
    _require(176 < result <= capacity, "native collection ELF packer rejected its input")
    actual = target.raw[16:16+result]
    _require(actual.startswith(b"\x7fELF\x02\x01\x01") and actual.endswith(policy),
             "native writer ELF does not bind its complete compiled policy")
    _require(source_buffer.raw == b"S"*16 + wire + b"S"*16
             and target.raw[:16] == target.raw[-16:] == b"O"*16
             and target.raw[16+result:-16] == b"\xa7"*(capacity-result),
             "native ELF packer buffer custody changed")
    binary = output / "hia-wheel-pack-set"
    binary.write_bytes(actual)
    binary.chmod(0o500)
    report = {"schema":"hepta.hia.native-wheel-set-construction.v1", "passed":True,
              "compiler":compiler_pin, "source_pins":source_pins,
              "flat_observer":None if flat_observer is None else {
                  "bytes":len(flat_observer),"sha256":sha256(flat_observer).hexdigest()},
              "images":{name:{"bytes":len(raw),"sha256":sha256(raw).hexdigest()} for name,raw in images.items()},
              "compilation_receipts":receipts, "native_packer_output":pin(binary),
              "native_packer_input":{"bytes":len(wire),"sha256":sha256(wire).hexdigest()},
              "buffer_custody_unchanged":True, "host_elf_linker_used":False,
              "whole_native_delivery_qualified":False}
    _save(output / "build.json", report)
    return binary, report


def _request_file(package, package_pin, original, replacement, output):
    _require(64 <= package_pin["bytes"] <= SET_LIMIT, "collection extent outside the admitted domain")
    _require(176 <= len(replacement) <= DISPATCH_LIMIT
             and replacement.startswith(b"\x7fELF\x02\x01\x01"),
             "qualified wheel dispatcher outside its admitted domain")
    descriptor = os.open(package, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(descriptor)
        _require(stat.S_ISREG(before.st_mode) and before.st_size == package_pin["bytes"],
                 "package changed before the native request capture")
        digest, size = sha256(), 0
        with os.fdopen(descriptor,"rb",closefd=False) as source, output.open("xb") as target:
            header = source.read(64)
            _require(len(header) == 64 and header[:8] == b"HIASET01", "collection profile requires HIASET01")
            volumes = struct.unpack_from("<Q",header,16)[0]
            target.write(b"HIAWSC01" + struct.pack("<3Q",1,package_pin["bytes"],len(replacement))
                         + bytes.fromhex(package_pin["sha256"])
                         + bytes.fromhex(original["sha256"]) + sha256(replacement).digest())
            target.write(header); digest.update(header); size += len(header)
            while raw := source.read(1 << 20):
                target.write(raw); digest.update(raw); size += len(raw)
            target.write(replacement)
            target.flush()
            os.fsync(target.fileno())
        after = os.fstat(descriptor)
        _require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
                 == (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
                 and size == package_pin["bytes"] and digest.hexdigest() == package_pin["sha256"],
                 "package bytes changed during native request capture")
        _require(output.stat().st_size == 128+size+len(replacement) <= REQUEST_LIMIT,
                 "native wheel request extent differs")
        output.chmod(0o400)
        return volumes
    finally:
        os.close(descriptor)


def _run_writer(binary, request, output, stderr):
    def limits():
        resource.setrlimit(resource.RLIMIT_AS,(ADDRESS_SPACE_LIMIT,ADDRESS_SPACE_LIMIT))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    before = {"binary":pin(binary), "request":pin(request)}
    started = time.monotonic_ns()
    with request.open("rb") as source, output.open("xb") as target, stderr.open("xb") as error:
        process = subprocess.Popen([str(binary)],stdin=source,stdout=target,stderr=error,
                                   env={"PATH":"","LANG":"C","LC_ALL":"C"},preexec_fn=limits)
        try:
            code = process.wait(timeout=1800)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise
    result = {"returncode":code, "elapsed_ns":time.monotonic_ns()-started,
              "address_space_limit":ADDRESS_SPACE_LIMIT, "timeout_seconds":1800,
              "stdout":pin(output), "stderr":pin(stderr), "input_pins":before}
    _require({"binary":pin(binary),"request":pin(request)} == before, "native writer inputs changed")
    _require(code == 0 and result["stderr"]["bytes"] == 0 and 0 < result["stdout"]["bytes"] <= ZIP_LIMIT,
             "native collection wheel writer did not finish successfully")
    return result


def _verify_wheel(path, inventory, original, replacement, package_pin, volumes):
    expected = {}
    for member in inventory:
        data = replacement if member["name"] == "hia" else member
        name = PREFIX + member["name"]
        _require(name not in expected, "duplicate target wheel member")
        expected[name] = {"mode":member["mode"],"bytes":data["bytes"],"sha256":data["sha256"]}
    package_metadata = {
        "schema":"hepta.hia.native-wheel-set-package.v1",
        "package_sha256":package_pin["sha256"], "package_bytes":package_pin["bytes"],
        "member_count":len(inventory), "volumes":volumes,
        "original_dispatcher_sha256":original["sha256"],
        "wheel_dispatcher_sha256":replacement["sha256"],
    }
    native_package = (json.dumps(package_metadata,separators=(",",":"))+"\n").encode()
    metadata = {DIST+"METADATA":METADATA, DIST+"WHEEL":WHEEL,
                DIST+"native-package.json":native_package}
    for name,raw in metadata.items():
        expected[name]={"mode":0o400,"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
    expected_names=[*expected,DIST+"RECORD"]
    observed=[]
    with zipfile.ZipFile(path,"r") as archive:
        _require(archive.namelist() == expected_names and archive.comment == b"",
                 "wheel does not contain exactly the complete ordered release and metadata")
        for info in archive.infolist():
            _require(info.compress_type == zipfile.ZIP_STORED and info.extra == b""
                     and info.comment == b"" and not info.is_dir(),
                     "native wheel member framing differs")
            digest,size=sha256(),0
            with archive.open(info,"r") as stream:
                while raw:=stream.read(1<<20):
                    digest.update(raw);size+=len(raw)
            row={"name":info.filename,"mode":(info.external_attr>>16)&0o777,
                 "bytes":size,"sha256":digest.hexdigest()}
            if info.filename in expected:
                _require({k:row[k] for k in ("mode","bytes","sha256")} == expected[info.filename],
                         "native wheel member bytes or mode differ: "+info.filename)
            else:
                _require(row["mode"]==0o400,"native wheel RECORD mode differs")
            observed.append(row)
        for name,raw in metadata.items():
            _require(archive.read(name)==raw, "wheel metadata differs from the admitted profile")
        records=list(csv.reader(io.StringIO(archive.read(DIST+"RECORD").decode("ascii"))))
        _require([row[0] for row in records] == expected_names
                 and records[-1] == [DIST+"RECORD","",""],
                 "native wheel RECORD does not cover every member exactly")
        for row,item in zip(records[:-1],observed[:-1]):
            _require(len(row)==3 and row[1]=="sha256="+base64.urlsafe_b64encode(
                bytes.fromhex(item["sha256"])).rstrip(b"=").decode("ascii")
                and row[2]==str(item["bytes"]), "native wheel RECORD digest or extent differs")
    return observed


def build(source, package, package_sha, compiler, compiler_sha, cold, cold_sha, output):
    """Build the native default wheel from the same source/B3/cold release.

    These are the final-source B3.flat and native cold report. Reusing an old
    package or report is rejected by the original native cold admission owner.
    """
    from tools import qualify_native_wheel_dispatch
    _require(__debug__, "native dispatch qualification requires enabled original custody assertions")
    source,contract,admitted = _checked_source(source)
    package,compiler,cold,output=map(Path,(package,compiler,cold,output))
    inputs={}
    for role,path,expected_sha in (("package",package,package_sha),("compiler",compiler,compiler_sha),("cold",cold,cold_sha)):
        _require(isinstance(expected_sha,str) and re.fullmatch("[0-9a-f]{64}",expected_sha) is not None,
                 role+" SHA must be an explicit lowercase SHA256")
        actual=pin(path)
        _require(actual["sha256"]==expected_sha,role+" identity differs")
        inputs[role]={"path":str(path),**actual}
    _require(64<=inputs["package"]["bytes"]<=SET_LIMIT,"package is outside the collection domain")
    cold_raw=cold.read_bytes()
    _require(sha256(cold_raw).hexdigest()==cold_sha,"cold report changed during capture")
    cold_document=json.loads(cold_raw,object_pairs_hook=_object)
    _require(cold_document["source_manifest"]==admitted,"cold source domain differs from the selected source")
    output.mkdir(mode=0o700,parents=False,exist_ok=False)
    report={"schema":"hepta.hia.native-command-wheel-set-build.v1","passed":False,
            "release_format":"collection","phase":"inputs-captured",**inputs,
            "source_manifest":admitted,"whole_native_delivery_qualified":False,
            "python_import_api_replaced":False}
    report_path=output/"build.json"
    _save(report_path,report)
    try:
        dispatch=output/"dispatch"
        qualify_native_wheel_dispatch.build(source,package,package_sha,compiler,compiler_sha,
                                            cold,cold_sha,dispatch,release_format="collection")
        proof=json.loads((dispatch/"report.json").read_bytes(),object_pairs_hook=_object)
        gates=("passed","exact_native_v2_cold_admitted","ordinary_reproduced_equal",
               "source_seed_reproduces_current_B3","original_180_plus_3_gate_unchanged",
               "only_dispatcher_changed","original_source_and_release_unchanged")
        _require(all(proof.get(gate) is True for gate in gates)
                 and proof.get("source_manifest")==admitted
                 and proof.get("release_format")=="collection",
                 "source-bound native dispatcher qualification is incomplete")
        for role,path in (("package",package),("compiler",compiler),("cold",cold)):
            _require(proof["input_pins"][str(path)]=={k:inputs[role][k] for k in ("bytes","sha256")},
                     "dispatcher proof "+role+" pin differs")
        dispatch_path=dispatch/"hia-wheel"
        replacement=dispatch_path.read_bytes()
        replacement_pin=pin(dispatch_path)
        _require(replacement_pin==proof["wheel_dispatch"],"qualified wheel dispatcher bytes changed")
        inventory=proof["release_inventory"]
        ordinary=[member for member in inventory if member["name"]=="hia"]
        _require(len(ordinary)==1 and ordinary[0]["mode"]==0o500,"ordinary native dispatcher is missing")
        original={k:ordinary[0][k] for k in ("bytes","sha256")}
        _require(original==proof["ordinary_dispatch"],"ordinary dispatcher proof differs from the release")
        report.update(phase="dispatcher-qualified",dispatch_qualification=proof,
                      dispatch_qualification_pin=pin(dispatch/"report.json"),wheel_dispatch=replacement_pin)
        _save(report_path,report)
        from tools.replay_hia_selfhost_cold import cold_compiler_observer
        flat_observer=cold_compiler_observer(cold_raw)
        binary,construction=_construct_writer(source,compiler,output/"construction",admitted,
                                               flat_observer=flat_observer)
        report["native_construction"]=construction
        request=output/"native-wheel.request"
        package_pin={k:inputs["package"][k] for k in ("bytes","sha256")}
        volumes=_request_file(package,package_pin,original,replacement,request)
        pending=output/(WHEEL_NAME+".pending")
        execution=_run_writer(binary,request,pending,output/"native-wheel.stderr")
        members=_verify_wheel(pending,inventory,original,replacement_pin,package_pin,volumes)
        _require(_checked_source(source)[2]==admitted,"selected source changed during native wheel construction")
        for role,path in (("package",package),("compiler",compiler),("cold",cold)):
            _require(pin(path)=={k:inputs[role][k] for k in ("bytes","sha256")},
                     role+" changed during native wheel construction")
        final=output/WHEEL_NAME
        os.replace(pending,final)
        report.update(passed=True,phase="completed",wheel_members=members,
                      wheel={"path":str(final),**pin(final)},
                      native_execution=execution,volumes=volumes,
                      native_zip_all_bytes=True,complete_release_members_preserved=True,
                      source_and_inputs_unchanged=True)
        _save(report_path,report)
        return final
    except BaseException:
        report.update(phase="failed",error=traceback.format_exc())
        _save(report_path,report)
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("source","package","compiler","cold","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("package-sha","compiler-sha","cold-sha"):
        parser.add_argument("--"+name,required=True)
    args=parser.parse_args()
    path=build(args.source.resolve(),args.package,args.package_sha,args.compiler,args.compiler_sha,
               args.cold,args.cold_sha,args.output)
    print(json.dumps({"wheel":str(path),**pin(path)}),flush=True)


if __name__=="__main__":
    main()
