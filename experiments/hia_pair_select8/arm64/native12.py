"""Emit AArch64 selectors with an x86-64 encoder freshly compiled by cold B3."""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path
import platform
import struct
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

import unicorn
import z3
import cold_native as cold
from emulate12 import Leaf
from pair12_model import MASK, compare, decode, require
from hepta.hia_arm64_object_format import bind_arm64_scalar_object, bind_ios_arm64_scalar_object
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_machine_aarch64_macho import write_macho_object
from tools.qualify_hia_pair8_matrix import digest, vm

FIXTURES = Path(cold.__file__).resolve().parent / "arm64"
MATRIX_SHA = "7ef4889ca1ed01ae199d315d72553d1930951ad9a60e9a8aedb461e713d24762"
SOURCE_SHA = "1ece6fbf019d845a5df05b7c66996daba396a4e025def177dff57d3673ea51eb"
REFERENCE_SHA = "237cc4c2539bfe7b6fef859e0ca2bffbaa466dce91856190cfed2ea1ba0bec79"
ELF_SHA = "f431548978ceb7e83943066408110f9f554e4b61c1fd048dd86c8759e3e21b87"
SOURCE = "experiments/hia_pair_select8/arm64/pair_select12.hepta"
REFERENCE = "experiments/hia_pair_select8/arm64/reference.json"
TARGETS = {"arm64-apple-ios16": "ios", "arm64-apple-macos13": "macos", "aarch64-linux-android": "android"}
REQUESTS = tuple(bytes(row) for row in product(range(6), range(2)))
KEYS = {request.hex() for request in REQUESTS}
PROBES = ((0, 0), (1, 0), (0, 1), (0xffffffff00000001, 1), (MASK, 1 << 63), (1 << 63, MASK))


def _fixtures():
    # The ARM input is an experiment outside the compiler's cold source contract.
    # Its exact prior matrix independently identifies the HIA and checker sources.
    matrix = cold._read(FIXTURES / "matrix-195.json", cold.LIMIT)
    cold._pin(matrix.raw, MATRIX_SHA, 52686, "pair12 matrix")
    prior = cold._decode(matrix.raw)
    require(prior["schema"] == "hia.experiment.pair12.v1" and prior["status"] == "PASS"
            and prior["encoder_source"] == prior["source_files"][SOURCE] == SOURCE_SHA
            and prior["a64_reference"] == prior["source_files"][REFERENCE] == REFERENCE_SHA
            and prior["x64_inputs"] == cold.PINS and set(prior["subjects"]) == KEYS
            and prior["unicorn"] == unicorn.__version__ == "2.1.4"
            and z3.get_version_string() == "4.15.4", "unexpected cross-check identity")
    files = {key: cold._read(cold.ROOT / key, cold.LIMIT) for key in prior["source_files"]}
    require({k: digest(v.raw) for k, v in files.items()} == prior["source_files"], "matrix source drift")
    source = files[SOURCE].raw
    require(digest(cold.assemble_program(source).canonical_bytes) == prior["encoder_core"],
            "encoder source to Core mismatch")
    reference = cold._decode(files[REFERENCE].raw)
    require(set(reference) == {f"{cold.RELATIONS[r]}:{d}" for r, d in REQUESTS}, "reference inventory differs")
    return prior, source, reference, [matrix, *files.values(), cold._read(Path(__file__), cold.LIMIT)]


def _image(child, source):
    raw = child.stdout
    start = 24 + len(source)
    require(child.returncode == 0 and child.stderr == b"" and len(raw) == start + 2 * cold.LIMIT
            and raw[:8] == b"HIAOBR02" and raw[24:start] == source, "observer frame differs")
    size, = struct.unpack_from("<Q", raw, 8)
    require(size == 2475 and raw[start + size:start + cold.LIMIT] == b"\xa5" * (cold.LIMIT - size),
            "encoder extent differs")
    image = raw[start:start + size]
    cold._pin(image, ELF_SHA, 2475, "AArch64 encoder ELF")
    cold.inspect_executable(image)
    return image


