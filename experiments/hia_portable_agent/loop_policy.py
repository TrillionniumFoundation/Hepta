"""Bind a frozen HIA loop suggestion to a verified business Core.

query and verify are read-only. Only build_selector and recommend invoke
fixed SHA-256-identified native tools. Neither executes an emitted loop.
"""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_loop as loop
import core_loop
from check_loop import need,pin,fixed

SOURCE="02fbbd88b8f710611ecd74f44503bea81a3201da163ade069a082842a15a57a9"
NORMALIZED="893ac26c71b7b49e87a0dbf853c5ca7af4c5ccffc0e9be9dc2821f26080957a4"
CORE="9ad7f6580c1d6f4096561bcb4ded5cab1c226636204a9b653e8616d511c71086"
SELECTOR="8ace53cd68e8332b7c677aa4cd80458c0888e7e5e74ee8daa375b810971c1aa3"
POLICY="7267413610a9b37b1d65fa82c3ab19c431939916057714f35904630e8e6ffbe0"
CHECKS="5cd0a2a9dec02fac02acc79048838c6e411f91d6ff76494b70e06e035093d57d"
TRAINING="12786a82cf99bc566980995537320b1c5f2fd0e33800e5006c35921d4f36824f"
TRACE="ba9d3787698585ee113af1f1e62c4829ec28285bada3c4f03649e29a20e81640"


def _wire(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


@lru_cache(maxsize=1)
def _evidence():
    # Cache immutable validated bytes and a set of permitted answers.
    # Never cache a caller-owned dictionary or unverified response.
    frozen=json.loads(fixed(HERE/"strategy.json",POLICY,1<<20))
    checked=json.loads(fixed(HERE/"check-loop.json",CHECKS,1<<20))
    rows=checked["records"]
    packed=_wire(rows)
    choices=frozenset(_wire(item) for item in frozen["selected"])
    need(frozen["schema"]=="hepta.hia.x86-loop-context.v1" and
         frozen["training_run"]==TRAINING and len(frozen["policy"])==20 and
         len(choices)==248 and len(rows)==496 and
         pin(packed)==checked["corpus_order"]==frozen["corpus"]==loop.CORPUS,
         "frozen policy and product corpus")
    return packed,choices


def record_bytes():
    """Immutable ordered JSON bytes for core_loop.bind."""
    return _evidence()[0]


def query(core,width,plan,mode):
    """Derive the only admissible 18-byte request for these business inputs."""
    packet=core_loop.request(core,width,plan,mode,"serial")
    return packet[:2]+b"\xff"+packet[3:]


def verify(core,width,plan,mode,response):
    """Check a suggestion. Return the same fields as choose_loop.recommend.

    The HIA response supplies the decision. Membership in the immutable
    frozen-policy answers is checked separately from the full product index.
    No Python strategy lookup or timing data is needed to choose the bit.
    """
    expected=query(core,width,plan,mode)
    need(type(response) is bytes and len(response)==18 and response[2] in (0,1),
         "strategy reply shape")
    need(response[:2]==expected[:2] and response[3:]==expected[3:],"strategy context mismatch")
    records,permitted=_evidence()
    m=loop.base.MODES.index(mode)
    s=response[2]
    index=loop.proof.PLANS.index(plan)*8+4*int(width==64)+2*m+s
    p,w,mm,ss,obj,lib,text,length=json.loads(records)[index]
    need((p,w,mm,ss)==(plan,width,m,s),"strategy record identity")
    entry=dict(plan=p,width=w,mode=mode,strategy=loop.STRATEGIES[s],packet=response.hex(),
               object_sha256=obj,image_sha256=lib,text_sha256=text,text_bytes=length)
    need(_wire(entry) in permitted,"strategy outside frozen policy")
    return dict(core_sha256=core.sha256,rows=loop.N,record_bytes=48,
                target="x86_64-linux-gnu",abi="sysv",**entry)


def build_selector(compiler,cwd):
    """Rebuild from the reviewed source and its canonical representation."""
    need(type(compiler) is bytes and pin(compiler)==loop.COMPILER,"compiler identity")
    raw=fixed(HERE/"recommend_loop.hepta",SOURCE,65536)
    doc=loop.assemble_program(raw)
    canonical=loop.render_assembly(doc).encode()
    need(doc.sha256==CORE and pin(canonical)==NORMALIZED and
         loop.assemble_program(canonical).canonical_bytes==doc.canonical_bytes,
         "selector Core identity")
    image=loop.invoke(compiler,raw,cwd)
    need(len(image)==3935 and pin(image)==SELECTOR and image==loop.invoke(compiler,canonical,cwd),
         "selector ELF identity")
    return image


def recommend(selector,core,width,plan,mode,cwd):
    """Execute only the reviewed selector. Validate before returning a suggestion."""
    need(type(selector) is bytes and pin(selector)==SELECTOR,"selector identity")
    raw=query(core,width,plan,mode)
    return verify(core,width,plan,mode,loop.invoke(selector,raw,cwd))
