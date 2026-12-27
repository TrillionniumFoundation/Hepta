"""Recheck the complete overlapping projections with a fixed M3 Core image."""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import os
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import overlap as ov
import test_overlap as edits

IDENTITY = {
  "compiler_sha256": "6ac61d899c14b2ea024cca11e47c7b65579c48518ecd6067071b395bd84bf555",
  "host": "linux-x86_64-lp64",
  "image_sha256": "f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea",
  "manifest_sha256": "7f466344ad04c3cfd0d226c637d1ab3f6cac583bf76b4874dc4746fc1d54e66b",
  "schema": "hepta.hia.core-admission-native.v1",
  "source_sha256": "24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3"
}


def cases(raw, pages):
    yield "whole",raw,"E_HIA_LIMIT"
    for i,w in enumerate(pages):
        yield "accepted-"+str(i),w,"PASS"
    p = json.loads(pages[0])
    edits.call(edits.function(p, ov.ENTRY), "approve_stage")["args"].pop()
    yield "arity",ov.wire(p),"E_HIA_CALL"
    p = json.loads(pages[1])
    edits.function(p, "B_4")["effects"].remove("write")
    yield "effect",ov.wire(p),"E_HIA_EFFECT"
    p = json.loads(pages[1])
    operands = edits.call(edits.function(p, "B_182"), "B_182")["args"]
    operands[1] = operands[0]
    yield "exclusive",ov.wire(p),"E_HIA_LOAN"


def fallback(*args,**kwargs):
    raise AssertionError("host primitive or function verifier called")


def main(*,observed_pages=None):
    assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__
    parser=ov.options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("--manifest",type=Path,required=True)
    arg=parser.parse_args()
    root=arg.hepta.resolve(strict=True)
    core,policy=ov.policy(root)
    raw,old,compose,aliases=ov.fixtures(arg.fixtures.resolve(strict=True))
    expected_pages=ov.project(compose.snapshot(raw))
    pages=expected_pages if observed_pages is None else observed_pages
    assert type(pages) is tuple and all(type(p) is bytes for p in pages) and pages==expected_pages
    from hepta.hia_core_admission_native import (
        CoreAdmissionSelection,SELECTOR,installed_core_admission,ERROR_CODES)
    path=arg.manifest.resolve(strict=True)
    assert str(path)==str(arg.manifest) and path.is_file()
    owner=CoreAdmissionSelection(str(path),IDENTITY["manifest_sha256"])
    identity={k:v for k,v in owner.identity if not k.endswith("_path")}
    assert identity==IDENTITY and installed_core_admission(str(path)) is owner.admission
    entry=owner.admission._entry
    seen=[]

    def observe(data,n,state,slen,arena,alen):
        owner.check()
        snap=ctypes.string_at(data,n)
        rc=entry(data,n,state,slen,arena,alen)
        assert ctypes.string_at(data,n)==snap
        owner.check()
        seen.append([n,ov.digest(snap),rc])
        return rc

    def admit(payload):
        try:
            val=core.verify_program(payload)
        except core.HIAProgramRejected as exc:
            return exc.code
        assert val.canonical_bytes==payload and val.sha256==ov.digest(payload)
        return "PASS"

    records={}
    for tag,wire,expect in cases(raw,pages):
        reference=admit(wire)
        assert reference==expect
        seen.clear()
        with (patch.object(owner.admission,"_entry",observe),
              patch.dict(os.environ,{SELECTOR:str(path)}),
              patch.object(core,"_primitive_structure",fallback),
              patch.object(core,"_verify_function",fallback)):
            decision=admit(wire)
            screen=seen[:]
            seen.clear()
            rc=owner.admission.status(wire)
            assert seen==[[len(wire),ov.digest(wire),rc]]
            native=ERROR_CODES[rc] if rc else "PASS"
        records[tag]=dict(wire=ov.digest(wire),bytes=len(wire),reference=reference,
                          selected=decision,observed=screen,direct=native,status=rc)
    owner.check()
    assert ov.policy(root)[1]==policy
    print(json.dumps(dict(records=records,identity=identity,policy=policy,
                          target_execution=False,whole_program_issued=False),
                     sort_keys=True,indent=2))
    for tag,record in records.items():
        assert record["reference"]==record["selected"]==record["direct"],(tag,record)
        expected=[] if tag=="whole" else [[record["bytes"],record["wire"],record["status"]]]
        assert record["observed"]==expected,(tag,record)


if __name__=="__main__":
    main()
