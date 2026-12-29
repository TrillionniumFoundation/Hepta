"""Rebuild the linear ARM assembler on both Linux hosts and replay its original fixtures."""
from __future__ import annotations

from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import linear_retry_source as source
from linear_retry_source import loop,owner,retry,need,compare,describe,fixed,pin,wire
sys.path.insert(0,str(source.LINEAR))
import qualify_linear as lin

REVIEW="d9bd9d1384155d45050abb4f6be01745d2ed56d83be81d3341b242db5ecebf8b"
X="b72a62a63c10ea113c93e77aafeca0d6bab529ba763e9ff0ba77a6ed89038c98"
A="3facd1850a105f0a249f1fe299e9d3b8385c1c052fbe34b89b421f897b58808c"
EX="b49ef80c5bf9d9ea7c863036dca2694811f549d053dd2d0ebb4418183e3ebb5b"
EA="b9985e208eeda810def989ea264769a016119bc8134e3bad4ad2d1fbf32baafb"
CORE="bc7307db441afbbca182560a55d25be77469ba2ec813bb8f8bc39b6861336946"
NORMAL="5eb760a7c3a648a6a58e2669d1df4bd056585dc3732809d64dc28a79538490b4"


def run(compiler,qemu,cwd,prior):
    need(pin(compiler)==loop.COMPILER and pin(qemu)==owner.QEMU,"host tools")
    audit=source.run(compiler,cwd)
    need(audit["driver"]==REVIEW,"source review")
    old,patch,editor,raw=source.materials()
    document=loop.assemble_program(raw)
    normal=loop.render_assembly(document).encode()
    need(pin(normal)==NORMAL and document.sha256==CORE and
         document.canonical_bytes==loop.assemble_program(normal).canonical_bytes,"canonical Core")
    calls=[]
    def ex(tool,data,expected=None,refused=False):
        value=loop.invoke(tool,data,cwd,refused)
        if expected is not None:
            compare(value,expected,"x86 output "+pin(data))
        calls.append(["x86",pin(tool),pin(data),2 if refused else 0,pin(value)])
        return value
    def arm(tool,data,expected,rc=0):
        with owner.sealed(tool) as (fd,path):
            status,value=owner.invoke(([q[1],path],(q[0],fd)),data,cwd)
        calls.append(["aarch64",pin(tool),pin(data),status,pin(value)])
        need(status==rc,"ARM status "+str((pin(tool),pin(data),status,rc)))
        compare(value,expected,"ARM output "+pin(data))
        return value
    oldbridge=ex(compiler,old)
    need(pin(oldbridge)==source.ORIGINAL_BRIDGE,"previous cross compiler")
    oldseed=ex(oldbridge,old)
    need(pin(oldseed)==source.ORIGINAL_ARM,"previous ARM edition")
    merged=ex(compiler,owner.author.assembly())
    need(pin(merged)==owner.BRIDGE,"merged comparison")
    editx=ex(compiler,editor)
    edita=ex(merged,editor)
    need(pin(editx)==EX and pin(edita)==EA,"editor identities")
    request=old+patch
    actual=ex(editx,request,raw)
    ex(editx,request[:-1],b"",True)
    bridge=ex(compiler,actual)
    need(pin(bridge)==X,"linear bridge")
    ex(compiler,normal,bridge)
    seed=ex(merged,actual)
    need(pin(seed)==A,"linear ARM")
    ex(bridge,actual,seed)
    ex(bridge,normal,seed)
    first=ex(oldbridge,actual)
    compare(first,owner.unit.src.oracle(raw),"numbered reference")
    compare(seed,owner.reference_image(first,owner.expected_header(),A),"reviewed entry")
    with owner.sealed(qemu) as q:
        arm(oldseed,raw,first)
        arm(first,raw,seed)
        from_arm=arm(edita,request,raw)
        arm(edita,request[:-1],b"",2)
        stages=[describe(first),describe(seed)]
        for _ in range(2):
            seed=arm(seed,from_arm,seed)
            stages.append(describe(seed))
        arm(seed,normal,seed)
        arm(seed,editor,edita)
        ex(bridge,editor,edita)
        older=ex(merged,old)
        arm(seed,old,older)
        ex(bridge,old,older)
        verified={}
        for name,(program,expected) in owner.reference.references().items():
            need(pin(expected)==owner.prior.BUILDS[name],"previous image")
            after=owner.reference_image(expected,owner.expected_header(),owner.BUILDS[name])
            canonical=loop.render_assembly(loop.assemble_program(program)).encode()
            for spelling in (program,canonical):
                ex(bridge,spelling,after)
                arm(seed,spelling,after)
            verified[name]=describe(after)
        need(len(verified)==4,"loop tools")
        profiles={}
        locations=dict(large="compact",fused="compact",wide="wide",legacy="normalize",
                       tuples="normalize",borrowed="borrowed")
        need(set(locations)==set(lin.SOURCES),"previous fixtures")
        for key,folder in locations.items():
            raw_input=fixed(prior/folder/(key+".hepta"),lin.SOURCES[key],1<<20)
            reference=lin.prepare(key,raw_input)
            after=ex(bridge,raw_input)
            compare(after,owner.reference_image(reference,owner.expected_header(),pin(after)),
                    "independent compiler "+key)
            arm(seed,raw_input,after)
            profiles[key]=dict(source=describe(raw_input),image=describe(after))
        original=fixed(prior/"compact/fused.hepta",lin.SOURCES["fused"],1<<20)
        tested={}
        fixture=lin.fixture()
        for name,program in lin.positives(fixture).items():
            expected=lin.probe_oracle(program)
            actual=ex(bridge,program)
            compare(actual,owner.reference_image(expected,owner.expected_header(),pin(actual)),
                    "previous linear fixture "+name)
            arm(seed,program,actual)
            samples=[]
            if name in ("one_byte","zero_workspace","largest_workspace","largest_exact"):
                for n in (0,1,127,128,255):
                    sample=bytes([n])
                    arm(actual,sample,sample)
                    samples.append(n)
            tested[name]=dict(program=describe(program),image=describe(actual),runs=samples)
        regressions={}
        controls=lin.negatives(fixture)
        for key in ("missing_end","missing_drop"):
            controls["full_"+key]=lin.substitute(original,*lin.controls()[key])
        for label,program in controls.items():
            try:
                loop.assemble_program(program)
            except ValueError as err:
                reason=err.code
            else:
                raise ValueError("unexpected Core admission")
            ex(bridge,program,b"",True)
            arm(seed,program,b"",2)
            regressions[label]=[reason,pin(program)]
        need(len(regressions)==32 and len(tested)==8,"linear suite")
    return dict(schema="hepta.hia.linear-retry-native.v1",driver=pin(Path(__file__).read_bytes()),
                compiler=loop.COMPILER,source=source.PROGRAM,core=CORE,normalized=NORMAL,
                audit=pin(wire(audit)),cross=X,stages=stages,tools=verified,
                qemu=owner.QEMU,calls=len(calls),ordered=pin(wire(calls)),
                profiles=profiles,prior_fixtures=tested,prior_refusals=regressions,
                complete_verifier=False,defaults_changed=False,device_execution=False)


if __name__=="__main__":
    need(len(sys.argv)==4,"usage: trial_linear_retry.py COMPILER QEMU PRIOR")
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    qemu=fixed(Path(sys.argv[2]).resolve(strict=True),owner.QEMU,128<<20)
    with TemporaryDirectory(prefix="hia-linear-test-") as temp:
        doc=run(compiler,qemu,Path(temp),Path(sys.argv[3]).resolve(strict=True))
    sys.stdout.buffer.write(wire(doc)+b"\n")
