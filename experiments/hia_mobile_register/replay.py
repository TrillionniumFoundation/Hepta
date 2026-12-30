# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed HIAREG01 corpus and replay inputs. Never execute a caller-provided program."""
from hashlib import sha256
import json
import lzma
from pathlib import Path
from struct import pack
import subprocess
import sys
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from mobile_check import ANDROID,IOS,MAC,MOBILE,leaf,mach,need

CROSS="0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60"
ARM="aarch64-unknown-linux-gnu"
X64="x86_64-unknown-linux-gnu"
TARGETS=(MAC,IOS,ANDROID)
PINS={
    "hia_register_arm64/verify.py":"7729a304597fb99366be8aeccb9b548a1d27dfa176b4f367e323c39b6a165edf",
    "hia_register_arm64/oracle.py":"32ece619e3c45689fca48716f375de7d5010c1df8a8b7992f7c602a089f3566a",
    "hia_register_arm64/arm_read.py":"ce91349b5d7f3b46471d2d5b029ed81ad9c01629d1eb13236dc82b8a83fad7f9",
    "hia_register_x64/check.py":"1bca9e0c4799131367fb4f6a41746dafdb51af955a3d60f498beca9237d56862",
    "hia_register_x64/register_check.py":"17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8",
}


def digest(raw):
    return sha256(raw).hexdigest()


def run(exe,request,ok=True):
    p=subprocess.run([exe],input=request,capture_output=True,timeout=12,env={"PATH":"","LC_ALL":"C"})
    need(p.returncode==(0 if ok else 2) and bool(p.stdout)==ok and not p.stderr,
         (exe.name,p.returncode,ok,request[:90],len(p.stdout)))
    return p.stdout


def command(exe,target,source,ok=True):
    return run(exe,b"reg "+target.encode("ascii")+b"\n"+source,ok)


def refusals(tool,invalid,valid):
    count=0
    for plan in invalid:
        for t in TARGETS:
            command(tool,t,plan.encode(),False)
            count+=1
    bad=[b"",valid,b"reg ",b"reg "+valid,b"reg aarch64-unknown-linux-gnu\n"+valid,
         b"reg x86_64-unknown-linux-gnu\n"+valid,b"reg arm64-apple-ios16.0-simulator\n"+valid]
    for t in TARGETS:
        prefix=b"reg "+t.encode()+b"\n"
        bad.extend([prefix,prefix.replace(b" ",b"  ")+valid,prefix[:-1]+b"\r\n"+valid,
                    b" "+prefix+valid,prefix.upper()+valid,prefix[:-1]+valid,prefix+valid+b"\n",
                    prefix+valid[:-1],prefix+valid.ljust(4097,b" "),prefix+b" "+valid])
    for request in bad:
        run(tool,request,False)
    return dict(plans_x_targets=count,protocol=len(bad))


def controls():
    move=0x2a0003e9
    tail=0x2a0903e0,0xd65f03c0
    rejected=0
    for sequence in ((move,),(move,*tail[::-1]),(move,*tail,move),(move,0x2a1203e9,*tail),
                     (0x2a0003f2,*tail),(0x2a0103e9,*tail),(0x2a0003ea,*tail),
                     (move,0x1a890009,*tail),(move,0x72a003ea,*tail),
                     (move,0xd503201f,*tail),(move,0x52800006,*tail),(move,)*129+tail):
        try:
            leaf(pack("<%dI"%len(sequence),*sequence),1)
        except ValueError:
            rejected+=1
        else:
            raise ValueError("leaf control")
    for symbol,target in (("1",MAC),("_external",IOS),("A"*64,IOS),("example",ANDROID)):
        try:
            mach(symbol,pack("<3I",move,*tail),target)
        except ValueError:
            rejected+=1
        else:
            raise ValueError("wrapper control")
    return rejected


