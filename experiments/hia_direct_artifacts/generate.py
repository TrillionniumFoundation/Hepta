"""Author the artifact publisher, capture and transport packet formats."""
from pathlib import Path
import runpy
import struct
import sys

HERE=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1]).resolve()
tools=runpy.run_path(str(ROOT/"experiments/hia_direct_bundle/author.py"))


def words(*values):
    return struct.pack("<"+"Q"*len(values),*values)


def generate():
    sizes={key:int(size) for key,path,size,pin in
           (line.split() for line in (HERE/"units.list").read_text().splitlines())}
    program="""
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) == 0 or length(s) > 1048576 or length(o) < 1048576:
        return 4294967295
    tag = byte(s,0)
"""
    def put(offset,raw):
        nonlocal program
        for i in range(0,len(raw),8):
            chunk=raw[i:i+8]
            if len(chunk)==8:
                program+=f"        store_word(o,{offset+i},{int.from_bytes(chunk,'little')})\n"
            else:
                for j,x in enumerate(chunk):
                    program+=f"        store(o,{offset+i+j},{x})\n"

    def branch(tag,n):
        nonlocal program
        program+=f"    if tag == {ord(tag)} and length(s) == {n+1}:\n"

    publication=[sizes[k] for k in ("policy","sha")]
    label=b"component_image"
    for tag,spec,prefix in (("P",publication,b"HIAPUB01"+words(*publication)),
                            ("E",[sizes["capture"]],b"HIAEMB01"+words(len(label),sizes["capture"],0)+label)):
        n=sum(spec)
        branch(tag,n)
        put(0,prefix)
        program+=f"        return move(s,o,1,{len(prefix)},{n})\n"

    objects=[2456,912,42328]
    sources={line.split()[1]:line.split()[0] for line in (HERE/"inputs.sha256").read_text().splitlines()}
    digests=["e5efc03f776727ddccad6280bf3e41aa9759ad17efe2cb0aa1e55704e8938f02",
             "548643de107354e84de8ed78351c64a9692865df8c33ffb9b477d8bf8ecfc060"]
    for i,size in enumerate(objects[:2]):
        branch(str(i+2),0)
        put(0,words(i+2))
        program+="        return 8\n"
        branch("ST"[i],72+size)
        role=("start","read")[i]
        header=bytes.fromhex(sources["tools/hia_agent_artifact_capture_"+role+".S"]+digests[i])+words(size)
        for j in range(0,72,8):
            word=int.from_bytes(header[j:j+8],"little")
            program+=f"        if load_word(s,{1+j}) != {word}:\n            return 4294967295\n"
        program+=f"        return move(s,o,73,0,{size})\n"

    branch("L",sum(objects))
    put(0,b"HIALNK01"+words(3,6,0)+b"_start")
    src=1
    dest=38
    for n in objects:
        put(dest,words(n))
        program+=f"        end = move(s,o,{src},{dest+8},{n})\n"
        src+=n
        dest+=8+n
    program+="        return end\n    return 4294967295\n"
    return tools["assembly"](program+tools["COPY"],"selfhost_exec")


def helper():
    pins=[bytes.fromhex(x) for x in (
        "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9",
        "79cae843c3fa7080805b283be88eacaa9ef3cd735614aaa5cbfc6b31a9ec3997",
        "e418b275005ab2a48a582c1ef3d67d31cefad32d41317ba0e675923442482af4")]
    return manifest(b"worker-request",pins)


def manifest(role,pins):
    if role not in (b"worker-request",b"agent-store-transport") or len(pins)!=3 or any(len(p)!=32 for p in pins):
        raise ValueError("invalid manifest profile")
    template=[b'{\n  "compiler_sha256": "',
              b'",\n  "image_path": "'+role+b'.image.bin",\n  "image_sha256": "',
              b'",\n  "schema": "hepta.hia.'+role+b'-native.v1",\n  "source_sha256": "',
              b'"\n}\n']
    extent=sum(map(len,template))+192
    program=f"""
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 96 or length(o) < {extent}:
        return 4294967295
"""
    offset=0
    for i,raw in enumerate(template):
        if i<3:
            for j in range(0,32,8):
                n=int.from_bytes(pins[i][j:j+8],"little")
                program+=f"    if load_word(s,{i*32+j}) != {n}:\n        return 4294967295\n"
    for i,raw in enumerate(template):
        for j in range(0,len(raw),8):
            word=raw[j:j+8]
            if len(word)==8:
                program+=f"    store_word(o,{offset+j},{int.from_bytes(word,'little')})\n"
            else:
                for k,v in enumerate(word):
                    program+=f"    store(o,{offset+j+k},{v})\n"
        offset+=len(raw)
        if i<3:
            program+=f"    nextpos = encode(s,o,{i*32},{offset})\n"
            offset+=64
    if offset!=extent:
        raise ValueError("manifest extent")
    program+=f"""    return {extent}

def encode(s:readbuf,o:mutbuf,pos:u64,at:u64) -> u64:
    i = 0
    while i < 32:
        b = byte(s,pos+i)
        store(o,at+i*2,digit(b >> 4))
        store(o,at+i*2+1,digit(b & 15))
        i = i+1
    return at+64

def digit(x:u64) -> u64:
    if x < 10:
        return 48+x
    return 87+x
"""
    return tools["assembly"](program,"selfhost_exec")


if __name__=="__main__":
    out=Path(sys.argv[2])
    (out/"artifact_frame.hepta").write_bytes(generate())
    (out/"helper.hepta").write_bytes(helper())
