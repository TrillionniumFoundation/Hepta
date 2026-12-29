"""Both x86 code generators on x86-64 Linux and a QEMU AArch64 host.

The 62 reviewed bootstrap inputs below are never executed as programs.
Only fixed local HIA tools run. No service, deployment or network calls.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
from pathlib import Path
import platform
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial_retry as retry
from trial_retry import source,owner,loop,compare,describe,fixed,pin,wire,need,proof,sealed,QEMU

WIDE=HERE.parent/"hia_wide_direct"
COMPACT=HERE.parent/"hia_compact"
MANIFEST="f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0"
MCP="9619947278e981359d300ce070b893d7da28ae5060aecf9f37942b0097448be9"
DIRECT="601afce38298935703ccd106b15d373ad567174cf9310ed5385c779b7117ed3e"
REF="77ac105a79697e5564d7472d3f3432ee4cabd33777315be96cb03ed4ea5eb823"
PREVIOUS_AX="e054a8b53784b66fe74a70aa6048eb85ee0060ca39818fed47fc84b760d784b6"
CURRENT="4bda0f496b59f000df1c575288773301bca7f9590caa9801e61234ed176c5f93"
# source, Core, x86 program with the previous entry, ARM program with the new entry
KEYS={
    "splice": [
        "8aa5eb2ff48c4d758c7fd65395193794e64e6a423f765bf90c07ae170cc29115",
        "9fab5c874f8e7ded9ff4cb8bddc18f937b7243597814fa53a2ec2f1b135cac29",
        "92e51b1aba02319f629705952e6f4e9e786aebe77b35fa259fe4655fb57bd505",
        "1d6126d12c0a7d3380510389bdcf73a2c8b4b5d8b3d13fa181eeb4310f72880c"
    ],
    "select": [
        "7aa2bf76ef401cf0a32b89be56682e4cfa8bc03280bb14b6fe887010451bc216",
        "de8efc951343ecff003c6581aac960dcbeb1e8b2ecb485cd64e79e32b4957462",
        "1438ec226a1bfaa8a510ca625804af8f17c150c630342f529987575a58cbfa1a",
        "044039abbda6f418f6703b7542ccfaf3987a0f9b76fea75e8a821327f716e70a"
    ],
    "compact": [
        "0d0d644ae3e29d5c6c25af34893ae43f0ec8ccf3575bb56b8423d4252472f87e",
        "98defa2afef1bf4f78f2ab4caa37a86cfb9709b5e82a98543af0bd3dd418a40a",
        "7b53a7a73e2e77ec79071e06731db0418a56cc117d79586e11bc7a7c9284c02c",
        "9566a13e0e6cdb64b65dd1d21dd4f5b030e1b37786efb7b3aad1b89462c2e999"
    ]
}


def inspect_object(data,flat):
    need(data[:7]==b"\x7fELF\x02\x01\x01" and unpack_from("<HHI",data,16)==(1,62,1),"ELF64 ET_REL")
    base=unpack_from("<Q",data,40)[0]
    stride,count,names=unpack_from("<HHH",data,58)
    need(stride==64 and 1<=names<count and base+count*stride<=len(data),"section table")
    entries=[unpack_from("<IIQQQQIIQQ",data,base+i*stride) for i in range(count)]
    def extract(index):
        off,size=entries[index][4:6]
        need(off+size<=len(data),"section bounds")
        return data[off:off+size]
    need(entries[names][1]==3,"section names")
    strings=extract(names)
    candidates=[]
    for i,row in enumerate(entries):
        s=row[0]
        need(s<len(strings) and b"\0" in strings[s:],"section name extent")
        if strings[s:strings.index(b"\0",s)]==b".text":
            candidates.append(i)
    need(len(candidates)==1,"one text section")
    index=candidates[0]
    need(entries[index][1:3]==(1,6),"allocated executable PROGBITS")
    compare(extract(index),flat,"full ELF text and flat product")
    return entries[index][4]


def inputs():
    entries=fixed(WIDE/"native.list",MANIFEST,16384).decode("ascii").splitlines()
    direct=json.loads(fixed(WIDE/"direct.json",DIRECT,65536))["products"]
    previous=json.loads(fixed(HERE.parent/"hia_a64_owner/mcp.json",MCP,65536))
    prior={row["name"]:row for row in previous["profiles"]}
    views=json.loads(fixed(COMPACT/"source.json",REF,1<<20))["rows"]
    view={row["path"]:row for row in views}
    jobs=[]
    for line in entries:
        name,mode,raw,flat,obj=line.split()
        route="examples/hia_bootstrap/"+name+".hepta"
        ref=direct[name]
        need(mode in ("ordinary","HBR1") and mode==ref["profile"]==prior[name]["profile"],name)
        need(raw==ref["source"]==view[route]["source"]==view[route]["v1"],"canonical v1 "+name)
        need(flat==ref["flat_sha256"] and obj==ref["object_sha256"],"old products")
        jobs.append((name,route,ref,prior[name],view[route]))
    need(len(jobs)==len(set(j[0] for j in jobs))==len(direct)==len(prior)==62,"full source list")
    need(sum(j[2]["functions"] for j in jobs)==2112 and sum(j[2]["roles"] for j in jobs)==64,
         "64 roles across 62 distinct HIA programs")
    return jobs


def run(compiler,original,qemu,cwd,jobs,sample):
    need(pin(compiler)==loop.COMPILER and pin(qemu)==QEMU,"trusted tools")
    asm,_,_=owner.checked_inputs()
    bridge=loop.invoke(compiler,asm,cwd)
    need(pin(bridge)==owner.BRIDGE,"checked bridge")
    seed=loop.invoke(bridge,asm,cwd)
    need(pin(seed)==owner.BOOT,"owner status seed")
    oldsrc=fixed(HERE.parent/"hia_a64_owner/owner.hepta",owner.prior.OWNER_SOURCE,1<<20)
    oldbridge=loop.invoke(compiler,oldsrc,cwd)
    need(pin(oldbridge)==owner.prior.BRIDGE,"earlier bridge")
    before=loop.invoke(oldbridge,original,cwd)
    need(pin(before)==PREVIOUS_AX and pin(before[owner.START:8192])==owner.PRE_HEADER,"old ARM X")
    expected=before[:owner.START]+owner.expected_header()+before[8192:]
    rows=inputs()
    if sample:
        rows=[row for row in rows if row[0] in ("agent_response_schema","mcp_canonical")
              or row[2]["profile"]=="HBR1"]
        need(len(rows)==5,"sample matrix")

    with ExitStack() as stack:
        q=stack.enter_context(sealed(qemu))
        commands={}
        images={}
        def register(name,raw,identity,arm=False):
            need(name not in commands and pin(raw)==identity,"reviewed "+name)
            fd,path=stack.enter_context(sealed(raw))
            commands[name]=([q[1],path],(q[0],fd)) if arm else ([path],(fd,))
            images[name]=describe(raw)
        def call(tool,raw,rc=0):
            code,out=owner.invoke(commands[tool],raw,cwd)
            need(code==rc and bool(out)==(rc==0),f"{tool} status {code} for {pin(raw)}")
            return out
        register("X",compiler,loop.COMPILER)
        register("A",seed,owner.BOOT,True)
        compare(call("X",original),compiler,"input X fixed point")
        compare(call("A",asm),seed,"ARM fixed point")
        baseline=call("A",original)
        compare(baseline,expected,"ARM-hosted X with current startup")
        register("AX",baseline,pin(expected),True)
        compare(call("AX",original),compiler,"cross-host X fixed point")
        author,delta,reviewed=source.components(original)
        register("edit",call("A",author),retry.AUTHOR_A,True)
        new=call("edit",original+delta)
        compare(new,reviewed,"ARM-authored x86 retry edition")
        need(loop.assemble_program(new).sha256==retry.CORE,"retry source Core")
        register("AR",call("A",new),retry.A_X,True)
        boot=call("X",new)
        need(pin(boot)==retry.X0,"reviewed bootstrap")
        current=call("AR",new)
        compare(current,proof.reference(boot),"ARM emits revised x86 compiler")
        register("R",current,CURRENT)
        compare(call("R",new),current,"revised x86 fixed point")

        author_template=fixed(loop.ROOT/"examples/hia_selfhost_capacity/borrowed/author.hepta",
                              source.OLD_AUTHOR,4096)
        heading=fixed(COMPACT/"header.inc","dbc45f56edb4b3d92175d091240662fc01e46255e04d52664c0585b6e89ac7ff",2048)
        splice=heading+author_template.split(b"\n",9)[9]
        old_selector=fixed(WIDE/"selector.hepta","31c073f9dbf2cfeca72b3468debeb08fceedfc7a5851e5184e305255675929b8",1<<15)
        edit_selector=fixed(COMPACT/"selector.inc","8891f59fd49379d1c43f8913db09dc366329a15da4b7d2a42fdbcab0d1ca0017",512)
        compact=fixed(COMPACT/"compact.hepta",KEYS["compact"][0],1<<14)
        def establish(name,raw):
            src,core,x86,arm=KEYS[name]
            need(pin(raw)==src and loop.assemble_program(raw).sha256==core,"tool source "+name)
            old=call("X",raw)
            need(pin(old)==x86,"prior x86 "+name)
            compare(call("AX",raw),old,"prior cross "+name)
            program=call("R",raw)
            compare(program,proof.reference(old),"revised x86 "+name)
            compare(call("AR",raw),program,"revised cross "+name)
            register("x"+name,program,pin(program))
            register("a"+name,call("A",raw),arm,True)
        establish("splice",splice)
        edit=old_selector+edit_selector
        selected=call("asplice",edit)
        compare(selected,call("xsplice",edit),"same HIA selector authoring")
        for tool in ("xsplice","asplice"):
            call(tool,edit[:-1],2)
        establish("select",selected)
        establish("compact",compact)
        backends=("X","AX","R","AR")
        def one(row):
            name,route,ref,previous,view=row
            raw=fixed(loop.ROOT/route,ref["source"],1<<20)
            core=loop.assemble_program(raw)
            need(core.sha256==view["core"] and len(core.as_dict()["functions"])==ref["functions"],
                 "admitted "+name)
            compare(loop.render_assembly(core).encode(),raw,"canonical source "+name)
            compact=call("acompact",raw)
            compare(call("xcompact",raw),compact,"same compact form "+name)
            need(pin(compact)==view["v2"] and len(compact)==view["compact"] and
                 loop.assemble_program(compact).canonical_bytes==core.canonical_bytes,"same Core "+name)
            tagged=ref["profile"]=="HBR1"
            refusals=Counter()
            outputs=[]
            requests=[]
            for version,text in enumerate((raw,compact),1):
                tag=f"HBR{version}".encode() if tagged else b""
                products={}
                for kind,action in (("flat",b"f"),("object",b"o")):
                    command=(action.upper() if tagged else action)+text
                    frame=call("aselect",command)
                    compare(frame,call("xselect",command),"host frame "+name)
                    payload=text if kind=="flat" else text[:32]+b"selfhost_elf"+text[text.index(b"\n"):]
                    compare(frame,tag+payload,"selector contract "+name)
                    if version==1:
                        need(describe(frame)==previous[kind]["request"],"old frame "+name)
                    requests.append(pin(frame))
                    if tagged:
                        for backend in backends:
                            call(backend,payload,2)
                            refusals["untagged"]+=1
                            wrong=(b"HBR2" if version==1 else b"HBR1")+payload
                            call(backend,wrong,2)
                            refusals["tag_version_mismatch"]+=1
                    expected=previous[kind]["product"]
                    need(expected==dict(bytes=ref[kind+"_bytes"],sha256=ref[kind+"_sha256"]),"inventory")
                    for backend in backends:
                        blob=call(backend,frame)
                        need(describe(blob)==expected,f"{backend} {kind} v{version} {name}")
                        if kind in products:
                            compare(blob,products[kind],"all host and edition bytes "+name)
                        else:
                            products[kind]=blob
                if outputs:
                    for key in products:
                        compare(products[key],outputs[0][key],"same products v1/v2 "+name)
                outputs.append(products)
            offset=inspect_object(outputs[0]["object"],outputs[0]["flat"])
            return dict(name=name,profile=ref["profile"],roles=ref["roles"],functions=ref["functions"],
                        core=core.sha256,v1=describe(raw),v2=describe(compact),text_offset=offset,
                        requests=requests,flat=describe(outputs[0]["flat"]),object=describe(outputs[0]["object"]),
                        refusals=dict(refusals))

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            records=list(pool.map(one,rows))
    totals=Counter()
    for item in records:
        for key in ("roles","functions"):
            totals[key]+=item[key]
        for key in ("v1","v2","flat","object"):
            totals[key+"_bytes"]+=item[key]["bytes"]
        totals.update(item["refusals"])
    n=len(records)
    need(n==(5 if sample else 62),"required row count")
    need(totals["untagged"]==totals["tag_version_mismatch"]==48,"three tagged cases")
    if not sample:
        need((totals["roles"],totals["functions"],totals["v1_bytes"],totals["v2_bytes"],
              totals["flat_bytes"],totals["object_bytes"])==
             (64,2112,8209909,7067649,9339872,9375768),"full inventory totals")
    return dict(schema="hepta.hia.retry-role-emission.v1",driver=pin(Path(__file__).read_bytes()),
                sample=sample,manifest=MANIFEST,source_ledger=REF,earlier_arm=MCP,earlier_direct=DIRECT,
                sources=n,totals=dict(totals),qemu=QEMU,images=images,backends=list(backends),
                profiles=records,ordered_profile_sha256=pin(wire(records)),requests_in_order=[
                    "v1 flat","v1 object","v2 flat","v2 object"],
                unique_products=n*2,total_native_emissions=n*2*2*len(backends),
                arm_host_emissions=n*2*2*2,checked_text_sections=n,
                product_execution=False,linked_here=False,service_started=False,device_execution=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("compiler","bounded","qemu"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--jobs",type=int,choices=(1,2,3,4),default=1)
    parser.add_argument("--sample",action="store_true",help="exercise five rows including all HBR cases")
    args=parser.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64")
    compiler=fixed(args.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    original=fixed(args.bounded.resolve(strict=True),source.BOUNDED,1<<20)
    qemu=fixed(args.qemu.resolve(strict=True),QEMU,128<<20)
    with TemporaryDirectory(prefix="hia-retry-roles-") as tmp:
        doc=run(compiler,original,qemu,Path(tmp),args.jobs,args.sample)
    sys.stdout.buffer.write(wire(doc)+b"\n")
