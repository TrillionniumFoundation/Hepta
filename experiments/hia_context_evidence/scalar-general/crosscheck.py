"""Independent arithmetic replay of the fixed corpus. No Hepta, planner or Z3 imports."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

ARGS = ("rdi","rsi","rdx","rcx","r8","r9")
ALLOWED = (*ARGS,"rax","r10","r11")
LOW = dict(zip(("edi","esi","edx","ecx","r8d","r9d","eax","r10d","r11d"),ALLOWED))
ID = r"[A-Za-z][A-Za-z0-9_]*"


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def unique(pairs):
    items = dict(pairs)
    check(len(items)==len(pairs),"duplicate key")
    return items


def parse(pattern, line):
    match = re.fullmatch(pattern,line)
    check(match is not None,"unrecognized input in fixed corpus")
    return match.groups()


def read_source(raw):
    """Intentionally narrow grammar for the literal corpus, not a general HIA frontend."""
    lines = raw.split("\n")
    schema,name = parse(rf"hia-asm\.v2 (hepta\.hia\.program\.v[89]) ({ID})",lines[0])
    func,args = parse(rf"fn ({ID})\(([^()]*)\) -> \(u64\) effects\(\) entry\(entry\)",lines[1])
    check(func==name and lines[2]=="block entry(*)" and lines[-2:]==["end",""],"function shape")
    params = [{"type":"u64","name":parse(rf"({ID}):u64",a)[0]} for a in args.split(",")]
    names = {p["name"] for p in params}
    check(1<=len(params)==len(names)<=6,"arity")
    ops = []
    for line in lines[3:-3]:
        target,rhs = parse(rf"  ({ID}):u64 = (.+)",line)
        check(target not in names,"not single-assignment")
        if rhs.startswith("const "):
            val = int(parse(r"const ([0-9]+)",rhs)[0])
            check(0<=val<2**64,"literal outside u64")
            op = {"op":"const","args":[],"attrs":{"value":val}}
        else:
            kind,left,right = parse(rf"int\.(add|sub|mul)\.wrap\(({ID}),({ID})\)",rhs)
            check(left in names and right in names,"missing operand")
            op = {"op":f"int.{kind}.wrap","args":[left,right],"attrs":{}}
        op["out"] = [{"name":target,"type":"u64"}]
        ops.append(op)
        names.add(target)
    ret, = parse(rf"  ret\(({ID})\)",lines[-3])
    check(ret in names and len(ops)<=64,"result or operation count")
    block = dict(id="entry",params=params,ops=ops,term={"op":"ret","values":[ret]})
    function = dict(name=name,params=params,returns=["u64"],effects=[],entry="entry",blocks=[block])
    return {"schema":schema,"module":name,"functions":[function]}


def section(data,kind,symbol):
    """Read one x86-64 executable text section and its public symbol from either file."""
    header = struct.unpack_from("<16sHHIQQQIHHHHHH",data)
    check(header[0][:7]==b"\x7fELF\x02\x01\x01" and header[1:4]==(kind,62,1)
          and header[11]==64 and 1<=header[12]<=100,"unexpected ELF")
    sections = [struct.unpack_from("<IIQQQQIIQQ",data,header[6]+64*k) for k in range(header[12])]
    def contents(s):
        blob = data[s[4]:s[4]+s[5]]
        check(len(blob)==s[5],"short section")
        return blob
    def string(tab,offset):
        check(offset<len(tab),"string offset")
        return tab[offset:tab.index(b"\0",offset)]
    strings = contents(sections[header[13]])
    [(index,sec)] = [(i,s) for i,s in enumerate(sections) if s[2]&4]
    check(string(strings,sec[0])==b".text" and sec[1:3]==(1,6) and 1<=sec[5]<=1024,"single AX text")
    [syms] = [s for s in sections if s[1]==(2 if kind==1 else 11)]
    names = contents(sections[syms[6]])
    records = struct.iter_unpack("<IBBHQQ",contents(syms))
    [entry] = [r for r in records if string(names,r[0])==symbol.encode()]
    check(entry[1:]==(18,0,index,sec[3],sec[5]),"global function must cover text")
    if kind==3:
        check(header[9]==56 and 1<=header[10]<=64,"program headers")
        headers = [struct.unpack_from("<IIQQQQQQ",data,header[5]+56*k) for k in range(header[10])]
        [load] = [h for h in headers if h[0]==1 and h[1]&1]
        check(load[1]==5 and load[2]==sec[4] and load[3]==sec[3] and load[5]==load[6]==sec[5],
              "entire executable mapping must match text")
    return contents(sec),sec[4],sec[3]


def disassemble(body):
    with TemporaryDirectory(prefix="u64-cvc5-") as tmp:
        (Path(tmp)/"body").write_bytes(body)
        proc = subprocess.run(["/usr/bin/objdump","-D","-z","-w","-b","binary","-m",
                               "i386:x86-64","-M","intel","body"],cwd=tmp,timeout=5,
                              env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},check=True,
                              capture_output=True,text=True)
    seen = bytearray()
    rows = []
    for line in proc.stdout.splitlines():
        if re.match(r"\s*[a-f0-9]+:",line):
            at,octets,code = line.split("\t",2)
            check(int(at.strip()[:-1],16)==len(seen) and octets.strip(),"instruction gap")
            seen.extend(bytes.fromhex(octets))
            rows.append(" ".join(code.split()))
    check(not proc.stderr and seen==body and rows[-1]=="ret" and body[-1]==195,"incomplete body")
    return rows


def compare(c, doc, rows):
    s = c.Solver()
    s.setLogic("QF_BV")
    # Keep the raw source and machine expressions. Enable the solver's own
    # extended rewriting on commuted operands before nonlinear bit-blasting.
    s.setOption("ext-rew-prep","use")
    s.setOption("tlimit-per","15000")
    plus,minus,times = c.Kind.BITVECTOR_ADD,c.Kind.BITVECTOR_SUB,c.Kind.BITVECTOR_MULT
    kinds = {"add":plus,"sub":minus,"mul":times,"imul":times}
    sort = s.mkBitVectorSort(64)
    fn, = doc["functions"]
    block, = fn["blocks"]
    words = [s.mkConst(sort,f"a{i}") for i in range(len(fn["params"]))]
    env = {p["name"]:word for p,word in zip(fn["params"],words,strict=True)}
    for op in block["ops"]:
        if op["op"]=="const":
            value = s.mkBitVector(64,op["attrs"]["value"])
        else:
            a,b = op["args"]
            value = s.mkTerm(kinds[op["op"].split(".")[1]],env[a],env[b])
        env[op["out"][0]["name"]] = value
    expected = env[block["term"]["values"][0]]
    regs = dict(zip(ARGS,words))
    for line in rows[:-1]:
        op,dst,src = parse(r"(movabs|mov|add|sub|imul) ([a-z0-9]+),([a-z0-9]+)",line)
        if src.startswith("0x"):
            n = int(src,16)
            if dst in LOW:
                check(op=="mov" and n<2**32,"invalid narrow move")
                dst = LOW[dst]
            else:
                check(op in ("movabs","add","sub") and n<2**64,"bad immediate")
            operand = s.mkBitVector(64,n)
        else:
            check(op!="movabs" and src in regs,"register read before write")
            operand = regs[src]
        check(dst in ALLOWED,"invalid destination")
        regs[dst] = operand if op.startswith("mov") else s.mkTerm(kinds[op],regs[dst],operand)
    violation = s.mkTerm(c.Kind.DISTINCT,expected,regs["rax"])
    s.assertFormula(violation)
    result = s.checkSat()
    check(result.isUnsat() or result.isSat(),"inconclusive cvc5 result")
    return str(result)


def validate(c, data):
    cases = data["cases"]
    check(data["schema"]=="hia.external.u64-register-campaign.v1" and len(cases)==49
          and len({item["case"] for item in cases})==49 and not data["executed"],"wrong corpus")
    catalog = "".join(f'{r["case"]} {r["source_sha256"]}\n' for r in cases).encode()
    check(digest(catalog)=="e03a12cd82c60d4152b02b05a8ac7b0c8d507954c285b2067c349e5096234324",
          "corpus sources or order changed")
    findings = []
    sources = set()
    for row in cases:
        doc = read_source(row["source"])
        core = json.dumps(doc,sort_keys=True,separators=(",",":"))
        assessment = row["assessment"]
        proof = assessment["proof"]
        binding = proof["image_binding"]
        check(sha256(row["source"].encode()).hexdigest()==row["source_sha256"]
              and core==row["canonical_core"] and digest(core.encode())==proof["core_sha256"]
              and doc["module"]==proof["entry"]==binding["entry_symbol"],"source drift")
        sources.add(row["source_sha256"])
        obj = bytes.fromhex(row["object_hex"])
        decompressor = zlib.decompressobj()
        image = decompressor.decompress(base64.b64decode(row["image_zlib_base64"],validate=True),65537)
        check(decompressor.eof and not decompressor.unused_data and 0<len(image)<=65536 and
              digest(image)==binding["final_image_sha256"] and digest(obj)==binding["object_sha256"]
              and len(image)==assessment["image_bytes"] and len(obj)==assessment["object_bytes"],"pair mismatch")
        text,offset,addr = section(image,3,doc["module"])
        check(section(obj,1,doc["module"])[0]==text and text.hex()==assessment["text_hex"] and
              digest(text)==binding["linked_text_sha256"] and offset==binding["linked_text_file_offset"]
              and addr==binding["linked_text_vaddr"] and binding["entry_offset"]==0,"text mismatch")
        instructions = disassemble(text)
        check(instructions==proof["instructions"],"GNU disassembly changed")
        result = compare(c,doc,instructions)
        check(result=="unsat","different return value")
        findings.append(dict(case=row["case"],text_sha256=digest(text),different_return=result))
        if row["case"]=="weighted":
            original = text
            weighted = doc
    check(len(sources)==47,"unexpected duplicate")
    [control] = [v for v in data["controls"] if v["case"]=="sub_to_add"]
    changed = original.replace(bytes.fromhex("4829c8"),bytes.fromhex("4801c8"))
    check(changed.hex()==control["changed_text_hex"] and
          compare(c,weighted,disassemble(changed))=="sat","negative control did not separate")
    return {"cases":findings,"distinct_sources":len(sources),"different_return_unsat":len(findings),
            "control_sub_to_add":"sat","executed":False}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report",type=Path)
    cli.add_argument("--solver-dir",type=Path)
    args = cli.parse_args()
    check(sys.flags.isolated and sys.dont_write_bytecode,"require -I -B")
    if args.solver_dir:
        sys.path.insert(0,str(args.solver_dir.resolve(strict=True)))
    import cvc5
    check(cvc5.__version__=="1.3.1","cvc5 1.3.1 required")
    check(args.report.stat().st_size<2**21,"report too large")
    raw = args.report.read_bytes()
    result = validate(cvc5,json.loads(raw,object_pairs_hook=unique))
    result.update(schema="hia.external.u64-independent-arithmetic.v1",report_sha256=digest(raw),
                  cvc5=cvc5.__version__,options={"tlimit-per":15000,"ext-rew-prep":"use"},
                  binding_sha256=digest(Path(cvc5.__file__).read_bytes()),
                  checker_sha256=digest(Path(__file__).read_bytes()),
                  objdump_sha256=digest(Path("/usr/bin/objdump").read_bytes()))
    print(json.dumps(result,sort_keys=True,indent=2))
