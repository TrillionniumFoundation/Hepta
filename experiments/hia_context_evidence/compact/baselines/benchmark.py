"""Six fixed SysV selectors. No native benchmark execution without --run."""
import argparse
from collections import Counter
from hashlib import sha256, sha512
import json
import os
from pathlib import Path
import platform
from statistics import median
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
MAX = (1 << 64) - 1
PINS = {
    "original": ("ab1dd7efc6f268707d661f4842360fa39a224bdec5cdb6aa19b5195c9233ed05",
                 "48919946ef8579e984dc1e3233821ff3163a97b1c0637bccd05d0e7256de4d4f", 1624, 968, 869),
    "short": ("8ce9545bf7fb6a6d997805f777b65e279eb33933f58ea86275ef9446c323261f",
              "90bf55ee18ee8cdf2b3184f381df2c421bcb83d43dd969a53b30ae307c877d15", 1448, 792, 693),
}
SHORT_SOURCE = "365aa02edf042df0aa938bc95fd3d6f552c9cc7b3639169aa4cf706361713c61"
CORPUS_PIN = "cf75388dc1258ec6dc51b874c64afd573ebc05667556a9e1ccae8cc702307578"
FLAGS = ["-std=gnu11", "-O3", "-Wall", "-Wextra", "-Werror", "-Wpedantic", "-fno-lto",
         "-fno-pie", "-no-pie", "-Wl,-z,relro,-z,now,-z,noexecstack", "-Wl,--build-id=none"]
CPUS, ROUNDS, WARM, ROWS, PASSES = (1, 8), 30, 4, 4096, 512
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def oracle(words):
    d, p, l, pc, lc, g = words
    if not (0 < g <= d < MAX):
        return 0
    eligible = [(base + charge, choice) for choice, base, charge in ((1, p, pc), (2, l, lc))
                if 0 < base < MAX and charge < MAX and base + charge + g <= d]
    if not eligible or (len(eligible) == 2 and eligible[0][0] == eligible[1][0]):
        return 0
    return min(eligible)[1]


def corpus():
    cases = [
        (100, 40, 60, 2, 2, 5), (100, 60, 40, 2, 2, 5), (100, 30, 40, 10, 0, 20),
        (100, 80, 81, 0, 0, 20), (100, 81, 82, 0, 0, 20), (0, 1, 2, 0, 0, 1),
        (MAX, 1, 2, 0, 0, 1), (10, 1, 2, 0, 0, 0), (10, 1, 2, 0, 0, 11),
        (10, 1, 2, 0, 0, 10), (10, 0, 2, 0, 0, 1), (10, 1, 0, 0, 0, 1),
        (MAX-1, MAX-2, MAX, 0, 0, 1), (MAX-1, MAX, MAX-2, 0, 0, 1),
        (100, MAX-1, 9, 3, 0, 1), (100, 9, MAX-1, 0, 3, 1),
        (100, 1, 9, MAX, 0, 1), (100, 9, 1, 0, MAX, 1), (MAX,)*6, (0,)*6,
    ]
    edges = [0, 1, 2, 3, 2**32-1, 2**32, 2**63-1, 2**63, MAX-2, MAX-1, MAX]
    for i in range(len(cases), ROWS):
        raw = sha512(b"hia-frozen-selector-v1/" + i.to_bytes(4, "little")).digest()
        a, b, c, d, e, f = struct.unpack_from("<6Q", raw)
        k = i % 8
        if k == 0:
            row = (a, b, c, d, e, f)
        elif k == 1:
            row = tuple(edges[x % len(edges)] for x in (a,b,c,d,e,f))
        elif k in (2, 3):
            low, high = 1+b%35000, 50000+c%30000
            row = (100000+a%50000, low if k == 2 else high, high if k == 2 else low,
                   d%10000, e%10000, 1+f%12000)
        elif k == 4:
            row = (100000, 1+b%75000, 1+c%75000, d%20000, e%20000, 1+f%100000)
        elif k == 5:
            row = (100000, 1+b%40000, 1+b%40000, d%5000, d%5000, 1+f%50000)
        elif k == 6:
            row = (MAX-1, MAX-b%5000, 1+c%50000, 6000+d%10000, e%10000, 1+f%20000)
        else:
            row = (MAX-1, 1+b%50000, MAX-c%5000, d%10000, 6000+e%10000, 1+f%20000)
        cases.append(row)
    results = [oracle(c) for c in cases]
    raw = b"".join(struct.pack("<7Q", *c, r) for c, r in zip(cases, results, strict=True))
    weighted = sum((i+1)*v for i, v in enumerate(results))
    return raw, {"sha256": digest(raw), "rows": ROWS, "unique_rows": len(set(cases)),
                 "decisions": {str(k):v for k,v in sorted(Counter(results).items())},
                 "weighted_checksum": weighted * PASSES}


