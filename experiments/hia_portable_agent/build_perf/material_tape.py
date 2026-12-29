"""Pin the existing typed sources and make one explicit, local HIA substitution."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_tape import SOURCES, sha, check, inspect, functions

TRACE = "2b4363126129dd748ea311d08afae72c94fc772bae3a8e1f56f8f73a03ce8071"
VERIFIER = "42d54f956c77588389b48b0d4ab0480e9023f02f8a8ed780033002105eab2872"
TRANSFORM = "e6452384941c0aef561e9baa3fa735bef2c4d05c8484755e9ea530dcf1eb2a59"
AUDIT = "dd770c80ec55fdb40276882c22fd3d89967fed5cb65902c23d7ee6765e44f6e7"
REPEAT = "75cafe5efb78dd411b09ec52d17e872ba565bc15c82713097d41667755918638"


def resource(name, digest):
    raw = (HERE/name).read_bytes()
    check(sha(raw) == digest, "pinned "+name)
    return raw


def project(role, source, audit=False):
    record = json.loads(resource("tape-trace.json", TRACE))
    resource("inspect_tape.py", VERIFIER)
    check(sha(source)==SOURCES[role] and record["sources"]==SOURCES and
          record["common"]==inspect(source, role), "matching data flow and pinned source")
    original = functions(source)["r0"].encode()
    check(source.count(original)==1 and b"fn agent_" not in source, "existing renderer")
    handoff = b'v45:u32 = call(v34,v36,v35) {"function":"qmodulef0_f7"}'
    check(original.count(handoff)==1, "one parser site in r0")
    routed = b"agent_compare_tape" if audit else b"agent_resume"
    new = original.replace(handoff, handoff.replace(b"qmodulef0_f7", routed))
    extra = resource("tape.hia.inc", TRANSFORM)
    if audit:
        # Always require the optimized branch in this qualification-only build.
        fallback = b'  status:u32 = call(original,destination,workspace) {"function":"qmodulef0_f7"}'
        check(extra.count(fallback)==1, "fallback identity")
        extra = extra.replace(fallback,b'  status:u32 = const() {"value":4294967293}')
        new = new.replace(b"effects(read,write,trap)",b"effects(alloc,read,write,trap)",1)
        ref = resource("repeat.hia.inc", REPEAT)
        extra += resource("tape_check.hia.inc", AUDIT)+ref[ref.index(b"fn agent_verify("):]
    result = source.replace(original,new)+extra
    before, after = functions(source), functions(result)
    check({f for f in before if after[f]!=before[f]}=={"r0"}, "other functions unchanged")
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("role",choices=SOURCES)
    cli.add_argument("source",type=Path)
    cli.add_argument("target",type=Path)
    cli.add_argument("--audit",action="store_true")
    opts=cli.parse_args()
    raw=project(opts.role,opts.source.read_bytes(),opts.audit)
    with opts.target.open("xb") as stream:
        stream.write(raw)
    print(sha(raw),opts.target)


if __name__=="__main__":
    main()
