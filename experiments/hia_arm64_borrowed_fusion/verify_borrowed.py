# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""One fixed Linux AArch64 compiler entry per signature, returned files stay data."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
M = 1<<20
PINS = {
    "1": {
        "source": "e3d4bac40bf7cf70e51aee267c3c6cd9dce96e2ccd16a39ce64c4682f51aee02",
        "object": "1a81be4e861f621f34508f89dc2569514eeb9a71867192d5be5445d72885f5c2",
        "bound": "8b41a4177cbd710f8ce60c7c92bb0f3a615ba6105a1f0c7f282ec0c2ab955857",
        "stack": 4268032,
        "linked": "b9d7eb7190376cfdb9065679a79ba122f866320294a8ff107372c0510afd04b9"
    },
    "2": {
        "source": "789a49d0b0b6e2d06e78c7e80b522f7ed03ac6edd8f397a98c28ea99ad4e0f97",
        "object": "f0c823e0ffcd37c7060b238681a376bab27e63ea1cfd81ca12fc2dd881f717e6",
        "bound": "1399ce9c1ca62e75e7c7145db13364e2c27a4d5ea89650ed9d04ed42d821ff95",
        "stack": 4272128,
        "linked": "6949069e188588d0a01fa7a07612248d5f1fbea19a9bee18245d5c9e6c02a26f"
    },
    "3": {
        "source": "d4257a8b86defdc22a8b6489659c72dff8f7fbe108fcc669946bce83ae7cd407",
        "object": "1891b289054c107748c90f1dcd1626f7b4b5a215e3c7235b98740c963fd2e185",
        "bound": "c8ea5a721644c1e18eaddf4e98f0a92fc7bf74656d5c9b44370fa4e870447b6c",
        "stack": 4280320,
        "linked": "dcfe921ebfd0793e2a16abb1f5782cdac6697f63e1a95de5b5d88c0e11b8a5c1"
    },
    "4": {
        "source": "5824029ae23e7ff0ec3767ffffa5562fa35deeddac5a93c680466b76a32476d8",
        "object": "35a8b3539489e18c0a95c53877c102ff33b7d4db4fcd06f8764ea91e352942e7",
        "bound": "65625a076d2071076b536e9cf0632ce8b816551b9a43f8dcfdc40a3b519b835e",
        "stack": 4280320,
        "linked": "0784396473b586b42d23458b5266c09a43b523ed4369f953a0c9c44179ee55e4"
    },
    "5": {
        "source": "4827efb199754e9e26dc3be7961db4c6c70fadf1fa1139a63cb01199a6166ab9",
        "object": "4eac5c8a7f96aca3648b8c8f3ee836ef7df95b68de9a393cffb5cdbb23a7739a",
        "bound": "90fae8b34bb614f33a6032feb4feba2238f3733c88af817c12e608bd383bb8a0",
        "stack": 4280320,
        "linked": "07aa53afd4e289ed425ffb8ee1582a358c1d105666c3410d2027923f9b900691"
    }
}
CALLS = "a3e48d7711456ef2633bb733ea3ad0b9da54181cf70c4a3331d09c035a2e79be"
FUSION = {
    "wrapper.py":"19c501ef5683ab19616e24043c8146e8a0f94db1efb2200b0cab41c660ac9d79",
    "compose.py":"900b314cc3eeb6bf43f0f8a649458be801799453e0df6bca5d17b09df9fcceb0",
    "arena.py":"33f3d0c214dd1c64e95da2e5637d13c829d4ffefcf8d384d09fc83f88539be61",
    "verify_fusion.py":"0c716cab91c11780d85d92252b4062e20db0e6dc0756a563d9bf3e3ec779a3b7",
}
CONTROL = "fe3cf67c5d084028441281c3ca9e1f59e5303ac12755eead1f4c79b8bc7a6543"
COUNTER = "ea349b727b2bdb1017b8849eeb6fb77bbce843645f8514638a06c5d9a3d4dae2"
LIMITED = "298e73efd77e9d57a19e370f47077122c8a00c6bacb219f8bcd8fd37603ae365"
MID = "575b77a4d3f59bf507ba4ca3e0726e9cb12fa25950d0f0a666d6c6c2a150b42e"
FINAL = "14eae1dc92a31a02898045c641d67efc7dc1cee69aeb6c71cadf56a7e7db7253"


