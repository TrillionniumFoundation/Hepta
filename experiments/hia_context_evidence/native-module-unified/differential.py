"""Compare the compact renderer with full HIA A on held-out pairs. VM only."""
import sys
from pathlib import Path
from struct import unpack_from
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import cli,need,pretty,sha,stage
from exercise import prepare,cases,CORE


def inputs(a,b):
    renamed=a.replace(b"app",b"App_X").replace(b"lib",b"Lib_3").replace(b"plus",b"plus_1").replace(b"use",b"q_5")
    provider=b.replace(b"lib",b"Lib_3").replace(b"plus",b"plus_1")
    return [
        ("renamed",renamed,provider,0),
        ("different_literal",a.replace(b"const 30",b"const 607"),b,0),
        ("different_operation",a,b.replace(b"int.add.wrap",b"int.mul.wrap"),0),
        ("bad_call_target",a.replace(b"call use(",b"call other("),b,33),
        ("bad_block_reference",a.replace(b"ret(r)",b"ret(other)"),b,0),
        ("other_block_name",a.replace(b"b0",b"start"),b,31),
    ]


def run(args):
    c,joined=prepare(args)
    from hepta.hia_program_runtime import _Machine,_Owner,_View,_underlying
    from hepta.hia_program import verify_program,HIAProgramRejected
    generic=verify_program(stage(c,0))
    class Observe(_Machine):
        handover=None
        def invoke(self,fn,args,depth=0):
            if fn["name"]=="make_frames":
                need(self.handover is None,"one typed handover")
                self.handover=([bytes(_underlying(v).data) for v in args[:3]],args[5:9])
            return super().invoke(fn,args,depth)
    def call(program,entry,payload,scalars=()):
        vm=Observe(program,10_000_000,128<<20,None,256)
        owners=tuple(_Owner(-i-1,bytearray(v)) for i,v in enumerate(payload))
        views=[_View(v,i>=len(payload)-2) for i,v in enumerate(owners)]
        values=vm.invoke(vm.functions[entry],[*views,*scalars])
        ledger=vm.report(entry,"returned",values=values,external_roots=owners)
        buffers=[bytes(v.data) for v in owners]
        need(not vm.owners and vm.loans_started==vm.loans_ended and buffers[:-2]==payload[:-2],"VM state")
        return values[0],buffers[-2:],vm.handover,ledger["steps"]
    _,(a,b,x,y),_,_=cases(c,args)[0]
    rows=[]
    for name,left,right,expected in inputs(a,b):
        ga,raw,pair,steps=call(generic,"source_pair",[left,right,x,y])
        text,dimensions=pair
        sa,obs,_,ticks=call(joined,"joint_joined",[*text,bytes(16376),bytes(48)],dimensions)
        if args.verbose:print(name,ga,sa,file=sys.stderr,flush=True)
        need(sa==expected and ga==(0 if name=="other_block_name" else expected),"comparison")
        extra={}
        if ga==0:
            n=unpack_from("<Q",raw[0])[0]
            source=raw[0][8:n+8]
            extra.update(whole_bytes=n,whole_sha256=sha(source))
            if sa==0:
                count=unpack_from("<Q",obs[1])[0]
                need(n==count and source==obs[0][:count],"same rendered bytes")
            try:
                verified=verify_program(source)
            except HIAProgramRejected as exc:
                need(name=="bad_block_reference" and exc.code=="E_HIA_SSA","undefined result")
                extra["host_refusal"]=exc.code
            else:
                need(name!="bad_block_reference","false admission")
                extra["verified_sha256"]=verified.sha256
        rows.append(dict(name=name,inputs=[sha(left),sha(right)],expanded=list(map(sha,text)),widths=dimensions,
                       generic_status=ga,compact_status=sa,generic_root_steps=steps,compact_body_steps=ticks,**extra))
    c.parent.checkout(c.h)
    return dict(generic_program=generic.sha256,compact_program=CORE,rows=rows,generated_target_invoked=False,
                timing_or_speed_claim=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli().parse_args())))
