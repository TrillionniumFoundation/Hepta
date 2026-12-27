"""Read pinned input files as data. No import or execution of upstream Python."""
from hashlib import sha256
import json
from pathlib import Path
import re

if __package__ in (None,""):
    from isa import BV, MASK, app, bv, need
else:
    from .isa import BV, MASK, app, bv, need

ROOT = Path(__file__).resolve().parent.parent
PINS = {
    "choices/arm23.plan": "0da06b49cc1c87327b13310f3f7a90366c4937e800acb3a15b2efe0e1d41b33e",
    "choices/armmax.plan": "f24959f194bd06ae372c59279ba6b5afd3b3a67da50c265ea156a631545597cf",
    "choices/model.py": "79ab3da56b1bd18d1c1ddcdb451ee036ee9fb8fbaf5e709d577913fdc1989a1c",
    "choices/objects.json": "652f04e6ac436fcd7fd9e422774e7ab5e89cd1725471f22b8892eab6655f7375",
    "choices/p26.plan": "16032087a1e402bd0fa4edfdd06cbc3b186da63b6181ac49a277280b4b9f152c",
    "choices/p27.plan": "eb9f9e21e4ffe8edec6cf13387dcbb175e91cb598ace4ce6568996922d2004ca",
    "source/INTERVAL_SELECTOR.core.json": "a21e9f6bfeb7f84c87303ce949474ac900e61a8c220442221673db79f44ac81a",
    "source/interval27.hepta": "84bbf58135668d0e6686109f520bd0fca1ad91a65febc18e85b78f28bda53b3f",
    "source/interval29.hepta": "1a48b1de78a91b4f7d34c1c131c64e2d4a4eb865560c5e799c5ec814b1b431e7",
    "source/observed.json": "4a2df18adf64ad3fe67f1449c7ea25fc8cb344e1549c9d9ef2b4a728fddefb95"
}
CORE = "10401d7b61d6707e4a54703cf944ba95cbbc29468e22bd5ce08a68b95be52c74"
NAME = "wsp_terminal_interval"
PARAMS = ("parent_action","lower_bits","upper_bits")
# (source plan, calling convention, number of instructions)
BODIES = {
    "sysv": ("p27","sysv",27), "win": ("p27","win",27),
    "sysv26": ("p26","sysv",26), "win26": ("p26","win",26),
    "arm": ("arm23","arm",23), "armmax": ("armmax","arm",23)
}
Z, H, ONE = 1 << 63, 0x3fe0000000000000, 0x3ff0000000000000


def sha(blob):
    return sha256(blob).hexdigest()


def files():
    data = {}
    for name, digest in PINS.items():
        path = ROOT / ("hia_interval_" + name)
        need(path.is_file() and not path.is_symlink() and path.stat().st_size < 32768, name)
        blob = path.read_bytes()
        need(sha(blob)==digest, "identity: " + name)
        data[name] = blob
    return data


def bodies(data):
    # Read the exact literal table as JSON text. Never execute model.py or use its simulator.
    table, = re.findall(rb"^REFERENCES = (\{\n.*?^\})\n", data["choices/model.py"], re.M|re.S)
    texts = {k:bytes.fromhex(s) for k,s in json.loads(table).items()}
    receipt = json.loads(data["choices/objects.json"])
    need(receipt["core"]==CORE and not receipt["target_execution"] and not receipt["linked"],
         "object receipt scope")
    records = receipt["objects"]
    need(set(texts)==set(BODIES) and len(set(texts.values()))==6 and len(records)==16, "inventory")
    for name,(plan,abi,count) in BODIES.items():
        raw = texts[name]
        rows = data["choices/"+plan+".plan"].decode("ascii").splitlines()
        expected = (["target aarch64 aapcs64", "x0","x1","x2"] if abi=="arm"
                    else ["target x86_64-unknown-linux-gnu sysv-amd64", "rdi","rsi","rdx"])
        need(rows[1:7] == [expected[0], "core "+CORE, "entry "+NAME,
             *(f"bind {p} {r}" for p,r in zip(PARAMS,expected[1:],strict=True))]
             and len(rows)==count+(7 if abi=="arm" else 8), "plan header or count")
        if abi=="arm":
            platforms = ("aarch64-linux-android", "aarch64-unknown-linux-gnu", "arm64-apple-ios16",
                         "arm64-apple-ios16-simulator","arm64-apple-macos13","windows-arm64")
        else:
            platforms = ("linux-x64" if abi=="sysv" else "windows-x64",)
        for platform in platforms:
            item = records[plan+"-"+platform]
            need(item["leaf"]==name and item["text_bytes"]==len(raw)
                 and item["text_sha256"]==sha(raw), "recorded body mismatch")
    return texts


