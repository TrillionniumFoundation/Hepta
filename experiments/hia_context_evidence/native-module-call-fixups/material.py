"""Build the two approved donors. Oracle linkage is separate from admission metadata."""
from pathlib import Path
from hashlib import sha256
from struct import pack_into,iter_unpack
import argparse
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
PIN="f69663b789392146cbb498972f0864ad8dd14fde44338cb55f8a194a23f3211e"
MAGIC=int.from_bytes(b"HIAFIX01","little")


def need(test,why):
    if not test:
        raise ValueError(why)


def sha(raw):
    return sha256(raw).hexdigest()


def pretty(doc):
    return (json.dumps(doc,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()


def setup():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--link-dir",type=Path,default=HERE.parent/"native-module-composed-link")
    opt,rest=p.parse_known_args()
    folder=opt.link_dir.resolve(strict=True)
    inventory=(folder/"SHA256SUMS").read_bytes()
    need(sha(inventory)==PIN,"link inventory")
    for line in inventory.decode().splitlines():
        pin,name=line.split("  ")
        path=folder/name
        need(path.resolve()==path and sha(path.read_bytes())==pin,"link source")
    sys.path.insert(0,str(folder))
    import inputs
    sys.argv[1:]=rest
    args,c,prior=inputs.context()
    need(not args.inventory_only,"no partial run")
    return args,c,prior,json.loads((folder/"observed.json").read_bytes())["records"]


def manifest(donor,docs,sizes,elf,entry,addresses):
    """Logical identities, source inventory and target ABI only.

    No merged text positions, sorted symbol IDs, output words, rebased calls,
    PC-relative values, ELF section offsets, payload bytes or scratch contents.
    """
    import plan
    bodies=[f["name"] for d,n in zip(docs,sizes,strict=True) for f in d["functions"][:n]]
    positions={name:i for i,name in enumerate(bodies)}
    wrappers=[f["name"] for d,n,img in zip(docs,sizes,donor,strict=True)
              for f in d["functions"][:n] if f["name"] in img.exports]
    need(len(set(wrappers))==len(wrappers) and wrappers[0]==entry,"wrapper order")
    externals=sorted(addresses)
    names=[plan.symbol(i) for i in range(len(bodies))]+wrappers+externals
    ids={k:i for i,k in enumerate(names)}
    need(len(names)==len(ids)<=384 and len(externals)==5,"name set")
    auth=bytearray(196608)
    def put(at,*words):
        pack_into("<"+"Q"*len(words),auth,at,*words)
    put(0,MAGIC,*sizes,len(wrappers),len(externals),4192)
    for rank,label in enumerate(sorted(names)):
        offset=32768+rank*80
        b=label.encode("ascii")
        need(0<len(b)<=55,"name")
        put(offset,ids[label],len(b),addresses.get(label,0))
        auth[offset+24:offset+24+len(b)]=b
    stats=[]
    for page,(image,doc,n) in enumerate(zip(donor,docs,sizes,strict=True)):
        base=(128,16384)[page]
        rows=doc["functions"]
        labels={plan.symbol(i):positions[f["name"]] for i,f in enumerate(rows)}
        sec=elf.sections(image.object_bytes,1)
        strings=sec[".strtab"][1]
        table={}
        symbols=[]
        defined=[]
        for i,(off,kind,vis,ix,pos,length) in enumerate(iter_unpack("<IBBHQQ",sec[".symtab"][1])):
            symbols.append(i)
            if i<2:
                continue
            label=strings[off:strings.index(0,off)].decode()
            goal=labels[label] if label in labels else ids[label]
            table[i]=goal
            put(base+64+8*i,goal)
            if ix:
                defined.append((pos,length,i,label))
        rel=list(iter_unpack("<QQq",sec[".rela.text"][1]))
        need(len(rel)<=4096 and len(symbols)<=400 and len(defined)<=384,"finite donor")
        put(base,len(defined),len(symbols),len(rel),len(rows))
        for ix,(off,info,addend) in enumerate(rel):
            put(65536+65536*page+16*ix,off,table[info>>32])
        kept=0
        j=0
        for k,(start,length,idx,label) in enumerate(sorted(defined)):
            prior=j
            while j<len(rel) and rel[j][0]<start+length:
                j+=1
            if k<len(rows):
                need(label==plan.symbol(k),"original physical order")
                role=0 if k<n else 2
            else:
                role=1 if label in {f["name"] for f in rows[:n]} else 3
            put(base+4096+24*k,idx,role,j-prior)
            if role in (0,1):
                kept+=j-prior
        need(j==len(rel),"relocation coverage")
        stats.append(dict(definitions=len(defined),symbols=len(symbols),calls=len(rel),retained=kept))
    return bytes(auth),stats


def source_objects(args,c,prior,reference):
    import inputs
    for kind,raw,pages,sizes,entry in inputs.cases(args,c,prior):
        ref=reference[kind]
        docs,rows,_=inputs.replay(raw,pages,sizes,entry,prior[kind])
        donor=[inputs.emit(p,entry if not i else None) for i,p in enumerate(pages)]
        need([d.sha256 for d in donor]==[d["object"] for d in ref["donors"]],"two pinned direct objects")
        # Trusted ABI facts are stable and independently matched to GNU ld.
        addresses={"free":4112,"abort":4128,"memset":4144,"calloc":4160,"memcpy":4176}
        auth,stats=manifest(donor,docs,sizes,c.elf,entry,addresses)
        yield kind,donor,docs,sizes,entry,rows,addresses,auth,stats
    c.parent.checkout(c.h)


def materials(args,c,prior,reference):
    import elfcheck,plan
    for kind,donor,docs,sizes,entry,rows,addresses,auth,stats in source_objects(args,c,prior,reference):
        ref=reference[kind]
        pieces,_,_=plan.gather(c.elf,donor,docs,sizes,entry,rows)
        obj,shards,reported=plan.construct(c.elf,pieces,sizes)
        need(reported==ref["relocatable"],"exact ET_REL oracle")
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            data,layout,resolved,_,link=elfcheck.link(Path(tmp),pieces,obj,shards,entry,reported["shared"],c.elf)
            need(link==ref["linked"] and all(resolved[k]==v for k,v in addresses.items()),"link oracle")
            (h,text)=c.elf.sections(data,3)[".text"]
            need(h[3]==4192 and sha(text)==ref["linked"]["paths"]["linked.so"]["text"],"linked text")
        yield kind,[auth,*[img.object_bytes for img in donor]],obj,text,stats
    c.parent.checkout(c.h)
