"""Recheck actual Android PIE leaf bytes and optional runner observations."""
from pathlib import Path
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent),str(HERE.parents[1])]
import runner
from image import KEYS, require, digest
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_pair8 import request_for
from pair12_model import compare
from checker8 import prove_words
import z3

MASK = (1<<64)-1


def advance(x):
    x ^= x<<13 & MASK
    x ^= x>>7
    return x ^ (x<<17 & MASK)


def oracle():
    edges = [0,1,2,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff]
    words = [(a,b) for _ in range(4) for a in edges for b in edges]
    state = 0x41eedd8811223344
    for i in range(65536):
        x = advance(state)
        state = advance(x)
        words.append((x&0xffffffff,(state if i%16 else x)&0xffffffff))
    final = 0xcbf29ce484222325
    local = []
    for key in KEYS:
        r, reverse = bytes.fromhex(key)
        current = 0xcbf29ce484222325
        for a,b in words:
            flag = (a==b,a!=b,a<b,a<=b,a>b,a>=b)[r]
            value = a if flag != bool(reverse) else b
            current = (current^value)*0x100000001b3 & MASK
            final = (final^value)*0x100000001b3 & MASK
        local.append(f"{current:016x}")
    return {"selectors":len(KEYS),"calls":len(words)*len(KEYS),"checksum":f"{final:016x}","per_slot":local}


def verify(raw,abi):
    require(z3.get_version_string()=="4.15.4","need the pinned Z3")
    fixtures = runner.objects(abi)
    report = runner.check_pie(raw,fixtures,abi)
    width = runner.TARGETS[abi][2]
    subjects = {}
    changed = 0
    for key,binding in fixtures.items():
        core, name, desc = request_for(assemble_program(binding["source"]))
        require(desc.hex()==key and core.sha256==binding["core"] and name=="calculate","Core differs")
        offset = report["file_offsets"][key]
        body = raw[offset:offset+width]
        if abi == "arm64-v8a":
            require(compare(core,body) is None,"AArch64 result differs")
        else:
            prove_words(body,*desc)
        subjects[key] = {"core_sha256":core.sha256,"object_sha256":digest(binding["original"]),
                         "linked_text_sha256":digest(body),"different_output":"unsat"}
        for bit in range(width*8):
            altered = bytearray(raw)
            altered[offset+bit//8] ^= 1 << (bit%8)
            try:
                runner.check_pie(bytes(altered),fixtures,abi)
            except ValueError:
                changed += 1
            else:
                raise ValueError("altered PIE leaf accepted")
    return {"abi":abi,"elf":report,"matched":subjects,"changed_bit_refusals":changed,
            "solver":z3.get_version_string(),"scope":"linked leaf register results only",
            "device_execution_observed_by_checker":False,"deployment_authority":False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image",type=Path,required=True)
    p.add_argument("--abi",choices=tuple(runner.TARGETS),required=True)
    p.add_argument("--stdout",type=Path,help="optional exact captured runner output")
    args = p.parse_args()
    result = verify(args.image.read_bytes(),args.abi)
    expected = oracle()
    result["expected_stdout"] = expected
    if args.stdout:
        line = json.dumps(expected,separators=(",",":")).encode()
        require(args.stdout.read_bytes() in (line,line+b"\n",line+b"\r\n"),"incorrect runner output")
        result["supplied_stdout_matches"] = True
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
