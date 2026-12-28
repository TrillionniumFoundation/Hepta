"""Author the HIA request framer and bounded native filters."""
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

    init=[sizes["namespace"]]
    commit=[sizes[k] for k in ("writer","stager","producer")]
    label=b"component_image"
    for tag,spec,prefix in (("I",init,b"HIALPK01"+words(*init)),
                            ("B",commit,b"HIA3PK01"+words(*commit)),
                            ("E",[sizes["cost"]],b"HIAEMB01"+words(len(label),sizes["cost"],0)+label)):
        n=sum(spec)
        branch(tag,n)
        put(0,prefix)
        program+=f"        return move(s,o,1,{len(prefix)},{n})\n"

    objects=[1976,992,47352]
    sources=[line.split()[0] for line in (HERE/"inputs.sha256").read_text().splitlines()
             if "hia_sqlite_component_" in line]
    digests=["5de417f5a462d05c140659c57d2c8dbe35b5a3fbc3207b9c6b09ba92cbea0be6",
             "85482cac9fae7fa13209cdcfb1d24f0399850f002b0ffc039b8e271907351b94"]
    for i,size in enumerate(objects[:2]):
        branch(str(i),0)
        put(0,words(i))
        program+="        return 8\n"
        branch("ST"[i],72+size)
        header=bytes.fromhex(sources[i]+digests[i])+words(size)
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


if __name__=="__main__":
    out=Path(sys.argv[2])
    (out/"companion.hepta").write_bytes(generate())
    for name,limits in {"packer":(1<<20,1<<20),"link":(8<<20,16<<20),
                         "adapter":(65608,4096)}.items():
        tools["BUDGETS"][name]=limits
        (out/(name+"_filter.hepta")).write_bytes(tools["filter_program"](name))
