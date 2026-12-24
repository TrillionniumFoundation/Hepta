"""Experimental exact-integer discovery transport. Not a registered MCP route."""
import copy, hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path

import jsonschema

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_x64_constant_division_plan import PLAN_SCHEMA as X1, build_verified_constant_division_object as x1
from hepta.hia_x64_constant_division_v2_plan import PLAN_SCHEMA as X2, build_verified_constant_division_v2_object as x2
from hepta.hia_arm64_constant_division_plan import PLAN_SCHEMA as A1, build_verified_arm64_constant_division_object as a1

MAX_U64 = (1 << 64) - 1
WIRE = "hepta.hia.experimental.explicit-plan-exact-wire.v1"
PIN = re.compile(r"(?:0|[1-9][0-9]{0,19})", re.ASCII)

def encode_json(v):
    return json.dumps(v, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")

def unique_pairs(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("duplicate name")
        d[k] = v
    return d

def exact_decode(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= 4096:
        raise ValueError("bounded immutable plan required")
    return json.loads(raw.decode("ascii"), object_pairs_hook=unique_pairs,
                      parse_float=lambda _: (_ for _ in ()).throw(ValueError("float refused")),
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite refused")))

def decimal_u64(v, lower):
    if type(v) is not str or not PIN.fullmatch(v):
        raise ValueError("canonical decimal string required")
    n = int(v)
    if not lower <= n <= MAX_U64:
        raise ValueError("u64 range")
    return n

def wire_profile(schema):
    p = copy.deepcopy(schema)
    for form in p.get("oneOf", [p]):
        for k in ("divisor", "magic"):
            if k in form["properties"]:
                form["properties"][k] = {"type": "string", "pattern": r"^(?:0|[1-9][0-9]{0,19})$",
                                         "minLength": 1, "maxLength": 20,
                                         "description": "Canonical ASCII decimal unsigned 64-bit; exact range checked by receiver."}
        form["properties"]["transport"] = {"const": WIRE}
        form["required"].append("transport")
    return p

def to_wire(p):
    return {"transport": WIRE, **{k: str(v) if k in {"divisor", "magic"} else v for k,v in p.items()}}

def from_wire(raw, profiles):
    row = exact_decode(raw)
    if type(row) is not dict or row.get("transport") != WIRE or row.get("schema") not in profiles:
        raise ValueError("explicit versioned profile required")
    try:
        jsonschema.Draft202012Validator(profiles[row["schema"]]).validate(row)
    except jsonschema.ValidationError as exc:
        raise ValueError("wire schema refused") from exc
    plan = dict(row)
    del plan["transport"]
    plan["divisor"] = decimal_u64(plan["divisor"],2)
    if "magic" in plan:
        plan["magic"] = decimal_u64(plan["magic"],1)
    if type(plan["shift"]) is not int:
        raise ValueError("integer shift required")
    return plan

def run():
    m = json.loads((HERE/"manifest.json").read_bytes())
    # Do not trust an ambient shim or new bytes merely because its API has same name.
    for row in m["source_identity"].values():
        for name, pin in row["files"].items():
            raw = (ROOT/name).read_bytes()
            assert {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()} == pin
    profiles = {k:wire_profile(v) for k,v in m["profiles"].items()}
    for p in profiles.values(): jsonschema.Draft202012Validator.check_schema(p)
    rows = []
    negative = 0; actual_wrong = 0
    prior_numeric_loss = 0
    node = r'let s="";process.stdin.on("data",d=>s+=d);process.stdin.on("end",()=>process.stdout.write(JSON.stringify(JSON.parse(s))))'
    def js_relay(raw):
        return subprocess.run(["node","-e",node],input=raw,stdout=subprocess.PIPE,check=True,timeout=10).stdout
    with tempfile.TemporaryDirectory(prefix="hia-wire-discovery-") as tmp:
        for i,example in enumerate(m["verified_examples"]):
            original = example["plan"]
            old_relay = json.loads(js_relay(encode_json(original)))
            if old_relay != original:
                prior_numeric_loss += 1
            wire = to_wire(original)
            relayed = js_relay(encode_json(wire))
            recovered = from_wire(relayed,profiles)
            assert recovered == original and encode_json(recovered)==encode_json(original)
            program = assemble_program(example["canonical_source"].encode())
            assert program.sha256 == example["core_sha256"]
            def build(p,d):
                raw=encode_json(p)
                schema=p["schema"]
                return x1(program,d,machine_plan=raw) if schema==X1 else x2(program,d,machine_plan=raw) if schema==X2 else a1(program,d,target=example["target"],machine_plan=raw)
            dest = Path(tmp)/f"{i}.o"
            res = build(recovered,dest)
            assert res["ok"] and not res["production_activated"] and res["status"]=="verified_object_published_not_executed"
            assert hashlib.sha256(dest.read_bytes()).hexdigest()==example["artifact_sha256"]
            invalid = [{**wire,"divisor":original["divisor"]},{**wire,"divisor":"02"},{**wire,"divisor":"２"},
                       {**wire,"divisor":"18446744073709551616"},{**wire,"divisor":"1"},{**wire,"shift":True},
                       {**wire,"shift":64},{**wire,"transport":""},{**wire,"other":1}]
            if "magic" in original:
                invalid += [{**wire,"magic":original["magic"]},{**wire,"magic":"0"},{**wire,"magic":"18446744073709551616"}]
            invalid_raw = [encode_json(v) for v in invalid]
            invalid_raw += [encode_json(wire)[:-1]+b',"divisor":"2"}',encode_json(wire).replace(b'"shift":',b'"shift":1.5,"other_shift":')]
            for bad in invalid_raw:
                try:from_wire(bad,profiles)
                except (ValueError,UnicodeError): negative += 1
                else:raise RuntimeError("malformed wire admitted")
            wrong = {**wire,"core_sha256":"f"*64}
            badplan = from_wire(js_relay(encode_json(wrong)),profiles)
            absent = Path(tmp)/f"{i}-bad.o"
            try:build(badplan,absent)
            except ValueError:
                assert not absent.exists(); actual_wrong+=1
            else:raise RuntimeError("wrong source plan admitted")
            rows.append({"wire":wire,"target":example["target"],"artifact_sha256":example["artifact_sha256"],
                         "exact_plan_sha256":hashlib.sha256(encode_json(recovered)).hexdigest(),"prior_numeric_loss":old_relay!=original})
    out = {"schema":WIRE,"profiles":profiles,"source_identity":m["source_identity"],
           "authority":{"registered":False,"default":False,"installed":False,"execution":False,"production":False},
           "actual":{"js_relay_roundtrip":len(rows),"original_numeric_json_loss":prior_numeric_loss,
                     "verified_exact_create_only_objects":len(rows),"malformed_transport_refusals":negative,
                     "wrong_source_actual_refusals":actual_wrong},"rows":rows}
    (HERE/"wire-manifest.json").write_bytes(json.dumps(out,indent=2,sort_keys=True).encode()+b"\n")
    print(json.dumps(out["actual"],sort_keys=True))

if __name__=="__main__":run()
