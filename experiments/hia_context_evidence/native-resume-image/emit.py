"""Reassemble, emit, link and inspect bytes. No loading or native execution."""
from pathlib import Path
from struct import pack_into
from tempfile import TemporaryDirectory
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pin
from pin import need,sha,ENTRY,PAGE

OBJECT="d198c6890a4ceb0c8d0d2d971c9b3fc59c988ca1b2b23252670ba131f8842dde"
IMAGE="68d6b43ef5cbaf3ca8e00925ee01925e66bf3e5cb1e3646c9ef131316a21ec59"
TOOLS=dict(ld="d2766988b6a1b1d1518cdc09242e726d1f24e151e16410ada3092b11ffd9081b",
           objdump="96afb8521834982d0e711b5d6e9785252bf82129fb0106b93a6bd54d83fae11f")

def object_pair(original,ctrl):
    from hepta.hia_program_native import emit_program_machine,HIAProgramNativeRejected
    from hepta import hia_native_byte_abi as boundary
    from plan import symbol
    import combine
    need((boundary.MAX_RANGES,boundary.MAX_EXTENT)==(8,PAGE),"same limits")
    refusals={}
    for name,prog,manifest,why in (
            ("ten_loans",original,(("advance",PAGE),),"borrowed-byte export requires loans, scalars and one u32 result"),
            ("four_mib",original,(("advance",4*PAGE),),"invalid or duplicate borrowed-byte export"),
            ("extra_byte",ctrl,((ENTRY,PAGE+1),),"invalid or duplicate borrowed-byte export"),
            ("duplicate",ctrl,((ENTRY,PAGE),(ENTRY,PAGE)),"invalid or duplicate borrowed-byte export")):
        try:
            emit_program_machine(prog,foreign_buffer_exports=manifest)
        except HIAProgramNativeRejected as exc:
            need(str(exc)=="E_HIA_BYTE_ABI: "+why,"manifest reason")
            refusals[name]=str(exc)
        else:
            raise ValueError("unexpected manifest success")
    bare=emit_program_machine(original)
    need(bare.sha256=="d4daa4c80f5d40112247067e3479b947b11b7dcfc5da2dadaa2554d2d7685cf8" and
         bare.exports==("signature",),"base object")
    manifest=((ENTRY,PAGE),)
    obj=emit_program_machine(ctrl,foreign_buffer_exports=manifest)
    need(obj.core_sha256==obj.input_sha256==pin.CORE and obj.profile==boundary.PROFILE and
         obj.foreign_buffer_exports==manifest and obj.machine_plan_sha256 is None and
         obj.target=="x86_64-unknown-linux-gnu" and obj.exports==(ENTRY,"signature") and
         obj.sha256==OBJECT==sha(obj.object_bytes),"pinned emission")
    old=combine.read(bare.object_bytes)
    pieces=combine.read(obj.object_bytes)
    need(list(pieces)==[symbol(i) for i in range(48)]+["signature",ENTRY] and
         list(old)==[symbol(i) for i in range(46)]+["signature"] and
         all(pieces[k]==v for k,v in old.items()),"preserved function bytes and relocation identities")
    old_size=sum(len(old[symbol(i)][0]) for i in range(46))
    need(obj.text_bytes[:old_size]==bare.text_bytes[:old_size] and
         b"".join(piece[0] for piece in pieces.values())==obj.text_bytes,"old .text prefix")
    report=dict(original=bare.sha256,original_bytes=len(bare.object_bytes),original_functions=46,
                original_text_prefix=old_size,prefix_sha=sha(obj.text_bytes[:old_size]),manifest_refusals=refusals,
                profile=obj.profile,target=obj.target,exports=obj.exports,manifest=manifest,
                implementation=obj.implementation_sha256,object=obj.sha256,object_bytes=len(obj.object_bytes),
                text=sha(obj.text_bytes),text_bytes=len(obj.text_bytes),machine_plan=None)
    return obj.object_bytes,pieces,dict(obj.function_frames),report

def decode(folder,name,pieces):
    import abi,elfcheck
    raw=elfcheck.tool(folder,"objdump",["-d","-M","intel","--insn-width=16","-j",".text",name],limit=32<<20)
    entries=list(abi.decoded(raw))
    need([k for k,v in entries]==list(pieces),"exact decoded symbols")
    return dict(entries)