def _build(work, compiler, observer, source, fill):
    cold._pin(compiler, cold.COMPILER_SHA, 628108, "B3")
    cold._pin(observer, cold.OBSERVER_SHA, 1107, "observer")
    cold._pin(source, SOURCE_SHA, 3271, "AArch64 encoder source")
    require(type(fill) is int and fill in (0, 90), "invalid compiler workspace fill")
    wire = cold.frame(compiler, source, cold.LIMIT, cold.LIMIT, fill)
    return _image(cold.execute(observer, wire, cwd=work, _sealed_stdin=True), source)


def _request(base, request, previous):
    relation, reverse = request
    op = cold.RELATIONS[relation]
    source = base.replace(b"compare.lt", b"compare." + op.encode())
    if reverse:
        source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
    checked, name, derived = cold.request_for(cold.assemble_program(source))
    require(name == "calculate" and derived == request and previous["relation"] == op
            and previous["reverse"] is bool(reverse) and previous["source_sha256"] == digest(source)
            and previous["core_sha256"] == checked.sha256 and previous["input_sha256"] == checked.input_sha256,
            "different source or descriptor")
    return checked, derived


def _emit(work, image, request, reference, prior):
    cold._pin(image, ELF_SHA, 2475, "AArch64 encoder ELF")
    require(type(request) is bytes and (request in cold.INVALID or request in REQUESTS), "unlisted request")
    child = cold.execute(image, request, cwd=work)
    if request in cold.INVALID:
        require(child.returncode == 2 and child.stdout == child.stderr == b"", "malformed input accepted")
        return None
    relation, reverse = request
    literal = reference[f"{cold.RELATIONS[relation]}:{reverse}"]
    code = child.stdout
    require(child.returncode == 0 and child.stderr == b"" and code.hex() == literal
            == prior["subjects"][request.hex()]["a64_text"], "AArch64 encoding differs")
    decode(code)
    return code


def _objects(code, previous):
    require(set(previous) == set(TARGETS), "different target inventory")
    objects = {}
    for target, platform_name in TARGETS.items():
        symbols = [{"name": "calculate", "offset": 0, "size": 12, "global": True}]
        obj = (write_elf_object(code, symbols, []) if platform_name == "android"
               else write_macho_object(code, symbols, [], platform=platform_name))
        bound = (bind_ios_arm64_scalar_object(obj, "calculate") if platform_name == "ios"
                 else bind_arm64_scalar_object(obj, "calculate", target))
        require(bound.text == code and bound.binding["text_sha256"] == digest(code)
                and bound.binding["object_sha256"] == digest(obj) == previous[target]["object"],
                "object disagrees with matrix")
        objects[target] = digest(obj)
    return objects


def _matrix(prior, cores, codes):
    leaves = {k: Leaf(code) for k, code in codes.items()}
    for key in sorted(KEYS):
        for a, b in PROBES:
            require(vm(cores[key], (a & MASK, b & MASK)) == leaves[key].run(a, b), "direct probe differs")
    classifications, seen, witnesses = [], set(), 0
    for cell in prior["matrix"]:
        source, candidate = cell["core"], cell["arm"]
        require((source, candidate) not in seen and source in KEYS and candidate in KEYS,
                "invalid or duplicate matrix cell")
        seen.add((source, candidate))
        fresh = compare(cores[source], codes[candidate])
        answer = "unsat" if fresh is None else "sat"
        require(answer == cell["different_output"], "result model disagrees with prior matrix")
        classifications.append([source, candidate, answer])
        if fresh is None:
            continue
        for words in (tuple(cell["abi"]), fresh):
            args = tuple(reg & MASK for reg in words)
            first = vm(cores[source], args)
            second = vm(cores[candidate], args)
            require(first != second == leaves[candidate].run(*words), "counterexample failed")
            if words == tuple(cell["abi"]):
                require(first == cell["source_result"] and second == cell["arm_result"],
                        "recorded witness results differ")
        witnesses += 1
    require(seen == set(product(KEYS, repeat=2)) and witnesses == 104, "incomplete matrix")
    return {"different_sat": witnesses, "different_unsat": len(seen) - witnesses,
            "classification_sha256": cold._json_sha(sorted(classifications)),
            "stored_witness_replays": witnesses, "fresh_witness_replays": witnesses,
            "direct_probes": len(KEYS) * len(PROBES)}