def assembler(c,root,tmp,arena):
    # The single process verifies only these pinned layouts.
    arena.DEPTH = 173000
    arena.CORE = 1593344
    arena.MAP = 11284480
    arena.META = 14053376
    arena.FIX = 14118912
    arena.IMAGE = 14344192
    arena.CALL = 15392768

    def word(n):
        return b'v222:u64 = const() {"value":'+str(0xd2a00003|(n<<5)).encode()+b'}'

    def checked(name,blob,key):
        c.need(c.digest(blob) == key,"fixed compiler")
        path = tmp/name
        path.write_bytes(blob)
        path.chmod(0o700)
        return path
    stream = c.assemble(root)
    c.need(c.digest(stream) == c.STREAM,"boot source")
    old = c.seed.build(stream)
    prior = checked("original",old,c.IMAGE)
    expanded,changes = arena.extend(c,stream)
    c.need(expanded.count(word(23)) == 1,"frontend output")
    expanded = expanded.replace(word(23),word(25))
    control = expanded
    parts = c.seed.split(control)
    lines = parts[5].splitlines(True)
    c.need(lines[356].strip() == b'v6:u64 = const() {"value":4096}',"f7 fixup limit")
    c.need(arena.FIX+8192*16 <= arena.IMAGE,"fixup table")
    lines[356] = lines[356].replace(b"4096",b"8192")
    parts[5] = b"".join(lines)
    expanded = b"".join(parts)
    c.need(c.digest(expanded) == LIMITED and len(changes) == 56,"size adjustments")
    expected = c.seed.build(expanded)
    c.need(c.digest(expected) == FINAL,"cold reference")
    first = c.guest(prior,expanded)
    # The previous writer supplies the old startup sizes once. The embedded
    # new writer supplies the two new startup words from generation two on.
    c.need(first == expected[:8496]+old[8496:8500]+expected[8500:8512]+old[8512:8516]+expected[8516:],
           "first writer")
    one = checked("first",first,MID)
    two = checked("second",c.guest(one,expanded),FINAL)
    three = checked("third",c.guest(two,expanded),FINAL)
    c.need(c.guest(three,expanded) == expected,"fixed point")
    # Independent diagnostic build. On the final success path read the live
    # counter in the emitter's scratch area before f8 applies the displacements.
    c.need(lines[182].strip().endswith(b'{"function":"f8"}') and
           lines[185].strip() == b"ret(v333)" and arena.META+16 == 14053392,"instrument only the final block")
    lines[182:186] = [b"""  v331:u64 = const() {"value":14053392}
  v332:u64 = call(v284,v331) {"function":"f75"}
  v333:usize = const() {"value":0}
  _ = buffer.store.u64.le(v283,v333,v332)
  v334:u32 = const() {"value":8}
  ret(v334)
"""]
    parts[5] = b"".join(lines)
    probe = b"".join(parts)
    copies = []
    for name,source,key in (("control",control,CONTROL),("counter",probe,COUNTER)):
        model = c.seed.build(source)
        c.need(c.guest(three,source) == model,"independent instrument and control")
        copies.append(checked(name,model,key))
    return three,*copies


def count_fixups(doc):
    # The selected functions are all private. Every call and unconditional
    # edge needs one resolution. A conditional edge needs two.
    return sum((bb["term"]["op"] == "jump")+2*(bb["term"]["op"] == "branch")+
               sum(op["op"] == "call" for op in bb["ops"])
               for fn in doc["functions"] for bb in fn["blocks"])


def requests(spec,v):
    provider,consumer = [spec.fixtures(v,p)[0] for p in (True,False)]

    def pair(x,y):
        return spec.q(len(x),len(y))+x+y

    yield "37",pair(provider,consumer),4352
    yield "73",pair(provider.replace(b'"value":37',b'"value":73'),consumer),4352
    for value in (42,1301):
        aux = provider.replace(b'"value":37',b'"value":'+str(value).encode())
        aux = aux.replace(b'"lib"',b'"aux"').replace(b'"f1"',b'"f2"')
        side = consumer.replace(b'"lib"',b'"aux"').replace(b'"f1"',b'"f2"').replace(b'"dep"',b'"ext"')
        yield str(value),pair(aux,side),4352
    yield "short-input",pair(provider,consumer)[:-1],0xffffffff
    yield "left-schema",pair(b"{}",consumer),0xfffffff0
    yield "right-schema",pair(provider,b"{}"),0xfffffff1
    yield "unknown-symbol",pair(provider,consumer.replace(b'"symbol":"f1"',b'"symbol":"f2"')),0xffffffff


