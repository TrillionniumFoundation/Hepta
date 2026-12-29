"""Preserve the linear workspace profile while admitting the two loop emitters."""
from __future__ import annotations

from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial_retry as retry
from trial_retry import owner,source,loop,pin,fixed,compare,describe,need,wire

LINEAR=HERE.parent/"hia_a64_linear"
ORIGINAL="159cbc4907f801197ba67c5cbb71fc87b40b60e287f7fc4f86b7ea88d36278d0"
ORIGINAL_ARM="dc12796728564735e9f3eeabdd01465580f246912270a3c25ce942510b3b5f69"
ORIGINAL_BRIDGE="a4d1e2ae4f7492bb1883176d3ad47c4609d12181d990946e9497acc99015a2b8"
PATCH="7a5d0c0e43a8c2fec3059c9e367df187841e69c46f978334f8cf1cd1d10b1335"
EDITOR="1813ba9bd739e860fdbf4d1f0a8e0f3f0c27f2da5385b6eae9618561c368c422"
PROGRAM="020026104a8f2f92d7d5451344f5e6a0f038ee662603d4f25e1e230c3bdf21f5"
FIELDS=[[12117,12185,344],[198859,198885,25],[349432,356293,7101],[399840,399895,297],[410533,410566,171],[420508,420559,421],[421522,421555,38],[421612,421634,31],[421842,421883,462]]


def materials():
    template=fixed(LINEAR/"linear.hepta",ORIGINAL,421921)
    delta=fixed(HERE/"linear_retry.inc",PATCH,9048)
    initial=fixed(loop.ROOT/"examples/hia_selfhost_capacity/borrowed/author.hepta",source.OLD_AUTHOR,4096)
    editor=initial.replace(b"590832",b"430969").replace(b"588930",b"421921")
    need(pin(editor)==EDITOR,"editor bounds")
    a=0
    rest=delta
    parts=[]
    for expected in FIELDS:
        line,rest=rest.split(b"\n",1)
        off,end,n=map(int,line.split())
        need([off,end,n]==expected and a<=off<=end<=len(template) and n<=len(rest),"known edit")
        parts.extend([template[a:off],rest[:n]])
        rest=rest[n:]
        a=end
    parts.append(template[a:])
    raw=b"".join(parts)
    need(not rest and pin(raw)==PROGRAM,"reconstructed program")
    before=template.split(b"\nfn ")
    after=raw.split(b"\nfn ")
    status=owner.author.assembly().split(b"\nfn ")
    need(len(before)==len(after)==98 and
         [i-1 for i,(a,b) in enumerate(zip(before,after)) if a!=b]==[1,50,76,93,95,96] and
         after[76:78]==status[76:78],"six changes and same startup helpers")
    return template,delta,editor,raw


def run(compiler,cwd):
    template,delta,editor,raw=materials()
    old=loop.invoke(compiler,template,cwd)
    need(pin(old)==ORIGINAL_BRIDGE,"previous linear cross compiler")
    baseline=loop.invoke(old,template,cwd)
    need(pin(baseline)==ORIGINAL_ARM,"previous linear image")
    compare(owner.unit.src.oracle(template),baseline,"prior reference")
    merged=loop.invoke(compiler,owner.author.assembly(),cwd)
    need(pin(merged)==owner.BRIDGE,"earlier status compiler")
    output={}
    for key,body in (("editor",editor),("compiler",raw)):
        first=loop.invoke(old,body,cwd)
        arm=loop.invoke(merged,body,cwd)
        if key=="compiler":
            compare(first,owner.unit.src.oracle(body),"direct numbered reference")
        else:
            compare(first,owner.unit.executable_oracle(body),"named reference")
        compare(arm,owner.reference_image(first,owner.expected_header(),pin(arm)),"new entry only")
        x=loop.invoke(compiler,body,cwd)
        output[key]=dict(**source.core(body),x86=describe(x),old_arm=describe(first),arm=describe(arm))
    return dict(schema="hepta.hia.linear-retry-source.v1",driver=pin(Path(__file__).read_bytes()),
                original=ORIGINAL,edits=describe(delta),programs=output,candidates_executed=False)


if __name__=="__main__":
    need(len(sys.argv)==2,"usage: linear_retry_source.py COMPILER")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-linear-review-") as tmp:
        doc=run(compiler,Path(tmp))
    sys.stdout.buffer.write(wire(doc)+b"\n")
