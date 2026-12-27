"""Compile static comparison baselines on Apple Silicon or Linux x86-64 and verify linked text."""
from pathlib import Path
from hashlib import sha256
import json
import os
import platform
import random
import struct
import subprocess
import sys
import tempfile
import zipfile
import inputs

NAME = "wsp_terminal_interval"
METHODS = [NAME, "wsp_interval_choice_a", "wsp_interval_choice_b", "rust_rule", "rust_select", "cpp_rule", "cpp_select"]
STREAMS = ["d113c5162cc53299b1748afdb0f4878a043289eb396de0d9913aa97da0f52951","e4c80752e8ff507884db970a48bfa903a87665d45961f14048cf75d7050b93fc"]


def sha(x):
    return sha256(x).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def schedule(variant, layout, seed):
    tasks = []
    rng = random.Random(333027 + 701 * seed + 101 * layout + 3 * variant)
    for _ in range(20):
        pairs = [(i, j) for i in range(5) for j in range(7)]
        rng.shuffle(pairs)
        tasks.extend(pairs)
    return tasks


def decode_run(out, live, tasks, meta):
    need(len(out) == 2*len(live)+32*700 and out.startswith(live)
         and out.endswith(live), "loaded instructions")
    rows = []
    for i, (task, method) in enumerate(tasks):
        wall, cpu, n, total = struct.unpack_from("<4Q", out, len(live)+i*32)
        row = meta[task]
        need(wall > 0 and cpu > 0 and n == row["calls"] and total == row["total"], "timed record")
        rows.append([wall, cpu])
    return rows


# Same bounded Mach-O reader as v5-arm-rust/run.py.
def macho(raw, kind, target):
    """Only accept a thin arm64 image, a single text section and the requested platform."""

    def read(fmt, pos):
        return struct.unpack_from("<" + fmt, raw, pos)

    magic, cpu, sub, filetype, ncmd, total = read("6I", 0)
    need(
        (magic, cpu, sub, filetype) == (0xFEEDFACF, 0x100000C, 0, kind)
        and 1 <= ncmd <= 128,
        "Mach header",
    )
    need(total <= len(raw) - 32, "command span")
    version = []
    text = []
    tables = []
    pos = 32
    ordinal = 0
    for _ in range(ncmd):
        cmd, size = read("2I", pos)
        need(size >= 8 and size % 8 == 0 and pos + size <= 32 + total, "command size")
        if cmd == 0x19:
            seg, base, vm, start, length, maxprot, prot, num = read("16s4Q3I", pos + 8)
            need(
                size == 72 + 80 * num
                and start + length <= len(raw)
                and (kind == 1 or prot & 6 != 6),
                "segment or W+X",
            )
            for j in range(num):
                ordinal += 1
                name, owner, addr, extent, off, align, rel, nrel, flags = read(
                    "16s16sQQ5I", pos + 72 + j * 80
                )
                if name.rstrip(b"\0") == b"__text":
                    need(
                        owner.rstrip(b"\0") == b"__TEXT"
                        and off + extent <= start + length
                        and addr - base == off - start >= 0
                        and extent % 4 == 0,
                        "text bounds",
                    )
                    if kind != 1:
                        need(
                            seg == owner and prot == 5 and addr + extent <= base + vm,
                            "RX text",
                        )
                    text.append((ordinal, addr, extent, off, nrel))
        elif cmd == 2:
            tables.append(read("4I", pos + 8))
        elif cmd == 0x32:
            version.append(read("2I", pos + 8))
        pos += size
    need(
        pos == 32 + total
        and len(text) == len(tables) == 1
        and version == [[(1, 13 << 16), (2, 16 << 16), (7, 16 << 16)][target]],
        "version/sections",
    )
    sec, addr, extent, off, nrel = text[0]
    tab, count, strings, length = tables[0]
    need(tab + count * 16 <= len(raw) and strings + length <= len(raw), "symbol bounds")
    labels = {}
    for i in range(count):
        label, ty, ix, desc, va = read("IBBHQ", tab + 16 * i)
        if ix != sec or (ty & 0x0F) != 15:
            continue
        need(label < length, "symbol name")
        end = raw.find(b"\0", strings + label, strings + length)
        need(end >= 0, "unterminated symbol")
        name = raw[strings + label : end].decode("ascii")
        if not name.startswith("_") or name == "__mh_execute_header":
            continue
        need(name not in labels and addr <= va < addr + extent, "symbol extent")
        labels[name] = off + va - addr
    return labels, off, extent, addr, nrel


