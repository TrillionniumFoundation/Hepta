"""Generate four-module writers from the three inspected single-module implementations."""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from types import FunctionType

HERE=Path(__file__).resolve().parent
NATIVE=HERE.parent/"hia_records_native"
GENERATOR="d7950d6f1fc982491dde5cbb9934323cce0aae3e8643dfbc51fd18692d6dc37b"
SOURCE="58b65a2ff34eeb7bfc7986fc0d731c3c004a9d4e09dc70e91577f36bbb64289c"
WRITERS={"cpp":"bf0daed269e848cd192e946bb3a7d2b3af4a75fbdbdeefa38c90288d2fee8a44",
         "rs":"387da7b7c4dec5bf4071bfa311ed1bf3f23a7563cd6fcc5ff261b097079596a2"}


def checked(path,sha):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=sha:
        raise ValueError(path.name)
    return raw


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError("unexpected source "+old)
    return source.replace(old,new)


# Reserve four little-endian lengths. Each segment includes the original
# 0x01 success byte, even for a rank range with no definitions in that part.
WRITE="""
    if count!=4 or part!=0:
        return 4294967295
    part = 0
    out = 32
    while part<4:
        fill_range(w,0,2048,0)
        if index(s,w,part,n)==0:
            return 4294967295
        begin=out
        store(o,out,1)
        out=out+1
        if start==0:
            out=prefix(s,o,head,part,out)
        out=bodies(s,o,head+33+length_name,out,part,start,stop)
        if out==0:
            return 4294967295
        if stop==n:
            out=suffix(s,o,w,out,head,part,n)
        store_word(o,part*8,out-begin)
        part=part+1
    return out
"""


def hia(root):
    author=root/"experiments/hia_workspace_writer/generate.py"
    checked(author,GENERATOR)
    original=sys.argv
    try:
        sys.argv=[str(author),str(root)]
        lib=runpy.run_path(str(author))
    finally:
        sys.argv=original
    emit=lib["generate"]
    if emit()!=checked(author.with_name("writer.hepta"),SOURCE):
        raise ValueError("writer regeneration")
    program=lib["PROGRAM"]
    body=program[program.index("    fill_range(w,0,2048,0)"):program.index("def valid(")]
    program=once(program,body,WRITE+"\n")
    program=once(program,"head:u64,p:u64) -> u64:\n    at = 1",
                 "head:u64,p:u64,offset:u64) -> u64:\n    at = offset")
    # Use checked byte-range transfer for both labels and admitted records.
    begin=program.index("    i = 0",program.index("def move("))
    program=once(program,program[begin:program.index("def label(")],
                 "    transfer(o,s,out,offset,size)\n    return out+size\n\n")
    # Skip eight absent edges only within the current graph row.
    begin=program.index("            edge = byte(")
    old=program[begin:program.index("        i = i+1",begin)]
    program=once(program,old,"""            if j+8<=n and load_word(s,24+n*40+n*i+j)==0:
                j=j+8
            else:
"""+''.join("    "+line for line in old.splitlines(keepends=True)))

    class Range(lib["Builder"]):
        def expr(self,expr):
            if isinstance(expr,ast.Call) and expr.func.id=="transfer":
                dst,src,*indices=[self.expr(x) for x in expr.args]
                return self.op("buffer.copy_range",[dst,src,*[self.cast(v,"usize") for v in indices]])
            return super().expr(expr)

    return FunctionType(emit.__code__,dict(emit.__globals__,PROGRAM=program,Builder=Range))()


def cpp():
    text=checked(NATIVE/"writer.cpp",WRITERS["cpp"]).decode()
    text=once(text,"// One complete binary frame in, one workspace segment out.",
              "// One rank range in, four length-prefixed module responses out.")
    text=once(text,"std::size_t write_segment(std::size_t size) {",
              "std::size_t write_segment(std::size_t size, std::uint64_t part, std::size_t offset) {")
    text=once(text,"const auto part=word(head),start=", "if (count!=4 || word(head)!=0) return 0;\n    const auto start=")
    text=once(text,"    Buffer out;", "    Buffer out{output+offset};")
    text=once(text,"    const auto length=write_segment(size);","""    std::size_t length=32;
    for (std::uint64_t part=0;part<4;++part) {
        const auto begin=length;
        length=write_segment(size,part,begin);
        if (length<=begin || length>sizeof(output)) return 2;
        const std::uint64_t width=length-begin;
        std::memcpy(output+part*8,&width,sizeof(width));
    }""")
    return text.encode()


def rust():
    text=checked(NATIVE/"writer.rs",WRITERS["rs"]).decode()
    text=once(text,"// One workspace segment from an already partitioned assembly program.",
              "// One rank range in, four length-prefixed module responses out.")
    text=once(text,"fn segment(raw: &[u8]) -> Option<Vec<u8>> {",
              "fn append(raw: &[u8], part: usize, out: &mut Vec<u8>) -> Option<()> {")
    text=once(text,"    let part = word(raw,header)?;",
              "    if count!=4 || word(raw,header)?!=0 { return None; }")
    text=once(text,"    let mut out=Vec::with_capacity(raw.len()+16384);\n","")
    text=text.replace("&mut out,","out,")
    text=once(text,"    (out.len()<=1048576).then_some(out)","""    (out.len()<=1048576).then_some(())
}

fn segment(raw: &[u8]) -> Option<Vec<u8>> {
    let mut out=Vec::with_capacity(raw.len()+65536);
    out.resize(32,0);
    for part in 0..4 {
        let start=out.len();
        append(raw,part,&mut out)?;
        let width=(out.len()-start) as u64;
        out[part*8..part*8+8].copy_from_slice(&width.to_le_bytes());
    }
    Some(out)""")
    return text.encode()


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    sys.stdout.buffer.write({"hia":lambda:hia(root),"cpp":cpp,"rust":rust}[sys.argv[2]]())
