"""Independent exact selected Win64 direct object/prior artifact source gate."""
from pathlib import Path
import argparse,json,struct,tempfile,sys
from emit import emit,sha,TARGET
from audit_object import audit,parse,public_wrapper_windows,word_windows,instructions,need
from hepta.hia_agent_assembly import assemble_program

def symbolic():
    import z3
    assert z3.get_version_string()=="4.15.4"
    P=[z3.BitVec("pointer"+str(i),64) for i in range(3)]
    N=[z3.BitVec("extent"+str(i),64) for i in range(3)]
    cap=1<<20
    def bounds(p,n,wide):
        overflow=(z3.UGE(z3.ZeroExt(1,p)+z3.ZeroExt(1,n),1<<64) if wide else z3.ULT(p+n,p))
        return z3.If(z3.UGT(n,cap),1,z3.If(n==0,0,z3.If(p==0,2,z3.If(overflow,3,0))))
    def alias(i,j,wide):
        a,b=P[i],P[j];na,nb=N[i],N[j]
        if wide:a,b,na,nb=(z3.ZeroExt(1,x) for x in (a,b,na,nb))
        return z3.And(na!=0,nb!=0,z3.UGT(a+na,b),z3.UGT(b+nb,a))
    def status(wide):
        a,b,c=(bounds(x,n,wide) for x,n in zip(P,N))
        return z3.If(a!=0,a,z3.If(b!=0,b,z3.If(c!=0,c,z3.If(z3.Or(alias(0,1,wide),alias(1,2,wide)),4,0))))
    expected=status(True);actual=status(False)
    s=z3.Solver();s.add(actual!=expected);need(s.check()==z3.unsat,"all-input unsigned widened numeric guard")
    queries=[{"id":"full_guard_precedence","result":"unsat"}]
    for case,formula in (
        ("bad-omit-alias",z3.And(actual==4,expected==4)),
        ("null-nonempty",z3.And(P[0]==0,N[0]>0,N[0]<=cap,actual==2)),
        ("overflow",z3.And(P[0]!=0,N[0]>0,N[0]<=cap,z3.ULT(P[0]+N[0],P[0]),actual==3)),
        ("extent-before-null",z3.And(P[0]==0,z3.UGT(N[0],cap),actual==1))):
        q=z3.Solver();q.add(formula);need(q.check()==z3.sat,"actual guard partition witness")
        queries.append({"id":case,"result":"sat"})
    return queries

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("source","manifest","output"):ap.add_argument("--"+n,type=Path,required=True)
    a=ap.parse_args();source=a.source.read_bytes();manifest=a.manifest.read_bytes();out=a.output.resolve();out.mkdir(exist_ok=False)
    m=emit(source,manifest);raw=m.object_bytes;obj=out/"selected.obj";obj.write_bytes(raw)
    p=assemble_program(source);report=audit(obj,source);text,rows,rel=parse(raw);controls=[]
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from experiments.hia_android_ndu_word_object_20261224.emit import emit as android
    from experiments.hia_macos_ndu_word_object_20261224.emit import emit as macos
    from tools.qualify_hia_aarch64_ndu_word_object import EXPORTS
    linux=emit_program_aarch64_direct(p,foreign_buffer_exports=EXPORTS)
    prior={"linux":linux.sha256,"android":sha(android(source,manifest).object_bytes),"macos":sha(macos(source,manifest).object_bytes)}
    need(prior=={"linux":"ffdaa55d4fc724f40dc1a3e2e92b4e1f8d5bda463110fcad0ac47d1e470164ba",
        "android":"1e623547b6dc64ddca68bb32684e63da076887114a8b4ee99190cdc6401c33b5",
        "macos":"73c38364b1fcca901c0ee46aa823444b6fb5948b8bc40cf0f739604d99729e34"},"original independent target objects unchanged")
    for tag,s,mf,target in (("linux-target",source,manifest,"x86_64-unknown-linux-gnu"),
        ("windows-gnu-target",source,manifest,"x86_64-pc-windows-gnu"),
        ("arm-windows-target",source,manifest,"aarch64-pc-windows-msvc"),
        ("source-edit",source+b"\n",manifest,TARGET),("manifest-edit",source,manifest+b"\n",TARGET)):
        try:emit(s,mf,target=target)
        except ValueError:controls.append({"id":tag,"refused":True})
        else:raise ValueError("accepted unsupported selection")
    sect={}
    for i in range(3):
        n,_,_,size,off,rel_at,*_=struct.unpack_from("<8sIIIIIIHHI",raw,20+40*i)
        sect[n.rstrip(b"\0").decode()]=(off,size,rel_at)
    tbase=sect[".text"][0];xbase=sect[".xdata"][0];pra=sect[".pdata"][2]
    def mutate(tag,at,b,validate):
        a=bytearray(raw);a[at:at+len(b)]=b
        try:validate(bytes(a))
        except (ValueError,KeyError,struct.error) as e:controls.append({"id":tag,"refused":True,"reason":str(e),"actual_mutant_sha256":sha(a)})
        else:raise ValueError("accepted mutated COFF "+tag)
    mutate("unwind-push-register",xbase+9,bytes((raw[xbase+9]^0x10,)),parse)
    mutate("pdata-relocation-type",pra+8,b"\x04\0",parse)
    start=rows[-2][1]
    at=text.index(b"\x48\x8b\x85\x40\0\0\0",start,rows[-2][2])
    mutate("public-fifth-argument-slot",tbase+at+3,bytes((0x48,)),lambda x:public_wrapper_windows(*parse(x)))
    at=text.index(b"\x48\x39\xd1\x0f\x87")
    while text[at+9:at+22]!=b"\x48\x29\xca\x49\xbb"+struct.pack("<Q",8):
        at=text.index(b"\x48\x39\xd1\x0f\x87",at+1)
    def checkword(x):
        t,r,re=parse(x);word_windows(t,r,p)
    mutate("word-unsigned-guard",tbase+at+4,b"\x86",checkword)
    call=next(k for k,v in rel.items() if v[0]=="calloc")
    def checkdis(x):
        t,r,re=parse(x)
        path=out/"mutant-independent-check.obj";path.write_bytes(x)
        instructions(path,t,r,re,p)
    mutate("microsoft-libc-first-argument-remap",tbase+call-2,b"\xf1",checkdis)
    mutate("epilogue-stack-allocation",tbase+text.index(b"\x48\x81\xc4")+3,bytes((text[text.index(b"\x48\x81\xc4")+3]^8,)),checkdis)
    report.update({"source_sha256":sha(source),"core_sha256":p.sha256,"implementation_sha256":m.implementation_sha256,
                   "previous_target_objects_exact":prior,"source_controls":controls,"symbolic_guard_queries":symbolic(),
                   "production_activated":False})
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
