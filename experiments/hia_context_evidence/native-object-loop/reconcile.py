"""Offline replay of retained ELF records and child output digests. Standard library only."""
from argparse import ArgumentParser
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from corpus import PINS,INPUT,WORK,OUT,bundle,cases,digest,frozen,read,require,unique,unpack
from elf_check import inspect_elf
from run import CHECKOUT,CORE,SOURCE,SHARED,OBJECT,RUNNER,STEP_LIMIT


def negative_controls(data,symbol,code):
    """Single-field parser controls on temporary byte arrays, never linked or executed."""
    table = int.from_bytes(data[40:48],"little")
    def offset(i):
        begin = table+i*64+24
        return int.from_bytes(data[begin:begin+8],"little")
    refused = []
    for name,pos in (("elf_type",16),("machine",18),("section_table",40),("section_count",60),
                     ("null_section",table),("text_flags",table+64+8),("text_byte",offset(1)),
                     ("relocations",table+128+32),("symbol_info",offset(3)+48+4),
                     ("symbol_size",offset(3)+48+16),("symbol_name",offset(4)+1),
                     ("section_label",offset(5)+1),("stack_flags",table+384+8)):
        changed = bytearray(data)
        changed[pos] ^= 1
        try:
            inspect_elf(bytes(changed),symbol,code)
        except ValueError:
            refused.append(name)
        else:
            raise ValueError("accepted changed "+name)
    return refused