def body(raw, name, target):
    labels, off, size, addr, rel = macho(raw, 1, target)
    need(
        labels == {"_" + name: off} and size > 0 and size <= 2048 and rel == 0,
        "standalone leaf",
    )
    return raw[off : off + size]



def command(args, data=None):
    p = subprocess.run(args, input=data, capture_output=True, timeout=90)
    if p.returncode:
        note = p.stderr.decode(errors="replace").replace(str(Path.cwd()), "build")[-370:]
        raise RuntimeError(f"{Path(args[0]).name} exit {p.returncode} {note}")
    return p.stdout


def stage():
    names = {"linux.o","arm.o","linux_a.o","linux_b.o","arm_a.o","arm_b.o","EDGE_DOMAIN.json","rules.rs","rules.cpp","driver.c",
             "__main__.py","inputs.py"}
    with zipfile.ZipFile(sys.argv[0]) as z:
        hashes = json.loads(z.read("manifest.json"))
        need(set(hashes)==names and len(z.namelist())==len(names)+1,"members")
        for n in sorted(names):
            raw = z.read(n)
            need(sha(raw)==hashes[n], "member "+n)
            if n in ("arm_a.o","arm_b.o","linux_a.o","linux_b.o"):
                old = NAME.encode()+b"\0"
                new = METHODS[1 if n.endswith("_a.o") else 2].encode()+b"\0"
                need(len(old)==len(new) and raw.count(old)==1 and new not in raw,"export label")
                raw = raw.replace(old,new)
            if not n.endswith(".py"):
                Path(n).write_bytes(raw)
    return hashes


def compile_bench(cc, rust):
    cpp = Path("rules.cpp").read_text()
    rs = Path("rules.rs").read_text()
    parts = [
        rs[:rs.index("#[inline]")],
        rs[:rs.index("#[no_mangle]")] + rs[rs.index("#[inline]"):],
        cpp[:cpp.index("static inline U pick")],
        cpp[:cpp.index('extern "C" U cpp_rule')] + cpp[cpp.index("static inline U pick"):],
    ]
    for name, src in zip(METHODS[3:], parts):
        is_cpp = name.startswith("cpp")
        path = name + (".cpp" if is_cpp else ".rs")
        Path(path).write_text(src)
        args = (cc + ["-std=c++17", "-c"] if is_cpp else rust)
        command(args + [path, "-o", name + ".o"])
    command(cc + ["-std=c11", "-c", "driver.c", "-o", "driver.o"])