def cores(data):
    # The 27-op document is reconstructed by the two visible SSA substitutions.
    # Reprint both documents in the exact restricted v2 spelling and compare source bytes.
    raw = data["source/INTERVAL_SELECTOR.core.json"]
    need(raw.endswith(b"\n") and sha(raw[:-1])==CORE, "upstream Core")
    meta = json.loads(data["source/observed.json"])
    pair = {}
    for size in (29,27):
        doc = json.loads(raw)
        fn, = doc["functions"]
        block, = fn["blocks"]
        params = [dict(name=p,type="u64") for p in PARAMS]
        need(fn["name"]==NAME and fn["params"]==block["params"]==params
             and fn["returns"]==["u64"] and not fn["effects"]
             and fn["entry"]==block["id"]=="entry" and doc["exports"]==[NAME]
             and block["term"]=={"op":"ret","values":["result"]}, "closed Core")
        ops = block["ops"]
        if size==27:
            for side in ("lower", "upper"):
                obsolete = {side+"_nonnegative",side+"_valid"}
                ops[:] = [op for op in ops if op["out"][0]["name"] not in obsolete]
                pos, = [i for i,op in enumerate(ops) if op["out"][0]["name"]==side+"_normalized"]
                ops.insert(pos+1, dict(op="compare.le",args=[side+"_normalized","one_bits"],
                                       attrs={}, out=[dict(name=side+"_valid",type="bool")]))
        encoded = json.dumps(doc,separators=(",",":"),sort_keys=True).encode()
        pin = meta["programs"][str(size)]
        need(len(ops)==size and sha(encoded)==pin["core_sha256"], "canonical Core")
        text = [f"hia-asm.v2 {doc['schema']} {NAME}", f"exports({NAME})",
                f"fn {NAME}(" + ",".join(p+":u64" for p in PARAMS)
                + ") -> (u64) effects() entry(entry)", "block entry(*)"]
        for op in ops:
            dst, = op["out"]
            line = f"  {dst['name']}:{dst['type']} = {op['op']}(" + ",".join(op["args"]) + ")"
            if op["attrs"]:
                line += " " + json.dumps(op["attrs"],separators=(",",":"))
            text.append(line)
        src = ("\n".join([*text,"  ret(result)","end"])+"\n").encode()
        need(src==data[f"source/interval{size}.hepta"] and sha(src)==pin["source_sha256"], "v2 bytes")
        pair[size] = ops
    return pair


def translate_core(circuit, ops):
    env = dict(zip(PARAMS,("p","l","u"),strict=True))
    sorts = {p:"u64" for p in PARAMS}
    opset = {"compare.eq":"=", "compare.le":"bvule", "compare.ge":"bvuge", "compare.gt":"bvugt",
             "bool.and":"and", "bool.or":"or", "select":"ite"}
    for op in ops:
        out, = op["out"]
        symbol, typ = out["name"], out["type"]
        code = op["op"]
        args = [env[k] for k in op["args"]]
        kinds = [sorts[k] for k in op["args"]]
        need(symbol not in env and typ in ("u64","bool"), "SSA")
        if code=="const":
            x = op["attrs"]["value"]
            need(not args and typ=="u64" and type(x) is int and 0<=x<=MASK, "constant")
            expression = bv(x)
        else:
            if code=="select":
                inputs, output = ["bool","u64","u64"], "u64"
            else:
                inputs, output = (["bool"] if code.startswith("bool.") else ["u64"])*2, "bool"
            need(not op["attrs"] and kinds==inputs and typ==output and code in opset, "Core subset")
            expression = app(opset[code], *args)
        env[symbol] = circuit.let(expression, "Bool" if typ=="bool" else BV)
        sorts[symbol] = typ
    return env["result"]


def rule(circuit):
    # Independent piecewise condition on raw u64 encodings. Invalid actions dominate.
    def norm(x):
        magnitude = app("bvand", x, bv(Z-1))
        return circuit.let(app("ite", app("=",magnitude,bv(0)), bv(0), x))
    lo, hi = norm("l"), norm("u")
    cases = [
        (app("bvuge","p",bv(6)), 7),
        (app("or", app("bvugt",lo,bv(ONE)), app("bvugt",hi,bv(ONE))), 6),
        (app("bvugt",lo,hi), 8),
        (app("and", app("=","p",bv(4)), app("bvugt",lo,bv(H))), 5),
        (app("and", app("=","p",bv(5)), app("bvult",hi,bv(H))), 4),
    ]
    answer = "p"
    for condition, value in reversed(cases):
        answer = app("ite", condition, bv(value), answer)
    return circuit.let(answer)
