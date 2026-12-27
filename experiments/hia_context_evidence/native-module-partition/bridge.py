"""Pinned authoring adapter. Only the two verified metadata controllers enter a Core VM."""
from pathlib import Path
from struct import pack,pack_into,unpack_from
from hashlib import sha256
import json,sys,argparse

HERE=Path(__file__).resolve().parent
PREVIOUS="c03f4916cfef50aafb00a2aad01ee9c08e003c2e32a47eae6b8e519f7146498c"
KERNEL="94ba9a73c9d627b40223a388646542d05e1ac4b67ebee57cf939170615c38625"
LIMIT=10_000_000
HEAP=16<<20

def need(x,msg):
    if not x:
        raise ValueError(msg)

def sha(data):
    return sha256(data).hexdigest()

def pretty(x):
    return (json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

def setup():
    need(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument("--fixups-dir",type=Path,default=HERE.parent/"native-module-call-fixups")
    opts,rest=parser.parse_known_args()
    folder=opts.fixups_dir.resolve(strict=True)
    record=(folder/"SHA256SUMS").read_bytes()
    need(sha(record)==PREVIOUS,"previous inventory")
    for row in record.decode().splitlines():
        key,name=row.split("  ")
        path=folder/name
        need(path.resolve()==path and sha(path.read_bytes())==key,"previous source")
    sys.path.insert(0,str(folder))
    sys.argv[1:]=rest
    import material
    args,c,prior,reference=material.setup()
    previous=json.loads((folder/"direct.json").read_bytes())
    from hepta import hia_program as core
    need((core.MAX_NODES,core.MAX_FUNCTIONS,core.MAX_BLOCKS,core.MAX_BYTES,core.MAX_DEPTH)==
         (262144,1024,4096,8388608,64),"unchanged hard caps")
    return args,c,prior,reference,previous

def kernel():
    import authoring,compose
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    src=(HERE/"partition.hepta").read_bytes()
    need(src==authoring.build(),"same HIA")
    ctrl=assemble_program(src)
    need(ctrl.sha256==KERNEL==verify_program(ctrl.canonical_bytes).sha256,"approved controller")
    doc=ctrl.as_dict()
    return ctrl,dict(sha256=ctrl.sha256,source=sha(src),functions=len(doc["functions"]),
                     nodes=compose.size(doc)[0],core_bytes=len(ctrl.canonical_bytes))

def invoke(ctrl,name,bufs,mutable):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    need(ctrl.sha256==KERNEL and name in ("split","accept"),"metadata gate")
    vm=_Machine(ctrl,LIMIT,HEAP,None,256)
    roots=tuple(_Owner(-1-i,bytearray(buf)) for i,buf in enumerate(bufs))
    views=[_View(root,i in mutable) for i,root in enumerate(roots)]
    values=vm.invoke(vm.functions[name],views)
    report=vm.report(name,"returned",values,external_roots=roots)
    result=[bytes(k.data) for k in roots]
    need(len(values)==1 and all(root.active and root.parent is roots[i] and root.mutable==(i in mutable)
             and (i in mutable or result[i]==bufs[i]) for i,root in enumerate(views))
             and not vm.owners and not vm.chains and vm.loans_started==vm.loans_ended==0,"VM invariant")
    return values[0],result,report["steps"]

def q(data,pos):
    return unpack_from("<Q",data,pos)[0]

def split(ctrl,h,src,limits=(4<<20,4<<20)):
    data=[h,src,b"\xa1"*131072,b"\xb2"*limits[0],b"\xc3"*limits[1]]
    status,(_,_,w,l,r),steps=invoke(ctrl,"split",data,{2,3,4})
    n,m=q(w,56),q(w,64)
    if status:
        need(l==data[3] and r==data[4],"no publication on refusal")
        return status,w,[],steps
    need(n<=len(l) and m<=len(r) and l[n:]==data[3][n:] and r[m:]==data[4][m:],"output extent")
    return status,w,[l[:n],r[:m]],steps

def accept(ctrl,h,w,b):
    status,out,steps=invoke(ctrl,"accept",[h,w,b],{1})
    need(out[1]==w,"unchanged scratch")
    return status,steps

TYPES=("bool","u8","u32","u64","usize","readbuf","mutbuf")
EFFECTS=("alloc","read","write","trap")

def signature(args,ret):
    need(len(args)<=14 and len(ret)==1 and ret[0] in TYPES[:5],"ABI subset")
    return len(args)+sum((1+TYPES.index(t))<<(4+i*4) for i,t in enumerate([*ret,*args]))

def declared(f):
    return signature([p["type"] for p in f["params"]],f["returns"])

def mask(eff):
    need(len(set(eff))==len(eff),"distinct effects")
    return sum(1<<EFFECTS.index(x) for x in eff)

def intrinsic(op):
    tag=op["op"]
    if tag.startswith("buffer.load"):
        return 10
    if tag.startswith("buffer.store") or tag=="buffer.fill_range":
        return 12
    if tag=="buffer.copy_range":
        return 14
    if tag=="buffer.new":
        return 9
    if tag=="owner.drop":
        return 1
    if tag.endswith(".checked") or op["attrs"].get("mode")=="checked":
        return 8
    return 0

def facts(doc):
    import compose,model
    fs=doc["functions"]
    byname={f["name"]:i for i,f in enumerate(fs)}
    need(len(fs)==len(byname)<=320,"unique definitions")
    ranks={n:k for k,n in enumerate(sorted(byname))}
    data=bytearray(65536)
    edges=[]
    off=14
    src=model.wire(doc)
    for i,f in enumerate(fs):
        model.interface(f)
        blob=model.wire(f)
        need(src[off:off+len(blob)]==blob,"source index")
        tail=blob.rindex(b',"effects":')
        ent=blob.index(b',"entry":',tail)+9
        par=blob.index(b',"params":',tail)+10
        e,p=(model.wire(f[k]) for k in ("entry","params"))
        need(blob[ent:ent+len(e)]==e and blob[par:par+len(p)]==p,"typed canonical spans")
        first=len(edges)
        direct=0
        for block in f["blocks"]:
            env={v["name"]:v["type"] for v in block["params"]}
            for op in block["ops"]:
                direct|=intrinsic(op)
                if op["op"]=="call":
                    args=[env[x] for x in op["args"]]
                    result=[out["type"] for out in op["out"]]
                    target=byname[op["attrs"]["function"]]
                    edges.append((target,signature(args,result)))
                env.update({v["name"]:v["type"] for v in op["out"]})
        row=128+192*i
        pack_into("<14Q",data,row,off,len(blob),compose.size(f)[0],first,len(edges)-first,
                declared(f),mask(f["effects"]),direct,ranks[f["name"]],off+tail,off+ent,len(e),off+par,len(p))
        data[row+112:row+144]=identity(doc,f)
        data[row+144:row+176]=identity(doc,compose.witness(f))
        off+=len(blob)+1
    pack_into("<4Q",data,0,len(fs),len(edges),off-1,len(src))
    for target,sig in edges:
        data.extend(pack("<2Q",target,sig))
    return bytes(data)

def identity(doc,f):
    from model import wire
    # Bind all program envelope fields as well as this particular body.
    return sha256(wire(dict(doc,functions=[f]))).digest()


def receipt(doc,verified):
    """Construct only from actual independently verified canonical page definitions."""
    table={f["name"]:i for i,f in enumerate(doc["functions"])}
    groups=[v.as_dict() for v in verified]
    out=bytearray(pack("<2Q",*(len(g["functions"]) for g in groups)))
    for group in groups:
        for f in group["functions"]:
            role=int(len(f["blocks"])==1 and f["blocks"][0]["term"]["op"]=="trap")
            out.extend(pack("<4Q",table.get(f["name"],len(table)),role,declared(f),mask(f["effects"])))
            out.extend(identity(group,f))
    return bytes(out)