def main(root,cross,tool,out):
    e=root/"experiments"
    for path,pin in PINS.items():
        need(digest((e/path).read_bytes())==pin,path)
    need(digest(cross.read_bytes())==CROSS and digest(tool.read_bytes())==MOBILE,"pinned commands")
    sys.path[:0]=[str(e/"hia_register_arm64"),str(e/"hia_register_x64"),str(root)]
    import arm_read
    import check as examples
    from verify import cases,invalid,prove,PLANS
    from register_check import decode
    from oracle import reference,examples as vectors,interpret
    from hepta.hia_machine_aarch64_macho import write_macho_object
    out.mkdir(mode=0o700)
    words=[z.BitVec(f"word{i}",64) for i in range(6)]
    corpus=list(cases(examples,words))
    codes=reference(out,[body for body,*_ in corpus])
    need(len(corpus)==len(codes)==340,"fixed corpus")
    inputs=list(vectors())
    need(len(inputs)==64,"inputs")
    payload=bytearray(b"HIAREGM1"+b"".join(pack("<6I",*(v&0xffffffff for v in row)) for row in inputs))
    stream={target:sha256() for target in (ARM,*TARGETS)}
    text=sha256()
    returns=bytearray()
    equal=different=0
    arities={}
    for index,((ops,n,symbol,spec,name),body) in enumerate(zip(corpus,codes,strict=True)):
        arities[n]=arities.get(n,0)+1
        def request(public):
            return ("\n".join([f"HIAREG01 {n} {public}",*ops,"ret",""])).encode("ascii")
        raw=request(symbol)
        if name:
            need(raw==PLANS[name].encode("ascii"),name)
        before=command(cross,ARM,raw)
        need(arm_read.inspect(before,symbol)==body,index)
        leaf(body,n)
        stream[ARM].update(before)
        text.update(body)
        x64,_=decode(command(cross,X64,raw),symbol,words[:n])
        modeled,counts=arm_read.decode(before,symbol,words[:n])
        need(counts["operations"]==len(ops),"operations")
        prove(x64,modeled)
        if spec is not None:
            answer=z.sat if name=="external0" else z.unsat
            prove(modeled,z.ZeroExt(32,spec),answer)
            different+=int(answer==z.sat)
            equal+=int(answer==z.unsat)
        # Reassemble using unique names to link all 340 cases simultaneously.
        unique="hiaMobile%03d"%index
        payload+=pack("<BH",n,len(body))+body
        for t in TARGETS:
            regular=command(tool,t,raw)
            named=command(tool,t,request(unique))
            if t==ANDROID:
                need(regular==before and arm_read.inspect(named,unique)==body,"Android ELF")
            else:
                for obj,label in ((regular,symbol),(named,unique)):
                    expected=write_macho_object(body,[dict(name=label,offset=0,size=len(body),
                                                            **{"global":True})],[],
                                                platform="ios" if t==IOS else "macos")
                    need(mach(label,body,t)==obj==expected,("Apple object",t,index))
            stream[t].update(regular)
            payload+=pack("<H",len(named))+named
        for row in inputs:
            returns+=pack("<Q",interpret(ops,row[:n]))
    need(stream[ARM].hexdigest()=="a470c87a5fecc1bc84743fd10adbc0c6fc27aa0784d1607c776ecf30fe45a965",
         "A64 baseline stream")
    need(digest(returns)=="b9ee7b30dd9d6d8624e04a161185b692e09f9e37c60b9375798a9b6cda192bda",
         "previous QEMU result")
    payload+=returns
    rejects=refusals(tool,invalid(examples),PLANS["carry"].encode())
    rejects["leaf_or_wrapper"]=controls()
    need(rejects["plans_x_targets"]==135 and equal==234 and different==1,"coverage")
    (out/"sdk.xz").write_bytes(lzma.compress(payload))
    print(json.dumps(dict(tool=MOBILE,cross=CROSS,packet=digest(payload),text=text.hexdigest(),
                          original={k:v.hexdigest() for k,v in stream.items()},arities=arities,
                          plans=len(corpus),unique_exports=len(corpus),vectors=len(inputs),
                          expected=digest(returns),rejections=rejects,solver=z.get_version_string(),
                          x64_equivalent=len(corpus),spec_equal=equal,spec_different=different),
                     indent=2,sort_keys=True))


if __name__=="__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
