"""Offline, standard-library review of every fixed byte frame and child output digest.

The frames subcommand alone needs the frozen Hepta checkout. Neither mode
loads native images or calls the interpreter, linker, or emulator.
"""
from argparse import ArgumentParser
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import zlib

HERE = Path(__file__).resolve().parent


def check(test,why):
    if not test:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def wire(doc):
    return (json.dumps(doc,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def unique(pairs):
    result = dict(pairs)
    check(len(result)==len(pairs),"duplicate JSON field")
    return result


def read(path):
    check(path.is_file() and not path.is_symlink() and path.stat().st_size<=2**21,"invalid retained file")
    return json.loads(path.read_bytes(),object_pairs_hook=unique)


def frames(root):
    sys.path[:0] = [str(HERE),str(root),str(HERE.parent/"scalar-general")]
    from run import TRUSTED,checkout
    os.environ.update({"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1",
                       "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    checkout(root)
    for path,pin in TRUSTED.items():
        check(digest((HERE/path).read_bytes())==pin,"fixture pin")
    import fixtures
    first = read(HERE.parent/"scalar-general/campaign.json")
    second = read(HERE.parent/"scalar-fallback/fallback.json")
    retained = read(HERE.parent/"explicit-native-plan/campaign.json")
    rows = fixtures.standard(first,second,retained)+fixtures.exercises(first)
    records = []
    for row in rows:
        data = row["frame"][:-1] if row["trim"]==0 else row["frame"]
        records.append({"category":row["category"],"name":row["name"],
                        "frame_zlib_base64":base64.b64encode(zlib.compress(data,9)).decode()})
    checkout(root)
    return {"schema":"hia.external.plan-loop.frames.v1","frames":records}


def verify():
    native = read(HERE/"controlled.json")
    simulated = read(HERE/"simulation.json")
    formal = read(HERE/"obligations.json")
    data = read(HERE/"frames.json")["frames"]
    controller = native["controller"]
    tools = native["toolchain"]
    check(native["controlled_official_child"] and not native["generated_target_invoked"] and
          not native["whole_loop_smt_proved"] and not native["runtime_authority"]
          and not native["release_qualified"] and not simulated["controlled_official_child"],"scope drift")
    for fn,pin in tools["scripts"].items():
        check(digest((HERE/fn).read_bytes())==pin,"tool changed")
    check(digest((HERE/"plan_loop.hepta").read_bytes())==controller["source_sha256"]==formal["source_sha256"]
          and controller["core_sha256"]==formal["core_sha256"] and
          digest((HERE/"obligations.py").read_bytes())==formal["checker_sha256"],"controller changed")
    check(len(formal["checks"])==50 and
          [c["result"] for c in formal["checks"]]==["sat","unsat"]*24+["sat","sat"],"obligation outcomes")
    check(len(data)==len(native["records"])==native["summary"]["controlled_calls"]==143,"case extent")
    accepted,refused = 0,0
    transcripts = sha256()
    for r,row in zip(data,native["records"],strict=True):
        check((row["category"],row["name"])==(r["category"],r["name"]),"case mismatched")
        expected = row.pop("controlled_child")
        decomp = zlib.decompressobj()
        source = decomp.decompress(base64.b64decode(r["frame_zlib_base64"],validate=True),4161)
        first,work,out = row["input_lengths"]
        check(decomp.eof and not decomp.unused_data and len(source)==first and first in (4159,4160)
              and work in (4799,4800) and out in (655,656) and digest(source)==row["frame_sha256"],"frame")
        status = row["core_status"]
        shortened = (first,work,out)!=(4160,4800,656)
        check((status==1)==shortened and row["vm_emulation_equal"] and row["vm_steps"]<=native["vm_step_limit"],
              "VM record")
        scratch = (b"\xcc" if shortened else b"\x00")*work
        output = b"\xa5"*out
        if status==0:
            accepted += 1
            body = bytes.fromhex(row["text_hex"])
            check(1<=len(body)==row["text_bytes"]<=644 and digest(body)==row["text_sha256"]
                  and not row["output_unchanged"],"body")
            output = len(body).to_bytes(8,"little")+body+output[8+len(body):]
        else:
            refused += 1
            check(row["output_unchanged"] and "text_hex" not in row and "object_hex" not in row,"published failure")
        check(digest(output)==row["output_sha256"] and digest(scratch)==row["scratch_sha256"],"buffer digest")
        report = {"schema":"hepta.hia.byte-observation.v1","complete":True,
                  "artifact_sha256":controller["artifact_sha256"],"core_sha256":controller["core_sha256"],
                  "runner_sha256":tools["runner_sha256"],"function":"plan_loop","abi_status":0,"core_status":status,
                  "arguments":[base64.b64encode(x).decode() for x in (source,scratch,output)]}
        stdout = (json.dumps(report,sort_keys=True,separators=(",",":"))+"\n").encode()
        check(expected["stdout_sha256"]==digest(stdout) and expected["stderr_sha256"]==digest(b"")
              and all(report[k]==expected[k] for k in ("artifact_sha256","core_sha256","runner_sha256",
                                                       "abi_status","core_status"))
              and expected["status"]=="returned" and expected["returncode"]==0 and expected["execution_started"]
              and expected["termination_confirmed"] and expected["leader_termination_confirmed"]
              and expected["runner_source_unchanged"],"controlled transcript mismatch")
        transcripts.update(bytes.fromhex(digest(stdout)))
    native["summary"]["controlled_calls"] = 0
    native["controlled_official_child"] = False
    check(native==simulated and accepted==98 and refused==45,"different campaigns")
    return {"schema":"hia.external.plan-loop.reconciled.v1","accepted":accepted,"refused":refused,
            "reconstructed_stdout_digests":len(data),"ordered_digest_chain_sha256":transcripts.hexdigest(),
            "reports":{k:digest((HERE/k).read_bytes()) for k in ("frames.json","simulation.json",
                       "controlled.json","obligations.json")},"checker_sha256":digest(Path(__file__).read_bytes()),
            "reexecuted":False,"authenticated_remote_receipt":False}


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild-frames",type=Path)
    args = parser.parse_args()
    check(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and not any(
        key.startswith(("HIA_","HEPTA_")) for key in os.environ),"require -I -B without selectors")
    sys.stdout.buffer.write(wire(frames(args.rebuild_frames.resolve(strict=True)) if args.rebuild_frames else verify()))