def run(path, expected):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    cold._standalone()
    sources, inputs, compiler, observer, files = cold._capture(path, expected)
    prior, source, reference, captures = _fixtures()
    require(inputs[-1].path == Path(cold.__file__).absolute()
            and sources.get(SOURCE, SOURCE_SHA) == SOURCE_SHA, "cold helper or source identity differs")
    cores, codes, rows = {}, {}, {}
    with TemporaryDirectory(prefix="hia-cold-pair12-") as temp:
        work = Path(temp)
        image = _build(work, compiler, observer, source, 0)
        require(image == _build(work, compiler, observer, source, 90), "encoder workspace dependence")
        for bad in cold.INVALID:
            _emit(work, image, bad, reference, prior)
        for request in REQUESTS:
            key = request.hex()
            previous = prior["subjects"][key]
            core, derived = _request(files[cold.BASE], request, previous["x64"])
            code = _emit(work, image, derived, reference, prior)
            cores[key], codes[key] = core, code
            rows[key] = {"core_sha256": core.sha256, "text": code.hex(),
                         "assembly_sha256": previous["x64"]["source_sha256"],
                         "objects": _objects(code, previous["arm_targets"])}
    require(len(set(codes.values())) == 12, "incomplete AArch64 code inventory")
    count = sum(len(row["objects"]) for row in rows.values())
    require(count == prior["a64_objects"] == 36, "incomplete object inventory")
    matrix = _matrix(prior, cores, codes)
    cold._standalone()
    require(cold.current_sources() == sources
            and all(cold._read(item.path, len(item.raw)) == item for item in inputs + captures),
            "stale cold or experimental inputs")
    return {"schema": "hia.experiment.pair12.cold-native.v1", "status": "PASS",
            "cold_sha256": expected, "nested_sha256": digest(inputs[1].raw),
            "cold_profile": cold._decode(inputs[0].raw)["profile"],
            "source_manifest_sha256": cold._json_sha(sources), "cold_helper_sha256": digest(inputs[-1].raw),
            "script_sha256": digest(captures[-1].raw), "encoder_in_cold_manifest": SOURCE in sources,
            "compiler_sha256": cold.COMPILER_SHA, "observer_sha256": cold.OBSERVER_SHA,
            "host": "Linux x86-64", "frontend": "hosted v2/v9", "encoder_source_profile": "v1/v8 selfhost_exec",
            "encoder_source_sha256": SOURCE_SHA, "encoder_elf_sha256": ELF_SHA, "encoder_elf_bytes": len(image),
            "compiler_workspace_fills": [0, 90], "sealed_encoder_execs": len(rows) + len(cold.INVALID),
            "refused": [bad.hex() for bad in cold.INVALID], "prior_matrix_sha256": MATRIX_SHA,
            "reference_sha256": REFERENCE_SHA, "solver": z3.get_version_string(), "unicorn": unicorn.__version__,
            "subjects": rows, "matrix": matrix, "object_writer": "hosted", "objects_rebuilt": count,
            "encoder_core_vm_used": False, "source_core_vm_used": True, "libraries_relinked": 0,
            "hardware_target_executions": 0, "deployment_authority": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.cold, args.cold_sha256), sort_keys=True, indent=2))