def run(t,profile,pinned,ref,compiler,arena,compact,vf,native):
    from hepta.hia_agent_assembly import assemble_program
    c = t.c
    raw,src = compact.compose(t,profile)
    c.need(c.digest(src) == pinned["source"] and t.b.profile(src) == "owned","compiler fixture")
    original = assemble_program(raw)
    program = assemble_program(src)
    t.exec.inspect(original)
    t.exec.inspect(program)
    count = arena.room(c,program)
    vf.OBJECT = pinned["object"]
    obj,insns = vf.oracle(c,t.root/"experiments",program.as_dict())
    c.guest(t.cli,b"aarch64-unknown-linux-gnu\n"+src,75)
    compiler,control,counter = compiler
    fixups = count_fixups(program.as_dict())
    c.need(fixups <= 8192 and c.guest(counter,src) == t.spec.q(fixups),"measured fixups")
    if fixups <= 4096:
        c.need(c.guest(control,src) == obj,"smaller table")
    else:
        c.guest(control,src,75)
    actual = c.guest(compiler,src)
    c.need(actual == obj,"complete object")
    linked = native.link(c,t.b,t.a,t.tmp,t.binder,src,actual,(pinned["source"],pinned["object"]))
    c.need(linked == {k:pinned[k] for k in ("linked","bound","stack")},"static call")
    known = {str(r["constant"]):r["digest"] for r in ref["images"]}
    magic,symbol,argc,descriptor = t.spec.signature(profile)
    offset = ref["image_change"]
    results = []
    for name,raw_input,status in requests(t.spec,profile):
        initial = [raw_input,bytes(8*M),bytes(16*M)]
        n,o,w,_,steps,peak = t.exec.reference(program,"f0",initial)
        c.need(n == status,(profile,name,n))
        old = t.exec.reference(original,"f0",initial)
        c.need(old[:3] == (n,o,w),"before and after compaction")
        if name in known:
            c.need(c.digest(o[:n]) == known[name],"full staged image")
        if name == "37":
            baseline = o[:n]
            c.need(baseline[offset-2:offset] == b"\x48\xb8" and
                   baseline[offset:offset+8] == t.spec.q(37) and
                   baseline[4096:4104] == descriptor,"literal and trailer")
        if status == 4352:
            c.need(o[:n] == baseline[:offset]+t.spec.q(int(name))+baseline[offset+8:] and
                   not any(o[n:]),"entire image")
        request = t.a.packet(*initial)
        c.need(len(request) < native.WIDE,"frame size")
        binary = t.tmp/"sample"
        c.pin(binary,pinned["linked"])
        got = c.guest(binary,request)
        c.need(got == t.a.packet(raw_input,o,w,n),"native frame")
        results.append(dict(name=name,bytes=len(got),in_bytes=len(raw_input),request=c.digest(request),steps=steps,
                            original_steps=old[4],peak=peak,frame=c.digest(got),status=n,product=c.digest(o[:n]) if n == 4352 else None))
    return dict(components=compact.CASES[profile],fixups=fixups,control_status=75 if fixups > 4096 else 0,
                magic=magic.decode(),symbol=symbol.decode(),argc=argc,
                descriptor=descriptor.decode(),raw=c.digest(raw),raw_bytes=len(raw),raw_core=len(original.canonical_bytes),
                raw_nodes=arena.nodes(original.as_dict()),source=c.digest(src),source_bytes=len(src),
                core=c.digest(program.canonical_bytes),core_bytes=len(program.canonical_bytes),nodes=count,
                functions=len(program.as_dict()["functions"]),object=c.digest(actual),object_bytes=len(actual),
                instructions=insns,link=linked,checks=results)


def replay(root,kit,tmp,profiles):
    e = root/"experiments"
    fusion,link = e/"hia_arm64_module_fusion",e/"hia_arm64_link_calls"
    sys.path[:0] = [str(HERE),str(fusion),str(link),str(e/"hia_arm64_cold_start")]
    import verify as c
    for file,sha in FUSION.items():
        c.pin(fusion/file,sha)
    c.pin(link/"native.py","7554d06be1fa4d0d30c0ad2ed2ad58ddf4915963478af4dc52c4c1e88b4bdead")
    import compact
    import native
    import arena
    import verify_fusion as vf
    t = native.Native(root,kit,tmp,{i for v in profiles for i in compact.CASES[v]})
    reference = json.loads(c.pin(link/"results.json",CALLS))["chains"]
    compiler = assembler(c,root,tmp,arena)
    records = {v:run(t,v,PINS[str(v)],reference[str(v)],compiler,arena,compact,vf,native) for v in profiles}
    return dict(base=c.IMAGE,stream=LIMITED,control=CONTROL,counter=COUNTER,bootstrap=[MID,FINAL,FINAL],profiles=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("kit",type=Path)
    parser.add_argument("--profile",type=int,choices=range(1,6))
    args = parser.parse_args()
    cases = [args.profile] if args.profile else range(1,6)
    with TemporaryDirectory() as d:
        result = replay(args.root.resolve(strict=True),args.kit.resolve(strict=True),Path(d),cases)
    print(json.dumps(result,sort_keys=True,indent=2))