def check_entry(text, offset):
    # Six integer-register copies, a local body call and a u64 return.
    expected = bytes.fromhex("554889e54881eca00000004889f848898560ffffff4889f048898570ffffff4889d048898580ffffff"
                             "4889c848898590ffffff4c89c0488985a0ffffff4c89c8488985b0ffffff488dbd60ffffff488db5c0ffffffe8")
    expected += struct.pack("<i", -(offset + 90)) + bytes.fromhex("488b85c0ffffffc9c3")
    require(text[offset:] == expected, "SysV wrapper or call target differs")


def validate(raw, name):
    obj_sha, text_sha, size, n, off = PINS[name]
    require(len(raw) == size and digest(raw) == obj_sha, "object pin")
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    require(h[:6] == (b"\x7fELF\x02\x01\x01"+bytes(9),1,62,1,0,0)
            and h[7:] == (0,64,0,0,64,7,4) and h[6]+7*64 == size, "ET_REL profile")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, h[6]+i*64) for i in range(7)]
    def data(i):
        row = sections[i]
        return raw[row[4]:row[4]+row[5]]
    names = [data(4)[s[0]:].split(b"\0",1)[0] for s in sections]
    require(names == [b"",b".text",b".symtab",b".strtab",b".shstrtab",b".note.GNU-stack",b".rela.text"]
            and [s[2] for s in sections] == [0,6,0,0,0,0,0] and sections[1][1:6] == (1,6,0,64,n)
            and sections[6][5] == 0 and sections[5][5] == 0, "single nonwritable .text, no relocations")
    require(len(data(2)) == 72 and data(3) == b"\0choose\0" and
            struct.unpack_from("<IBBHQQ",data(2),48) == (1,18,0,1,off,99), "export")
    text = data(1)
    require(digest(text) == text_sha, "text pin")
    check_entry(text, off)
    return text


def inputs(root, local):
    require(digest((root/"compact/choose_short.hepta").read_bytes()) == SHORT_SOURCE, "candidate source")
    arrays, info = {}, {}
    for name, relative in (("original","selector/selector.json"), ("short","compact/object.json")):
        record = json.loads((root/relative).read_bytes())
        obj = bytes.fromhex(record["object_hex"])
        arrays[name] = text = validate(obj, name)
        require(record["object"] == digest(obj) and record["size"] == len(obj), "recorded object")
        if name == "original":
            require(record["status"] == "PASS" and record["linked_text"] ==
                    {"bytes": len(text), "sha256": digest(text)}, "original text")
        elif local is not None:
            require(local.read_bytes() == obj, "local object differs")
        info[name] = {"object_sha256":digest(obj),"text_sha256":digest(text),"text_bytes":len(text),
                      "entry":PINS[name][4],"object_bytes":len(obj)}
        # Static controls. Changed bytes never reach the native runner.
        bad = bytearray(obj)
        bad[64] ^= 1
        for test in (lambda: validate(bad, name), lambda: check_entry(text, PINS[name][4]+1)):
            try:
                test()
            except ValueError:
                continue
            raise ValueError("negative static control failed")
    return arrays, info


REFERENCES = {
    "rust_checked":(100,"e4a666c5d2c174d7ab41c62c012a01ad353f7a7ba3fb290be0a0f216ef2852e4"),
    "rust_mask":(95,"a5885818c6737392b3b956bfd7e90be911546136efac4621d31d73f71e7de726"),
    "cpp_checked":(163,"5469da6e7ec0b020b1ed0c87907e2cdc1816eb0a9ea779135edfbc3029189825"),
    "cpp_mask":(114,"ffc37d5793284b83c0930ac572c4671954674c1d524faf5227ec4f1096825061"),
}
SOURCES = {
    "reference.rs":"33bfe87f07f11d6a32e65ce1fe2851c89b41f0242f8e0feb6cbd175f2b2e2b72",
    "reference.cpp":"54cda905f3757d29b3994e352b59b492f8317537333f3182c8f1b1719503b315",
}
RUST = ["--edition=2021","--emit=obj","--crate-type","lib","-C","opt-level=3",
        "-C","target-cpu=x86-64","-C","panic=abort","-C","debuginfo=0","-C","codegen-units=1"]
CPP = ["-std=c++17","-O3","-march=x86-64","-ffunction-sections","-fno-lto",
       "-Wall","-Wextra","-Werror","-c"]
NAMES = list(PINS)+list(REFERENCES)
BASE = [0,1,5,2,4,3]