def verify(report):
    c,t = report["controller"],report["toolchain"]
    require(report["schema"]=="hia.external.object-loop.v1" and report["checkout"]==CHECKOUT
            and report["inputs"]==PINS and report["retained_plan_functions"]==27
            and report["controlled_official_child"] is True and report["vm_step_limit"]==STEP_LIMIT
            and all(report[k] is False for k in ("default_enabled","runtime_authority",
                "generated_target_invoked","release_qualified","whole_loop_smt_proved")),"scope")
    require(digest(read(HERE/"object_loop.hepta"))==c["source_sha256"]==SOURCE
            and (c["core_sha256"],c["object_sha256"],c["artifact_sha256"])==(CORE,OBJECT,SHARED)
            and c["foreign_buffer_exports"]==[["object_loop",WORK]] and t["runner_sha256"]==RUNNER
            and c["machine_text_sha256"]=="8a448a42f8a9214e7c428fb2af0f240a3b7da7297f4a319c4e46fe5763dbfbe7"
            and report["emulator"]["text_sha256"]=="756df013c484ab204a0676f623da2ebb13f902e9eb09b08761a650505453e744",
            "controller")
    require(t["scripts"]=={f:digest(read(HERE/f)) for f in
                       ("run.py","simulate.py","elf_check.py","corpus.py")},"scripts")
    formal = read(HERE/"obligations.json")
    claims = json.loads(formal,object_pairs_hook=unique)
    require(claims["source_sha256"]==SOURCE and claims["core_sha256"]==CORE
            and claims["checkout"]==CHECKOUT and claims["checker_sha256"]==digest(read(HERE/"obligations.py"))
            and claims["whole_controller_proved"] is False and claims["machine_code_executed"] is False
            and [c["result"] for c in claims["checks"]]==["sat","unsat"]*14+["sat","sat"],"proof record")
    rows,items = report["records"],cases(frozen())
    successes,old,pairs,rejected = 0,0,0,0
    child_chain,object_chain = sha256(),sha256()
    controls,peak,maximum = [],0,0
    for r,case in zip(rows,items,strict=True):
        source,work,out = case["inputs"]
        lengths = list(map(len,case["inputs"]))
        status = case["code"]
        steps = r["vm_steps"]
        require(type(steps) is int and 0<steps<=STEP_LIMIT,"VM step bound")
        peak = max(peak,steps)
        if lengths==[INPUT,WORK,OUT]:
            work = bytes(WORK)
        else:
            require(status==1,"invalid extent")
        child = r.pop("controlled_child")
        expected = dict(category=case["category"],name=case["name"],frame_sha256=digest(source),
                        input_lengths=lengths,vm_steps=steps,core_status=status,vm_emulation_equal=True,
                        scratch_sha256=digest(work),output_unchanged=bool(status))
        if status==0:
            successes += 1
            obj = unpack(r["object_zlib_base64"],1424)
            symbol = case["symbol"]
            require(source[4160:4168]==len(symbol).to_bytes(8,"little") and
                    source[4168:]==symbol.ljust(128,b"\0"),"symbol framing")
            body = inspect_elf(obj,symbol,case["body"])
            if "object_sha256" in case:
                require(digest(obj)==case["object_sha256"],"previous object")
                old += 1
            if "reference" in case:
                require(obj==case["reference"],"frozen object")
                pairs += 1
            if case["category"]=="original" and case["name"]=="weighted":
                controls = negative_controls(obj,symbol,body)
            maximum = max(maximum,len(obj))
            out = len(obj).to_bytes(8,"little")+obj+out[8+len(obj):]
            object_chain.update(bytes.fromhex(digest(obj)))
            expected.update(symbol=symbol.decode("ascii"),text_bytes=len(body),text_sha256=digest(body),
                            object_bytes=len(obj),object_sha256=digest(obj),
                            object_zlib_base64=r["object_zlib_base64"])
        else:
            rejected += 1
        expected["output_sha256"] = digest(out)
        require(expected==r,"retained row")
        data = {"schema":"hepta.hia.byte-observation.v1","complete":True,"artifact_sha256":SHARED,
                "core_sha256":CORE,"runner_sha256":RUNNER,"function":"object_loop","abi_status":0,
                "core_status":status,"arguments":[base64.b64encode(b).decode() for b in (source,work,out)]}
        raw = (json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
        expected_child = dict(status="returned",stdout_sha256=digest(raw),stderr_sha256=digest(b""),
             termination_confirmed=True,returncode=0,execution_started=True,leader_termination_confirmed=True,
             runner_sha256=RUNNER,runner_source_unchanged=True,artifact_sha256=SHARED,core_sha256=CORE,
             abi_status=0,core_status=status)
        require(expected_child==child,"child transcript")
        child_chain.update(bytes.fromhex(digest(raw)))
    require((len(rows),successes,rejected,old,pairs,maximum,len(controls))==(180,110,70,98,96,1424,13),
            "expected corpus")
    require(report["summary"]==dict(cases=len(rows),categories=dict(Counter(r["category"] for r in rows)),
          controlled_calls=len(rows),exact_original_objects=pairs,prior_object_digests=old,
          maximum_object_bytes=maximum,reference_writer_matches=successes,refused_output_unchanged=rejected,
          vm_peak_steps=peak),"summary")
    report["summary"]["controlled_calls"] = 0
    report["controlled_official_child"] = False
    audit = {"schema":"hia.external.object-loop.reconciled.v1","accepted":successes,"refused":rejected,
             "original_objects_byte_equal":pairs,"previous_digests":old,"child_digests_reconstructed":len(rows),
             "object_digest_chain_sha256":object_chain.hexdigest(),"stdout_digest_chain_sha256":child_chain.hexdigest(),
             "offline_parser_negative_controls":controls,"simulation_projection_sha256":digest(bundle(report)),
             "local_proof_report_sha256":digest(formal),"checker_sha256":digest(read(Path(__file__))),"authenticated_receipt":False,"reexecuted":False}
    return audit,report


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--simulation-projection",action="store_true")
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    source = read(HERE/"controlled.json")
    audit,simulation = verify(json.loads(source,object_pairs_hook=unique))
    audit["controlled_sha256"] = digest(source)
    sys.stdout.buffer.write(bundle(simulation if args.simulation_projection else audit))