def controls(folder,groups,pieces,linked,layout,resolved,frames,fns):
    import abi_audit,combine,elfcheck
    from plan import symbol
    section,text=combine.sections(linked,3)[".text"]
    base,offset=section[3:5]
    cases={}
    def refuse(name,action,expected):
        try:
            action()
        except ValueError as exc:
            need(str(exc).startswith(expected),name+" reason "+str(exc))
            cases[name]=str(exc)
        else:
            raise ValueError("control not refused "+name)
    def changed(addr,patch):
        raw=bytearray(linked)
        pos=offset+addr-base
        need(0<=addr-base<len(text) and bytes(raw[pos:pos+len(patch)])!=patch,"nontrivial counterexample")
        raw[pos:pos+len(patch)]=patch
        return bytes(raw)
    def check_image(im):
        return elfcheck.check(im,combine,pieces,ENTRY,set())
    def check_ops(im,name):
        # Inject a fault into a static copy and re-decode independently, without
        # relying on the fixed digest or byte equality to diagnose it.
        path=name+".so"
        elfcheck.publish_inputs(folder,{path:im})
        rows=decode(folder,path,pieces)
        return abi_audit.run(rows,combine.sections(im,3)[".text"][1],base,layout,resolved,pieces,frames,fns)
    wrapper=groups[ENTRY]
    branch,raw,_=next(op for op in wrapper if op[2].startswith("jmp "))
    patch=bytearray(raw)
    pack_into("<i",patch,len(raw)-4,wrapper[-6][0]-branch-len(raw))
    wrong_alias=changed(branch,patch)
    refuse("wrong_status_bytes",lambda:check_image(wrong_alias),"non-relocation")
    refuse("wrong_alias_status",lambda:check_ops(wrong_alias,"alias"),"wrapper branch")
    caddr,opcode,_=next(op for op in wrapper if op[2].startswith("call "))
    patch=bytearray(opcode)
    pack_into("<i",patch,1,resolved[symbol(47)]-caddr-5)
    refuse("redirect",lambda:check_image(changed(caddr,patch)),"direct destination")
    body=groups[symbol(46)]
    call_ix=next(i for i,(pc,raw,k) in enumerate(body) if k.endswith("<"+symbol(0)+">"))
    arg,raw,cmd=body[call_ix-4]
    need(cmd.startswith("mov rax,QWORD PTR [rbp-"),"staging mutation")
    patch=bytearray(raw)
    patch[-4]^=8
    refuse("wrong_argument",lambda:check_ops(changed(arg,patch),"argument"),"private staging")
    skip,raw,cmd=body[next(i for i,(_,_,k) in enumerate(body) if "<memcpy@" in k)-7]
    need(cmd.startswith("je "),"bulk mutation")
    patch=bytearray(raw)
    need(patch[:2]==b"\x0f\x84","JE")
    patch[1]=0x85
    refuse("wrong_empty_copy",lambda:check_ops(changed(skip,patch),"empty"),"import branch")
    return cases

def run(args,*,scratch=pin.HERE):
    _,original,ctrl,source=pin.setup(args)
    import abi_audit,combine,compose,elfcheck
    from hepta import hia_program as core
    obj,pieces,frames,emission=object_pair(original,ctrl)
    fns=ctrl.as_dict()["functions"]
    nodes,depth=compose.size(ctrl.as_dict())
    need(elfcheck.identity()==TOOLS,"GNU tool identities")
    with TemporaryDirectory(dir=scratch) as temp:
        folder=Path(temp)
        elfcheck.publish_inputs(folder,{"program.o":obj,"visible.list":b"{ global: resume_pages; local: *; };\n"})
        command=elfcheck.FLAGS+["program.o","-lc","-o","resume.so"]
        elfcheck.tool(folder,"ld",command)
        linked=(folder/"resume.so").read_bytes()
        pin.checked(linked,IMAGE,"linked shared image")
        link,layout,resolved=elfcheck.check(linked,combine,pieces,ENTRY,set())
        groups=decode(folder,"resume.so",pieces)
        text=combine.sections(linked,3)[".text"][1]
        physical=abi_audit.run(groups,text,link["start"],layout,resolved,pieces,frames,fns)
        rejected=controls(folder,groups,pieces,linked,layout,resolved,frames,fns)
        need(elfcheck.identity()==TOOLS and (folder/"program.o").read_bytes()==obj and
             (folder/"resume.so").read_bytes()==linked,"stable tools and input")
    pin.verify()
    result=dict(schema="hia.resume-image.v1",compiler=pin.COMPILER,tools=TOOLS,dependencies=pin.PINS,
                source=sha(source),adapter=pin.ADAPTER,base=original.sha256,core=ctrl.sha256,
                canonical_bytes=len(ctrl.canonical_bytes),functions=len(fns),nodes=nodes,depth=depth,
                core_caps=dict(bytes=core.MAX_BYTES,nodes=core.MAX_NODES,functions=core.MAX_FUNCTIONS,
                               depth=core.MAX_DEPTH,blocks=core.MAX_BLOCKS),
                emit=emission,ld=command,link=link,physical=physical,static_controls=rejected,
                native_loaded=False,native_executed=False,whole_310_admitted=False)
    output=json.dumps(result,indent=2,sort_keys=True).encode()+b"\n"
    if args.export:
        need(output==(pin.HERE/"image.json").read_bytes(),"saved report")
        output={"object":obj,"image":linked,"source":source,"core":ctrl.canonical_bytes}[args.export]
    return output

if __name__=="__main__":
    p=pin.parser()
    p.add_argument("--export",choices=["object","image","source","core"])
    sys.stdout.buffer.write(run(p.parse_args()))
