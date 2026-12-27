"""Local proof worker for three frozen sources and two exact object layouts."""
import argparse
from base64 import b64decode, b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import struct
import sys
import cvc5
from cvc5 import Kind as K
import z3

HERE = Path(__file__).resolve().parent
HEAD = "9628db1b819d5b7c1d2ea5fdb2836c347795802a"
TREE = "3ebe6be0cb2ca01acc51ec17948ee789435dc85d"
INVENTORY = "93c696233fdc50e50dbf1175f5b469d5bea9e2203e77cc5f1770144a4038b6cc"
HELPER = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"
FILES = [
    ("v1.hepta","91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"),
    ("v2.hepta","587efcca7b7daf1c11478128efd48d3f25da5542ed84c3527ea565b6f91cfb73"),
    ("counterexample.hepta","6fe6b3a776ff26e1e160cf80bdd5b574efad2ba8175da4daea514487fbf770f9"),
]


def sha(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def need(test):
    if not test:
        raise ValueError("frozen input or proof contract mismatch")


def guard(root):
    need(sys.flags.isolated and sys.dont_write_bytecode and __debug__)
    need(not any(k.startswith(("HEPTA_", "HIA_")) and v for k,v in os.environ.items()))
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ.update(PATH="/usr/bin:/bin",GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",
                      GIT_NO_REPLACE_OBJECTS="1", LC_ALL="C")
    sys.pycache_prefix = os.devnull
    helper = root/"tools/hia_core_source_identity.py"
    need(not helper.is_symlink() and sha(helper.read_bytes()) == HELPER)
    check = runpy.run_path(str(helper))["_source_state"]
    def verify():
        info = check()
        need((info["head"],info["tree"],info["status"]) == (HEAD,TREE,""))
        need(sha(wire(info["files"])) == INVENTORY)
    verify()
    sys.path.insert(0,str(root))
    return verify


def independent(text):
    """Tiny second decoder. Consume every supplied word, never a producer plan or Z3 expression."""
    need(len(text) == 164)
    words = struct.unpack("<41I", text)
    # STP x29,x30,[sp,#-16]! / MOV x29,sp / SUB sp,sp,#64
    need(words[:3] == (0xa9bf7bfd, 0x910003fd, 0xd10103ff))
    # MOV sp,x29 / LDP x29,x30,[sp],#16 / RET
    need(words[-3:] == (0x910003bf, 0xa8c17bfd, 0xd65f03c0))
    solver = cvc5.Solver()
    solver.setLogic("QF_BV")
    solver.setOption("tlimit-per","5000")
    solver.setOption("produce-models","true")
    args = [solver.mkConst(solver.mkBitVectorSort(64),name) for name in ("x","gain","bias","charge")]
    registers = dict(enumerate(args))
    fp_minus = {0xd10003b0 | (n<<10):n for n in range(8,65,8)}
    moves = {0xaa0003e9 | (n<<16):n for n in range(4)}
    loads = {0xf9400200:0, 0xf9400209:9, 0xf940020a:10}
    op = {0xab0a0129:K.BITVECTOR_ADD, 0xeb0a0129:K.BITVECTOR_SUB, 0x9b0a7d29:K.BITVECTOR_MULT}
    stack, slot = {}, None
    for word in words[3:-3]:
        if slot is not None:
            if word == 0xf9000209:
                stack[slot] = registers[9]
            else:
                need(word in loads and slot in stack)
                registers[loads[word]] = stack[slot]
            slot = None
        elif word in fp_minus:
            slot = fp_minus[word]
        elif word in moves:
            registers[9] = registers[moves[word]]
        else:
            need(word in op)
            registers[9] = solver.mkTerm(op[word],registers[9],registers[10])
    need(slot is None)
    x,gain,bias,charge = args
    mul = solver.mkTerm(K.BITVECTOR_MULT,x,gain)
    spec = solver.mkTerm(K.BITVECTOR_SUB,solver.mkTerm(K.BITVECTOR_ADD,mul,bias),charge)
    different = solver.mkTerm(K.DISTINCT,registers[0],spec)
    result = str(solver.checkSatAssuming(different))
    need(result in ("sat","unsat"))
    record = dict(result=result, equation=str(different), text_sha256=sha(text))
    if result == "sat":
        # Recheck a fixed small counterexample as well as solver-selected assignments.
        fixed = [0,0,0,1]
        eqs = [solver.mkTerm(K.EQUAL,arg,solver.mkBitVector(64,value))
               for arg,value in zip(args,fixed)]
        need(str(solver.checkSatAssuming(different,*eqs)) == "sat")
        value = lambda term: int(solver.getValue(term).getBitVectorValue(10))
        record["counterexample"] = dict(arguments=fixed,expected=str(value(spec)),actual=str(value(registers[0])))
        need(value(spec) == 2**64-1 and value(registers[0]) == 1)
    return record


def check_object(validator,core,obj,target,text):
    report = validator.validate_arm64_scalar_object(core,obj,target=target)
    need(report["status"] in ("smt_validated_not_executed","refuted"))
    need(report["ok"] is (report["status"] == "smt_validated_not_executed"))
    need(report["input_sha256"] == report["core_sha256"] == sha(core))
    need(report["object_sha256"] == report["object_binding"]["object_sha256"] == sha(obj))
    need(report["object_binding"]["text_sha256"] == sha(text))
    need(report["machine"]["full_text_consumed"] and report["solver_before"] == report["solver_after"])
    need(report["checker_before"] == report["checker_after"])
    queries = report["obligations"]
    need(len(queries) == 5 and all(sha(q["smt2"].encode()) == q["smt2_sha256"] for q in queries))
    record = dict(status=report["status"],core_sha256=sha(core),object_sha256=sha(obj),text_sha256=sha(text),
                  outcomes={q["name"]:q["result"] for q in queries},
                  query_bundle_sha256=sha(wire([q["smt2_sha256"] for q in queries])))
    if not report["ok"]:
        witness = queries[-1]["witness"]
        record["counterexample"] = dict(arguments=[witness["x"+str(i)] for i in range(4)],
                                        expected=str(witness["expected_x0"]),actual=str(witness["actual_x0"]))
    return record, report["checker_before"]["sha256"]


def main(root,prepare):
    verify = guard(root)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_core_api import verify_core
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
    from hepta.hia_arm64_object_format import bind_supplied_arm64_scalar_object as bind
    from hepta.hia_arm64_object_format import Arm64ObjectUnsupported
    from hepta import hia_arm64_object_validation as validator
    from tools.build_hia_portable_scalar import _apple_phone, IOS, IOS_SIM, ANDROID
    from tests.test_hia_release_install import bundle, reference_unpack

    supplied = None if prepare else json.loads(sys.stdin.buffer.read(32769))
    results = {t:{} for t in (ANDROID,IOS)}
    if not prepare:
        need(set(supplied) == set(results) and all(set(v) == {"1","2","3"} for v in supplied.values()))
    control, checker = [], set()
    texts = []
    for version,(name,pin) in enumerate(FILES,1):
        source = (HERE/name).read_bytes()
        need(sha(source) == pin)
        core = assemble_program(source)
        canonical = core.canonical_bytes
        need(verify_core(core.as_dict()).canonical_bytes == canonical)
        if version == 1:
            baseline = canonical
        android = emit_android_arm64_scalar_object(core)
        mac = emit_macos_arm64_scalar_object(core)
        need(android.core_sha256 == mac.core_sha256 == sha(canonical))
        need(android.text_bytes == mac.text_bytes and android.exports == mac.exports == ("weighted",))
        texts.append(android.text_bytes)
        phone = _apple_phone(mac.text_bytes,"weighted",mac.object_bytes,target=IOS)
        sim = _apple_phone(mac.text_bytes,"weighted",mac.object_bytes,target=IOS_SIM)
        need(bind(sim,"weighted",IOS_SIM).text == mac.text_bytes)
        try:
            bind(sim,"weighted",IOS)
        except Arm64ObjectUnsupported:
            control.append(version)
        for target,obj in ((ANDROID,android.object_bytes),(IOS,phone)):
            release = wire(dict(schema="weighted-upgrade.v1",hepta=HEAD,target=target,version=version,
                                source_sha256=sha(source),core_sha256=sha(canonical),execute=False))
            files = {"source.hepta":source, "program.core.hepta":canonical,
                     target+".o":obj, "release.json":release}
            expected = bundle([(k,0o400,v) for k,v in sorted(files.items())])
            if prepare:
                results[target][str(version)] = b64encode(expected).decode()
                continue
            packet = b64decode(supplied[target][str(version)],validate=True)
            need(packet == expected)
            parsed = reference_unpack(packet)
            need(parsed == {k.encode():(0o400,v) for k,v in files.items()})
            actual = parsed[(target+".o").encode()][1]
            text = bind(actual,"weighted",target).text
            need(text == android.text_bytes)
            own,identity = check_object(validator,parsed[b"program.core.hepta"][1],actual,target,text)
            reference,second = check_object(validator,baseline,actual,target,text)
            checker.update((identity,second))
            results[target][str(version)] = dict(package_sha256=sha(packet),text_sha256=sha(text),
                object_bytes=len(actual),text_bytes=len(text),frame_bytes=android.frame_bytes,
                own=own, reference=reference, independent_cvc5=independent(text))
    verify()
    need(control == [1,2,3])
    if prepare:
        return results
    need(len(checker) == 1 and len(set(texts)) == 3)
    changed = [i for i in range(0,len(texts[0]),4) if texts[0][i:i+4] != texts[1][i:i+4]]
    return dict(hepta=HEAD, tree=TREE,inventory_sha256=INVENTORY,checker_sha256=checker.pop(),
                z3=z3.get_version_string(), cvc5=cvc5.__version__,
                simulator_refused_as_device=control, changed_v1_v2_word_offsets=changed,
                results=results, payload_executed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkout",required=True,type=Path)
    parser.add_argument("--prepare",action="store_true")
    args = parser.parse_args()
    sys.stdout.buffer.write(wire(main(args.checkout.resolve(),args.prepare)))
