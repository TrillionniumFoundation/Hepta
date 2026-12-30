"""Check only fixed artifacts and generated data. No Python compiler or Core admission."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import resource
from struct import unpack_from
import subprocess

M = 1 << 20
FIXTURE = "tests/fixtures/hia_payload_bound/legacy_core.core.hepta"
V1 = "1044e28ea68a18d6a0681cff9cd5f835e26e91c9a669dab01256b9592f64ca51"
V8 = "b3d2351928ba4a14c87f1e27215c1b44c0399284ee75258e5b5f3891608e4d45"
PINS = {
    "baseline":"b839d068e905c0eb0caf3e67e9a8172d15017057fbeb90c792bd0bae77f141e4",
    "baseline3":"da0ec26c1e41ae96a550ac1db18a1d9e0aa8e43ecaefb949bcd1ddea6ec90e2c",
    "admit4":"12e40872a12922d424c49e6a928018755adfc6d9e60c1e68c8e0702a7f8b4869",
    "admit8":"acd71a75713fa294699adbb1363e54ac334bf1ead64a978b4ec92c75d6785731",
    "oracle":"1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b",
    "reference.flat":"f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea",
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def layout(blob, original, size):
    """Decode the fixed entry operands, independently of the compiler patch."""
    def get(at, prefix):
        opcode = bytes.fromhex(prefix)
        need(blob[at:at+len(opcode)] == opcode, ("entry instruction",at))
        return unpack_from("<I",blob,at+len(opcode))[0]

    total = get(0xf1,"be")
    probe = get(0x12c,"ba")
    limit = get(0x152,"49 81 fd")
    state = get(0x16a,"49 8d 94 24")
    count = get(0x172,"b9")
    scratch = get(0x177,"4d 8d 84 24")
    arena = get(0x17f,"41 b9")
    need(probe == M+1 and limit == state == M and count == arena == size*M
         and scratch == state + count and total == scratch + arena, "mapping")
    need(0x18a + get(0x185,"e8") == 542, "kernel target")
    need(blob[0x18a:0x18d] == bytes.fromhex("83 f8 fd") and
         blob[0x193:0x196] == bytes.fromhex("83 f8 fe") and
         0x193 + get(0x18d,"0f 84") == 0x19c + get(0x196,"0f 84") == 0x1fc and
         get(0x19c,"3d") == 0 and 0x1a7 + get(0x1a1,"0f 87") == 0x1f2 and
         get(0x1fc,"bf") == 3 and get(0x1f2,"bf") == 2, "status-only entry")
    diff = [i for i,(x,y) in enumerate(zip(blob,original,strict=True)) if x != y]
    need(diff == [244,*([245] if size == 8 else []),373,381,387,396,399,415,419],
         "unrelated byte change")
    return dict(input_limit=limit,state_bytes=count,arena_bytes=arena,mapping_bytes=total,
                output_limit=0,changed_file_offsets=diff)


def read_build(folder):
    paths = {name:folder/("bin" if name.startswith("admit") else "validation")/name for name in PINS}
    bodies = {name:file.read_bytes() for name,file in paths.items()}
    need({name:digest(data) for name,data in bodies.items()} == PINS, "unrecognized artifact")
    flat = bodies["reference.flat"]
    for name in ("baseline","baseline3","admit4","admit8","oracle"):
        need(bodies[name][489 if name=="oracle" else 542:] == flat, ("changed kernel",name))
    diff = [i for i,(x,y) in enumerate(zip(bodies["baseline"],bodies["baseline3"],strict=True))
            if x != y]
    need(diff == [244,387], "baseline scratch")
    return paths,{name:layout(bodies[name],bodies["baseline"],size)
                  for name,size in (("admit4",4),("admit8",8))}


def limits():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_AS,(160*M,160*M))
    resource.setrlimit(resource.RLIMIT_CPU,(20,20))


def run(exe, raw, expected, extra=()):
    result = subprocess.run([exe,*extra],input=raw,timeout=35,preexec_fn=limits,
                            capture_output=True,env={"LC_ALL":"C","PATH":""})
    need(result.returncode == expected and not result.stdout and not result.stderr,
         (exe.name,digest(raw),len(raw),expected,result.returncode,len(result.stdout),len(result.stderr)))
    return result.returncode


def nodes(obj):
    children = obj.values() if type(obj) is dict else obj if type(obj) is list else ()
    return 1 + sum(map(nodes,children))


def required(n):
    return 128 + 24*(1 << (4*n-1).bit_length()) + 4096*40 + 120*n


def wire(doc):
    return json.dumps(doc,sort_keys=True,separators=(",",":")).encode()


def chain(n):
    # A chain of k blocks and an export gives 8*k+16 value nodes.
    # Replace one jump block by a nine-node constant to get the next count.
    odd = n % 8
    k = n//8 - 2 - odd
    op = dict(op="const",args=[],attrs=dict(value=1),out=[dict(name="v",type="i32")])
    blocks = []
    for i in range(k):
        term = (dict(op="ret",values=[]) if i==k-1 else
                dict(op="jump",args=[],target=f"b{i+1}"))
        blocks.append(dict(id=f"b{i}",params=[],ops=[op] if i==0 and odd else [],term=term))
    fn = dict(name="scan",params=[],returns=[],effects=["read","write","trap","alloc"],
              entry="b0",blocks=blocks)
    doc = dict(schema="hepta.hia.program.v8",module="wide_gate",functions=[fn],exports=["scan"])
    need(nodes(doc) == n, "test generator")
    return wire(doc)


def invalid(raw):
    for desc,before,after in (("bad-schema",b"hepta.hia.program.v8",b"hepta.hia.program.v0"),
                              ("unknown-ssa",b'"cond":"arg1"',b'"cond":"absent"'),
                              ("bad-op",b'"op":"const"',b'"op":"wrong"'),
                              ("wrong-effects",b'"effects":["alloc","read","trap","write"]',
                               b'"effects":["read","trap","write"]')):
        need(before in raw,desc)
        yield desc,raw.replace(before,after,1)
    for kind in ("owner.drop","loan.end"):
        doc = json.loads(raw)
        ops = next(b["ops"] for b in doc["functions"][-1]["blocks"]
                   if any(x["op"] == kind for x in b["ops"]))
        ops.pop(next(i for i,x in enumerate(ops) if x["op"] == kind))
        yield "missing-"+kind,wire(doc)
    yield "trailing",raw+b"x"
    yield "truncated",raw[:-1]
    yield "duplicate-key",raw[:-1]+b',"schema":"hepta.hia.program.v8"}'
    yield "empty",b""
    yield "invalid-utf8",b"\xff"
    yield "not-core",b"[]"


def check(root,folder):
    paths,mapping = read_build(folder)
    raw = (root/FIXTURE).read_bytes()
    field = b'"schema":"hepta.hia.program.v1"'
    need(digest(raw) == V1 and raw.count(field)==1, "legacy input")
    v8 = raw.replace(field,b'"schema":"hepta.hia.program.v8"')
    need(digest(v8) == V8 and len(raw) == len(v8) == 143935, "schema-only change")
    records = []
    counts = {"admit4":0,"admit8":0}
    def observe(label, data, status, *, original=None, oracle=None, extra=()):
        statuses = dict(zip(("admit4","admit8"),status,strict=True))
        if original is not None:
            statuses.update(baseline=original,baseline3=original)
        if oracle is not None:
            need(len(data)<=M, "oracle test input")
            statuses["oracle"]=oracle
        observed = {name:run(paths[name],data,expected,extra) for name,expected in statuses.items()}
        for cmd in counts:
            counts[cmd] += observed[cmd] == 0
        records.append(dict(case=label,bytes=len(data),sha256=digest(data),status=observed))
        return records[-1]

    for name,data in (("legacy-v1",raw),("legacy-v8",v8)):
        row = observe(name,data,(0,0),original=3,oracle=0)
        row["nodes"] = nodes(json.loads(data))
        row["required_state"] = required(row["nodes"])
        need(row["required_state"] == 3508392, "fixture node accounting")
    for n in (16384,16385,32768,32769):
        cost = required(n)
        row = observe(f"chain-{n}",chain(n),tuple(0 if cost <= size*M else 3 for size in (4,8)),
                      oracle=0)
        row.update(nodes=n,required_state=cost)
    for key,data in invalid(v8):
        observe(key,data,(2,2),oracle=2)
    padded = v8.ljust(M,b" ")
    observe("exact-limit",padded,(0,0),oracle=0)
    observe("one-over-limit",padded+b" ",(3,3))
    observe("unexpected-argument",v8,(64,64),extra=("extra",))
    need(read_build(folder) == (paths,mapping), "postcheck")
    return dict(schema="hepta.hia.core-admission-wide.v1",fixture=FIXTURE,products=PINS,
                layouts=mapping,observations=records,accepted=counts,
                native_calls=sum(len(r["status"]) for r in records),stdout_and_stderr_empty=True,
                flat_body_bytes=516444,core_payload_executed=False,host_fallback=False,
                machine_code_emission_tested_for_payload=False,production_qualified=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("build",type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.root,args.build.resolve()),indent=2,sort_keys=True))