def ref_text(raw, name):
    """Extract a complete relocation-free reviewed function from a new object."""
    h = struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    require(h[0][:7]==b"\x7fELF\x02\x01\x01" and h[1:6]==(1,62,1,0,0)
            and h[11]==64 and 0<h[12]<100 and h[13]<h[12], "ELF64 x86-64 ET_REL")
    sections = [struct.unpack_from("<IIQQQQIIQQ",raw,h[6]+64*i) for i in range(h[12])]
    def data(i):
        row = sections[i]
        return raw[row[4]:row[4]+row[5]]
    labels = [data(h[13])[s[0]:].split(b"\0",1)[0].decode() for s in sections]
    idx, = [i for i,label in enumerate(labels) if label==".text."+name]
    need = REFERENCES[name]
    require(sections[idx][1:4]==(1,6,0) and sections[idx][5]==need[0]
            and not any(s[1] in (4,9) and s[7]==idx and s[5] for s in sections), "text extent or relocations")
    table = labels.index(".symtab")
    symbols, strings = data(table), data(sections[table][6])
    entries = [struct.unpack_from("<IBBHQQ",symbols,i) for i in range(0,len(symbols),24)]
    sym, = [s for s in entries if strings[s[0]:].split(b"\0",1)[0]==name.encode()]
    require(sym[1:]==(18,0,idx,0,need[0]) and digest(data(idx))==need[1], "reviewed code changed")
    return data(idx)


def frame(arrays, checksum):
    rows = [f"#define {key} {value}" for key,value in (
        ("ROWS",ROWS),("PASSES",PASSES),("ROUNDS",ROUNDS),("WARM",WARM),
        ("ARMS",len(NAMES)),("EXPECTED",f"UINT64_C({checksum})"))]
    for i,name in enumerate(NAMES):
        body = ",".join(str(x) for x in arrays[name])
        rows.append(f"static const unsigned char body{i}[] = {{{body}}};")
    for field, seq in (
            ("unsigned char *const code",[f"body{i}" for i in range(len(NAMES))]),
            ("size_t length",[f"sizeof(body{i})" for i in range(len(NAMES))]),
            ("size_t entry_offset",[str(PINS[n][4]) if n in PINS else '0' for n in NAMES])):
        rows.append("static const "+field+"[ARMS] = {"+",".join(seq)+"};")
    return ("\n".join(rows)+"\n").encode()


def summarize(cpu, rows, expected):
    require(len(rows)==ROUNDS*len(NAMES), "all six per round")
    elapsed = {n:[] for n in NAMES}
    order = BASE if cpu==1 else BASE[::-1]
    for i,row in enumerate(rows):
        require(type(row) is list and len(row)==5 and all(type(x) is int for x in row),"row")
        r,slot = divmod(i,6)
        j = (r+order[slot])%6
        require(row[:3]==[r,slot,j] and row[3]>0 and row[4]==expected,"order or checksum")
        elapsed[NAMES[j]].append(row[3])
    def spread(numbers):
        m = median(numbers)
        return {"median":m,"mad":median(abs(x-m) for x in numbers),
                "q1":sorted(numbers)[7],"q3":sorted(numbers)[22]}
    ns = {key:spread([x/(ROWS*PASSES) for x in series]) for key,series in elapsed.items()}
    ref = elapsed["short"]
    ratios = {}
    for key,series in elapsed.items():
        if key=="short":
            continue
        pairs = [a/b for a,b in zip(ref,series,strict=True)]
        ratios[key] = dict(spread(pairs), short_wins=sum(x<1 for x in pairs))
    return {"cpu":cpu,"ns_per_call":ns,"short_divided_by_other":ratios,"rounds":rows}