def link(cc, layout):
    ids = ["arm","arm_a","arm_b"] + METHODS[3:]
    objects = {m:k+".o" for m,k in zip(METHODS,ids)}
    bodies = {m:body(Path(p).read_bytes(),m,0) for m,p in objects.items()}
    need([len(bodies[m]) for m in METHODS[:3]]==[100,92,92],"HIA text length")
    order = METHODS[::-1] if layout else METHODS
    name = "macbench%d" % layout
    Path("order.txt").write_text("".join("_"+m+"\n" for m in order))
    command(cc + ["-Wl,-no_deduplicate","-Wl,-order_file,order.txt"]
            + [objects[m] for m in order] + ["driver.o","-o",name])
    image = Path(name).read_bytes()
    labels,start,extent,addr,rel = macho(image,2,0)
    need(rel==0,"linked text relocations")
    positions = [labels["_"+m] for m in order]
    need(positions==sorted(positions) and len(set(positions))==7,"link order")
    offsets = {}
    for m,pos in zip(order,positions):
        offsets[m] = pos-start+addr
        need(offsets[m]%16==0,"unaligned "+m)
        need(image[pos:pos+len(bodies[m])]==bodies[m],"linked bytes "+m)
    pos = labels["_dispatch"]
    end = min([p for p in labels.values() if p>pos]+[start+extent])
    dispatch = image[pos:end]
    words = struct.unpack("<%dI"%(len(dispatch)//4),dispatch)
    need(sum((w & 0xfffffc1f)==0xd63f0000 for w in words)==1,"indirect site")
    receipt = dict(layout=layout,offsets=offsets,
                   dispatch=dispatch.hex(),code={m:b.hex() for m,b in bodies.items()},
                   text_sha256=sha(image[start:start+extent]))
    return "./"+name,bodies,receipt


def elf(raw,kind):
    need(raw[:7]==b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH",raw,16)==(kind,62),"ELF64")
    table = struct.unpack_from("<Q",raw,40)[0]
    size,count,idx = struct.unpack_from("<3H",raw,58)
    need(size==64 and 0<idx<count<=256 and table+size*count<=len(raw),"ELF sections")
    sections = [struct.unpack_from("<IIQQQQIIQQ",raw,table+size*i) for i in range(count)]
    labels = {}
    for _,ty,_,_,off,n,link,info,align,entsize in sections:
        if ty!=2:
            continue
        need(entsize==24 and off+n<=len(raw) and link<count,"ELF symbols")
        _,t,_,_,p,s,*_ = sections[link]
        need(t==3 and p+s<=len(raw),"ELF strings")
        for i in range(off,off+n,24):
            tag,fl,vis,ix,addr,length = struct.unpack_from("<IBBHQQ",raw,i)
            if fl!=18 or not ix or ix>=count:
                continue
            need(tag<s,"name")
            label = raw[p+tag:raw.index(b"\0",p+tag,p+s)].decode()
            if label not in METHODS+["dispatch"]:
                continue
            _,st,flags,start,base,extent,*_ = sections[ix]
            need(label not in labels and st==1 and flags&7==6 and base+extent<=len(raw),"RX function")
            need(0<=addr-start<=extent-length and length>0,"ELF span")
            if kind==1:
                need(not any(k in (4,9) and j==ix and n for _,k,_,_,_,n,_,j,*_ in sections),"text relocation")
            off0 = base+addr-start
            labels[label] = (addr,raw[off0:off0+length])
    return labels


def link_linux(cc,layout):
    paths = {m:m+".o" for m in METHODS}
    paths[NAME] = "linux.o"
    paths[METHODS[1]],paths[METHODS[2]] = "linux_a.o","linux_b.o"
    bodies = {}
    for m,p in paths.items():
        symbols = elf(Path(p).read_bytes(),1)
        need(list(symbols)==[m],"standalone symbol "+m)
        bodies[m] = symbols[m][1]
    need([len(bodies[m]) for m in METHODS[:3]]==[129,113,118],"HIA x64")
    order = METHODS[::-1] if layout else METHODS
    name = "interval-linux-"+str(layout)
    command(cc+["-no-pie","-Wl,-z,noexecstack,-z,now,-z,relro"]
            +[paths[m] for m in order]+["driver.o","-o",name])
    raw = Path(name).read_bytes()
    symbols = elf(raw,2)
    offsets = {m:symbols[m][0] for m in order}
    positions = list(offsets.values())
    need(positions==sorted(positions) and len(set(positions))==7 and all(x%16==0 for x in positions),"order")
    need(all(symbols[m][1]==bodies[m] for m in METHODS),"linked text")
    listing = command(["/usr/bin/objdump","-d","--disassemble=dispatch",name]).decode().splitlines()
    calls = [s for s in listing if "\tcall" in s]
    need(len(calls)==1 and "*" in calls[0],"indirect site")
    return "./"+name,bodies,dict(layout=layout,offsets=offsets,dispatch=symbols["dispatch"][1].hex(),
                                  code={m:b.hex() for m,b in bodies.items()},image_sha256=sha(raw))

def run():
    need(sys.argv[1:]==["--run"] and __debug__,"arguments")
    linux = platform.system()=="Linux" and platform.machine()=="x86_64"
    need(linux or (platform.system()=="Darwin" and platform.machine()=="arm64"),"target")
    if linux:
        core = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0,{core})
        need(os.sched_getaffinity(0)=={core},"affinity")
        cc = ["/usr/bin/gcc","-D_GNU_SOURCE","-O3","-fno-lto","-fno-pie","-g0","-falign-functions=16"]
        rust = [os.environ["RUSTC"],"--target","x86_64-unknown-linux-gnu","--edition=2021",
                "--crate-type=lib","--emit=obj","-Cpanic=abort","-Copt-level=3","-Clto=off",
                "-Cllvm-args=--align-all-functions=4","-Ccodegen-units=1","-Cdebuginfo=0"]
        versions = dict(gcc=command([cc[0],"--version"]).decode().splitlines()[0],
                        rust=command([rust[0],"--version"]).decode().strip(),core=core,
                        linux=platform.release(),python=platform.python_version(),
                        cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                                 if s.startswith("model name")))
    else:
        os.environ["MACOSX_DEPLOYMENT_TARGET"] = "13.0"
        xcrun = ["/usr/bin/xcrun","--sdk","macosx"]
        cc = ["/usr/bin/clang","-arch","arm64","-mmacosx-version-min=13.0","-isysroot",
              command(xcrun+["--show-sdk-path"]).decode().strip(),"-O3","-fno-lto","-g0",
              "-falign-functions=16"]
        rust = [os.environ["RUSTC"],"--target","aarch64-apple-darwin","--edition=2021",
                "--crate-type=lib","--emit=obj","-Cpanic=abort","-Copt-level=3","-Clto=off",
                "-Cllvm-args=--align-all-functions=4","-Ccodegen-units=1","-Cdebuginfo=0"]
        versions = dict(clang=command([cc[0],"--version"]).decode().splitlines()[0],
                        rust=command([rust[0],"--version"]).decode().strip(),
                        sdk=command(xcrun+["--show-sdk-version"]).decode().strip(),
                        macos=platform.mac_ver()[0],python=platform.python_version(),
                        cpu=command(["/usr/sbin/sysctl","-n","machdep.cpu.brand_string"]).decode().strip())
    need(versions["rust"].startswith("rustc 1.95.0 "),"rust version")
    hashes = stage()
    streams = [inputs.encode(i,"EDGE_DOMAIN.json") for i in range(2)]
    need([sha(data) for data,meta in streams]==STREAMS,"input tables")
    compile_bench(cc,rust)
    builds = [(link_linux if linux else link)(cc,l) for l in range(2)]
    trials = []
    for seed,layout in [(0,0),(1,1),(1,0),(0,1)]:
        exe,bodies,receipt = builds[layout]
        data,meta = streams[seed]
        tasks = schedule(0,layout,seed)
        lengths = struct.pack("<7I",*(len(bodies[k]) for k in METHODS))
        plan = bytes(x for pair in tasks for x in pair)
        live = b"".join(bodies[k] for k in METHODS)
        raw = command([exe],lengths+data+plan)
        rows = decode_run(raw,live,tasks,meta)
        trials.append(dict(seed=seed,layout=layout,measurements=rows,
                           schedule_sha256=sha(plan),raw_sha256=sha(raw)))
    return dict(hashes=hashes,versions=versions,builds=[b[2] for b in builds],trials=trials)


if __name__ == "__main__":
    try:
        with tempfile.TemporaryDirectory() as scratch:
            prev = Path.cwd()
            sys.argv[0] = str(Path(sys.argv[0]).resolve())
            os.chdir(scratch)
            try:
                results = run()
            finally:
                os.chdir(prev)
        print(json.dumps(results,separators=(",",":")))
    except Exception as e:
        print(json.dumps({"failure":type(e).__name__+" "+str(e)[:480]}))
        sys.exit(1)
