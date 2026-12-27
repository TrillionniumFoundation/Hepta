"""Capture method-level receipts from the frozen controller and polynomial checker."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

BASE = Path(sys.argv[1]).resolve()
CHECKOUT = Path(sys.argv[2]).resolve()
PLAN = "071e54d7ef444f23edbaa00f83f4332a687bff26651900287208cdcc104d845f"
IDENTITY = "2a14dc66d995e0d8c352c23cc60d7cae643d81a4e7cdc24654136954988894c0"
FILES = {
    "scalar-general/campaign.json": "03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be",
    "scalar-fallback/fallback.json": "102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f",
}


def digest(raw):
    return sha256(raw).hexdigest()


def load(path, pin):
    raw = path.read_bytes()
    assert path.resolve() == path and digest(raw) == pin
    return raw


def module(name, pin):
    path = BASE/"agent-machine"/(name+".py")
    data = load(path, pin)
    mod = ModuleType(name)
    mod.__file__ = str(path)
    exec(compile(data, str(path), "exec"), vars(mod))
    return mod


def arguments(t, item):
    return dict(source=item["source"], expected_source_sha256=digest(item["source"].encode()),
                target=t.TARGET, plan=item["plan"])


def verify_controls(t, identity, weighted):
    from hepta.hia_agent_assembly import assemble_program
    source = weighted["source"]
    program = assemble_program(source)
    args = arguments(t, weighted)
    start = t.profile()["example"]["arguments"]
    assert args == start
    negative = {}
    for key, route, change, expected in (
        ("core", ("plan","core_sha256"), "0"*64, "E_PLAN_CORE"),
        ("source", ("expected_source_sha256",), "0"*64, "E_SOURCE"),
        ("target", ("target",), "other", "schema"),
        ("reg", ("plan","steps",0,"target"), "rbx", "schema"),
        ("symbol", ("plan","function"), "other", "E_PLAN_PROFILE"),
        ("order", ("plan","steps"), list(reversed(args["plan"]["steps"])), 6),
        ("live", ("plan","steps",0,"target"), "rsi", 7),
        ("swap", ("plan","steps",2,"swap"), True, 5),
        ("return", ("plan","return_from"), "rsi", 11)):
        candidate = deepcopy(args)
        node = candidate
        for step in route[:-1]:
            node = node[step]
        node[route[-1]] = change
        if not t.match(candidate,t.schemas[t.CHECK]):
            assert expected == "schema"
            negative[key] = "schema"
            continue
        try:
            t.check(candidate)
        except t.p.a.Refused as exc:
            if type(expected) is int:
                assert exc.record["code"] == "E_PLAN_REFUSED" and exc.record["controller_code"] == expected
                assert exc.record["output_unchanged"]
            else:
                assert exc.record["code"] == expected
            negative[key] = exc.record
        else:
            raise AssertionError(key)

    # Only the known weighted text is used for these mutations, never as executable code.
    text = bytes.fromhex(weighted["object_hex"])[64:78]
    assert text.hex() == "480faffe4801d74889f84829c8c3"
    spans = [{"text":[a,b]} for a,b in zip((0,4,7,10,13),(4,7,10,13,14))]
    assert identity.verify(program,text,spans)["expression_equal"]
    altered = text[:5]+b"\x29"+text[6:]
    malformed = {"missing_ret":text[:-1], "extra_ret":text+b"\xc3",
                 "uninitialized_rax":b"\xc3", "read_r11":bytes.fromhex("4c89d8c3"),
                 "read_wrong_arg":bytes.fromhex("4c89c8c3"),
                 "nonvolatile":bytes.fromhex("4889fb4889f8c3"),
                 "rsp_write":bytes.fromhex("4889fc4889f8c3"),
                 "memory":bytes.fromhex("4889074889f8c3"),
                 "wrong_width":bytes.fromhex("89f8c3"),
                 "truncated":bytes.fromhex("48b8ffffffffc3"),
                 "oversized":bytes.fromhex("4889f8")*215+b"\xc3"}
    for name,binary in malformed.items():
        try:
            identity.decode(binary, identity.Ring(4))
        except ValueError:
            negative[name] = "decode refused"
        else:
            raise AssertionError(name)
    off = deepcopy(spans)
    off[0]["text"][1] -= 1
    for name,binary,bounds in [("wrong_expression",altered,spans),("wrong_boundaries",text,off)]:
        try:
            identity.verify(program,binary,bounds)
        except ValueError:
            negative[name] = "identity refused"
        else:
            raise AssertionError(name)
    return {"negative":negative,"altered":altered.hex()}


def probes(t):
    """Paired cases on each side of all three published identity limits."""
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    wire,corpus,elf,ref=t.load_deps()
    controller=verify_program(assemble_program(t.p.trusted_bytes(BASE/"native-object-loop/object_loop.hepta",t.SOURCE)))
    assert controller.sha256==t.CORE
    limits=t.profile()["identity_limits"]
    assert limits["degree"]==64 and limits["terms"]==256
    assert limits["product_pairs_shared_between_core_and_machine"]==100000 and limits["complete"] is False
    responses={}
    for label,degree,nterm in [("degree64",64,0),("degree128",128,0),("terms153",16,0),
                              ("terms561",32,0),("pairs96390",16,20),("pairs100980",16,21)]:
        single=label.startswith("degree")
        sig="x:u64" if single else "x:u64,y:u64"
        source=[f"hia-asm.v2 hepta.hia.program.v8 {label}",
                f"fn {label}({sig}) -> (u64) effects() entry(entry)", "block entry(*)"]
        steps=[]
        def emit(v,r,expr,form="reg"):
            source.append(f"  {v}:u64 = {expr}")
            steps.append(dict(value=v,target=r,swap=False,form=form))
        if single:
            name="x"
        else:
            emit("sum","rdi","int.add.wrap(x,y)")
            emit("one",None,"const 1","literal")
            emit("base","rdi","int.add.wrap(sum,one)","imm8")
            name="base"
        for n in range(1,degree.bit_length()):
            k=1<<n
            dst="rsi" if nterm and k>=8 else "rdi"
            emit(f"p{k}",dst,f"int.mul.wrap({name},{name})")
            name=f"p{k}"
        for n in range(nterm):
            dst="rax"
            name=f"q{n}"
            emit(name,dst,"int.mul.wrap(p16,p4)")
        source="\n".join(source+[f"  ret({name})", "end", ""])
        v=assemble_program(source)
        plan=dict(schema="hia.external.u64-register-plan.v1",function=label,core_sha256=v.sha256,
                  return_from=dst,steps=steps)
        req=arguments(t,dict(source=source,plan=plan))
        assert t.match(req,t.schemas[t.CHECK])
        try:
            checked=t.check(req)
        except t.p.a.Refused as exc:
            assert label in ("degree128","terms561","pairs100980") and exc.record["code"]=="E_IDENTITY_UNESTABLISHED"
            verdict=exc.record["code"]
        else:
            assert label in ("degree64","terms153","pairs96390") and checked["identity"]["expression_equal"]
            verdict="identity established"
        # Obtain the actual fixed VM output for the independent arithmetic comparison,
        # including where the bounded identity cannot establish a conclusion.
        symbol=label.encode()
        frame=corpus.arguments(wire.pack(v,plan),symbol)
        obj,steps=t.run_controller(frame,controller)
        text=elf.inspect_elf(obj,symbol)
        assert text==ref.emit(v,plan)[0]
        if verdict=="identity established":
            assert checked["object_sha256"]==digest(obj)
        responses[label]=dict(source=source,plan=plan,object_hex=obj.hex(),verdict=verdict,vm_steps=steps)
    return {"limits":limits,"probes":responses}


def main():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("Run with -I -S -B")
    t = module("plan", PLAN)
    identity = module("identity", IDENTITY)
    verify = t.p.setup(CHECKOUT)
    data = [case for f,key in FILES.items() for case in json.loads(load(BASE/f,key))["cases"]]
    assert len(data) == 96
    active = [True]
    sys.addaudithook(lambda event, args: t.p.audit(event,args) if active[0] else None)
    results = []
    for i,item in enumerate(data):
        args = arguments(t,item)
        assert t.match(args,t.schemas[t.CHECK])
        receipt = t.check(args)
        assert receipt["object_sha256"] == digest(bytes.fromhex(item["object_hex"]))
        results.append(receipt)
        if (i+1)%16 == 0:
            print(i+1, "checked",file=sys.stderr)
    controls = verify_controls(t, identity, data[0])
    controls.update(probes(t))
    active[0] = False
    verify()
    load(BASE/"agent-machine/plan.py", PLAN)
    load(BASE/"agent-machine/identity.py", IDENTITY)
    print(json.dumps(dict(plan=PLAN,identity=IDENTITY,hepta=t.p.HEAD,files=FILES,
                          controls=controls,receipts=results),sort_keys=True,separators=(",",":")))


if __name__ == "__main__":
    main()