def run(args):
    require(platform.system()=="Linux" and platform.machine()=="x86_64" and sys.byteorder=="little",
            "Linux x86-64 required")
    arrays, info = inputs(args.evidence_root,args.local_short)
    stream, workload = corpus()
    require(digest(stream)==CORPUS_PIN and workload["unique_rows"]==ROWS,"corpus")
    expected = workload["weighted_checksum"]
    script = {f:digest((HERE/f).read_bytes()) for f in ("benchmark.py","native.c","probe.S",*SOURCES)}
    require(all(script[f]==h for f,h in SOURCES.items()),"reviewed arithmetic sources changed")
    common = {"schema":"hia.six-fixed-selector-paired-timing.v1","hia":info,"source_sha256":SHORT_SOURCE,
              "references":{n:{"text_bytes":v[0],"text_sha256":v[1]} for n,v in REFERENCES.items()},
              "files":script,"workload":workload,"cpus":list(CPUS),"names":NAMES,"base_order":BASE,
              "rounds_per_cpu":ROUNDS,"untimed_warm_rounds_per_cpu":WARM,"passes_per_batch":PASSES,
              "calls_per_batch":ROWS*PASSES,"clock":"CLOCK_MONOTONIC_RAW",
              "flags":{"rustc":RUST,"g++":CPP,"cc":FLAGS},
              "row_fields":["round","position","arm_index","batch_ns","weighted_sum"],
              "static_controls":{"changed_hia_objects_rejected":2,"wrong_entries_rejected":2},
              "production_activated":False,"automatic_adoption":False}
    if args.review:
        record = json.loads(args.review.read_bytes())
        require(all(record[k]==v for k,v in common.items()) and record["status"]=="MEASURED"
                and record["expected_value_control_refused"] is True,"evidence pin")
        for cpu,result in zip(CPUS,record["results"],strict=True):
            require(result==summarize(cpu,result["rounds"],expected),"summary")
        return {"status":"REVIEWED_RAW_ROUNDS","rounds":2*ROUNDS,"batches":2*ROUNDS*len(NAMES),
                "native_executions":0}
    with TemporaryDirectory(prefix="hia-six-") as d:
        tmp = Path(d)
        for f in ("native.c","probe.S",*SOURCES):
            source = (HERE/f).read_bytes()
            require(digest(source)==script[f],"source custody")
            (tmp/f).write_bytes(source)
        def cmd(argv, **kwargs):
            return subprocess.run(argv,cwd=tmp,env=ENV,capture_output=True,timeout=100,**kwargs)
        cc, cpp, rust = "/usr/bin/cc", "/usr/bin/g++", str(args.rustc.absolute())
        versions = {name:cmd([exe,"--version"]).stdout.decode().splitlines()[0]
                    for name,exe in (("cc",cc),("g++",cpp),("rustc",rust))}
        require(versions["rustc"].startswith("rustc 1.95.0 ") and
                cmd([cpp,"-dumpfullversion"]).stdout.strip()==b"14.2.0","toolchain differs")
        common["versions"] = versions
        common["compiler_sha256"] = {name:digest(Path(exe).read_bytes())
            for name,exe in (("cc",cc),("g++",cpp),("rustc",rust))}
        common["reference_objects"] = {}
        for lang,compiler,flags,source in (("rust",rust,RUST,"reference.rs"),("cpp",cpp,CPP,"reference.cpp")):
            filename = lang+".o"
            proc = cmd([compiler,*flags,source,"-o",filename])
            require(proc.returncode==0,proc.stderr.decode())
            obj = (tmp/filename).read_bytes()
            common["reference_objects"][lang]=digest(obj)
            for name in REFERENCES:
                if name.startswith(lang+"_"):
                    arrays[name]=ref_text(obj,name)
        header = frame(arrays,expected)
        common["header_sha256"]=digest(header)
        (tmp/"frozen.h").write_bytes(header)
        proc = cmd([cc,*FLAGS,"native.c","probe.S","-o","runner"])
        require(proc.returncode==0,proc.stderr.decode())
        common["runner_sha256"]=digest((tmp/"runner").read_bytes())
        if not args.run:
            return dict(common,status="PREPARED_ONLY",native_executions=0)
        require(set(CPUS)<=os.sched_getaffinity(0),"required CPUs unavailable")
        altered = bytearray(stream)
        altered[48] ^= 1
        proc = cmd(["./runner","1"],input=altered)
        require(proc.returncode==7 and not proc.stdout and not proc.stderr,"wrong oracle control")
        common["expected_value_control_refused"]=True
        results = []
        for cpu in CPUS:
            require(digest((tmp/"runner").read_bytes())==common["runner_sha256"],"caller identity")
            proc = cmd(["./runner",str(cpu)],input=stream)
            require(proc.returncode==0 and not proc.stderr,f"CPU {cpu}, status {proc.returncode}, {proc.stderr!r}")
            rows = [list(map(int,line.split())) for line in proc.stdout.splitlines()]
            results.append(summarize(cpu,rows,expected))
        require(inputs(args.evidence_root,args.local_short)[1]==info,"object changed")
        require(all(digest((HERE/f).read_bytes())==pin for f,pin in script.items()),"script changed")
        model = next(x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                     if x.startswith("model name"))
        return dict(common,status="MEASURED",cpu_model=model,results=results,
                    checks=["single sealed RX page with identical code before and after for each arm",
                            "Python unbounded and C widened unsigned oracle",
                            "direct and SysV callee-preservation calls on every row before and after",
                            "per-batch weighted checksums and pinned CPU"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root",type=Path,default=HERE.parents[1])
    parser.add_argument("--local-short",type=Path)
    parser.add_argument("--rustc",type=Path,default=Path("/usr/bin/rustc"),
                        help="Local rustc 1.95.0 executable, no rustup wrapper")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--run",action="store_true",help="execute fixed native timing batches")
    modes.add_argument("--review",type=Path,help="recompute summaries without compilation or native calls")
    print(json.dumps(run(parser.parse_args()),indent=2,sort_keys=True))
