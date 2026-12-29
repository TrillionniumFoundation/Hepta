"""Prepare a fixed HIA source edition. Only the original pinned tools run."""
from __future__ import annotations

from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial_owner_status as owner
from trial_owner_status import loop,fixed,pin,need,wire,compare,describe

BOUNDED="17648943c3add617236b58f32a4490fa54ef2cf1a50b6d09ffbac17e838543e9"
BOUNDED_CORE="cefe1ad5ef3483a299583f5c4676bb3a428d64449edf576f5c549304afeec1e1"
START="1f4668a2fa43e8d3decd1f2b221a6bba868f27eea310c73b5d1b87b371ebbfc1"
NEW_START="cc01b0eb5830ae9ba9433f0176ae8788fa441a3a04d982e082a8dab24011ef37"
OLD_AUTHOR="6e222bbc5be6219fe5e278f03cf37a594a0fa0a4a192a77ebbf7140bb2190b13"
AUTHOR="f2e9baa90f329e991f5e60b0723ffb31ddda3bbb214ef1e90f754122980863e3"
DELTA="8ee1fa3cdeaef1865d881e597a42ce9076a3edc6aeabcdc1472ee9ef53bc0115"


def components(original):
    need(pin(original)==BOUNDED and len(original)==604968,"checked bounded source")
    need(loop.assemble_program(original).sha256==BOUNDED_CORE,"input core")
    old=(loop.ROOT/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    before=original[394906:404923]
    need(pin(before)==START and old.count(before)==1,"exact legacy CLI function")
    delta=fixed(HERE/"retry.inc",DELTA,538)
    rest=delta
    parts=[]
    pos=394906
    # f45 emits the requested low bytes. f108 emits the conditional back edge.
    # MOV EBP,8 / JNE +8, DEC EBP / JNS rel32. EBP is reset after f0.
    for expected in ((3569,3569),(3978,4030),(6422,6422),(6949,7003)):
        header,rest=rest.split(b"\n",1)
        start,end,n=map(int,header.split())
        need((start-394906,end-394906)==expected,"fixed edits in f107")
        parts.extend((original[pos:start],rest[:n]))
        pos,rest=end,rest[n:]
    parts.append(original[pos:404923])
    body=b"".join(parts)
    need(pin(body)==NEW_START and not rest,"new CLI function")
    original_author=fixed(loop.ROOT/"examples/hia_selfhost_capacity/borrowed/author.hepta",
                          OLD_AUTHOR,4096)
    author=original_author.replace(b"590832",b"605506").replace(b"588930",b"604968")
    need(pin(author)==AUTHOR,"fixed editor bounds")
    expected=original[:394906]+body+original[404923:]
    need(len(expected)==605330,"new source length")
    return author,delta,expected


def core(raw):
    obj=loop.assemble_program(raw)
    return dict(**describe(raw),core=obj.sha256,normalized=pin(loop.render_assembly(obj).encode()))


def assess(compiler,original,cwd):
    need(pin(compiler)==loop.COMPILER,"known compiler")
    author,edits,expected=components(original)
    compare(loop.invoke(compiler,original,cwd),compiler,"original fixed point")
    asm=fixed(HERE/"owner_status.hepta",owner.author.SOURCE,1<<20)
    bridge=loop.invoke(compiler,asm,cwd)
    need(pin(bridge)==owner.BRIDGE,"known cross compiler")
    def review(raw):
        rec=core(raw)
        binary=loop.invoke(compiler,raw,cwd)
        target=loop.invoke(bridge,raw,cwd)
        return dict(**rec,x86=describe(binary),aarch64=describe(target))
    return dict(schema="hepta.hia.retry-source.v1",driver=pin(Path(__file__).read_bytes()),
                previous=BOUNDED,compiler=loop.COMPILER,bridge=owner.BRIDGE,author=review(author),
                patches=describe(edits),updated=review(expected),generated_candidates_executed=False)


if __name__=="__main__":
    need(len(sys.argv)==3,"usage: retry_source.py COMPILER BOUNDED.hepta")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    original=fixed(Path(sys.argv[2]).resolve(strict=True),BOUNDED,1<<20)
    with TemporaryDirectory(prefix="hia-retry-review-") as tmp:
        record=assess(compiler,original,Path(tmp))
    sys.stdout.buffer.write(wire(record)+b"\n")
