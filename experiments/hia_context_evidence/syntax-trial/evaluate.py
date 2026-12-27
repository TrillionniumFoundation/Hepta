"""Original v2 -> opt-in notation -> exact v2 -> official Core and direct ET_REL."""
import base64
import json
import re
import zlib
from hepta import hia_agent_assembly as official
from hepta.hia_program_native import emit_program_machine, emit_assembly_machine_with_map
import trial

LEXEME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*|[0-9]+|->|[{}()+*=,\-:]")
PIN_INITIAL = "03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be"
PIN_SELECTED = "ff31c848a4775cf017f801eb91cec634315687b8f3a71ab4bfa98c17d6715e64"
digest = trial.digest


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def metrics(raw):
    tokens = []
    for line in raw.decode().split("\n"):
        code = line.partition("#")[0]
        check(not LEXEME.sub("",code).strip(),"incomplete lexical coverage")
        tokens.extend(LEXEME.findall(code))
    return {"sha256":digest(raw),"bytes":len(raw),"lexemes":len(tokens),"lines":len(raw.splitlines())}


def extract(raw,span):
    start,end = span["byte_start"],span["byte_end"]
    check(0<=start<end<=len(raw),"bad original byte range")
    check(raw[:start].count(b"\n")+1==span["line"]==span["end_line"],"bad original line")
    prefix = raw[:start].split(b"\n")[-1].decode()
    text = raw[start:end].decode()
    check("\n" not in text and len(prefix)+1==span["column"]
          and len(prefix+text)+1==span["end_column"],"bad Unicode columns")
    return text


def positions(original,shorthand,plain,mapping):
    if original==shorthand:
        check(plain==mapping,"unchanged source map")
        return []
    check(mapping["mapping_grants_admission"] is False and mapping["expanded_sha256"]==digest(original)
          and mapping["source_sha256"]==digest(shorthand),"trial map binding")
    check([p["expanded"] for p in mapping["pairs"]]==plain["nodes"],"official node order or fields")
    for name,value in (("mode","wrap"),("type","u64"),("open","{"),("close","}")):
        check(extract(shorthand,mapping["delimiters"][name])==value,"wrong delimiter")
    instructions = []
    for pair in mapping["pairs"]:
        old,new = pair["expanded"],pair["authored"]
        check(old["path"]==new["path"] and old["kind"]==new["kind"],"path drift")
        a,b = extract(original,old),extract(shorthand,new)
        if new["kind"]=="instruction":
            op = mapping["operators"][len(instructions)]
            check(new["path"]==op["path"],"wrong operator location")
            if op["symbol"] is None:
                check(re.fullmatch(r"\w+ = [0-9]+",b) and b.replace(" = ",":u64 = const ")==a,"literal span")
            else:
                sign = extract(shorthand,op["symbol"])
                parts = b.split()
                check(len(parts)==5 and parts[1]=="=" and parts[3]==sign
                      and a==f"{parts[0]}:u64 = int.{trial.OPS[sign]}.wrap({parts[2]},{parts[4]})",
                      "operator span")
            instructions.append(pair)
        else:
            check(a==b,"identifier, literal or unmodified source span drift")
    return instructions


def object_ranges(original,checked,expanded,instructions):
    direct = emit_program_machine(checked)
    other,official_map = emit_assembly_machine_with_map(expanded)
    check(direct.object_bytes==other.object_bytes and direct.text_bytes==other.text_bytes and
          official_map["source_sha256"]==digest(original) and official_map["core_sha256"]==checked.sha256 and
          digest(other.object_bytes)==official_map["object_sha256"] and
          digest(other.text_bytes)==official_map["machine_text_sha256"] and
          official_map["operation_inventory_complete"] and not official_map["mapping_grants_admission"],
          "official default object mismatch")
    ranges = []
    for node,pair in zip(official_map["nodes"],instructions,strict=True):
        check(node["source"]==pair["expanded"] and node["path"]==pair["authored"]["path"]
              and node["status"]=="mapped","actual machine instruction origin differs")
        check(node["locations"],"no instruction bytes")
        for loc in node["locations"]:
            body = other.text_bytes[loc["section_offset_start"]:loc["section_offset_end"]]
            check(body and loc["section_name"]==".text" and digest(body)==loc["bytes_sha256"] and
                  body==other.object_bytes[loc["object_file_offset_start"]:loc["object_file_offset_end"]],
                  "wrong physical object span")
        ranges.append({"authored":pair["authored"],"locations":node["locations"]})
    return {"object_sha256":digest(direct.object_bytes),"machine_text_sha256":digest(direct.text_bytes),
            "target":official_map["target"],"machine_ranges":ranges,"unmapped":official_map["unmapped"],
            "qualifies_execution":False}


def evaluate(name,source,core):
    ordinary,origin = official.assemble_program_with_map(source)
    check(ordinary.sha256==core,"frozen input differs")
    for mode in (False,True):
        p,unchanged,m = trial.translate(source,opt_in=mode)
        check(unchanged==source and p.canonical_bytes==ordinary.canonical_bytes and m==origin,
              "original routing differs")
    short = trial.compress(source)
    if short!=source:
        check(not official.diagnose_assembly(short)["accepted"] and
              not trial.diagnose(short)["accepted"],"new notation enabled without explicit selection")
    candidate,expanded,locations = trial.translate(short,opt_in=True)
    check(source==expanded and trial.compress(expanded)==short and
          candidate.canonical_bytes==ordinary.canonical_bytes and candidate.sha256==core,
          "not an exact source and Core round trip")
    instructions = positions(source,short,origin,locations)
    count = len(ordinary.as_dict()["functions"][0]["blocks"][0]["ops"])
    check(len(instructions)==count,"instruction inventory")
    obj = object_ranges(source,ordinary,expanded,instructions)
    all_maps = canonical({"mapping":locations,"object":obj})
    return {"function":name,"core_sha256":core,"original":metrics(source),"trial":metrics(short),
            "shorthand":short.decode(),"expanded_source_equal":True,"canonical_core_equal":True,
            "direct_object_equal":True,"object_sha256":obj["object_sha256"],
            "machine_text_sha256":obj["machine_text_sha256"],"group_used":source!=short,
            "mapped_instructions":count,"official_nodes":len(origin["nodes"]),
            "maps_sha256":digest(all_maps),"maps_zlib_base64":base64.b64encode(zlib.compress(all_maps,9)).decode()}


def totals(items):
    check(len(items)==len({r["function"] for r in items})==47,"suite identity")
    result = {"cases":len(items),"groups":sum(r["group_used"] for r in items),
              "mapped_instructions":sum(r["mapped_instructions"] for r in items),
              "official_nodes":sum(r["official_nodes"] for r in items)}
    for field in ("bytes","lines","lexemes"):
        a = sum(r["original"][field] for r in items)
        b = sum(r["trial"][field] for r in items)
        deltas = [r["trial"][field]-r["original"][field] for r in items]
        result[field] = dict(original=a,trial=b,saved=a-b,fewer=sum(n<0 for n in deltas),
                             equal=sum(n==0 for n in deltas),more=sum(n>0 for n in deltas))
    return result


def corpus(first,second):
    check(digest(first)==PIN_INITIAL and digest(second)==PIN_SELECTED,"frozen sets differ")
    base = {r["case"]:r for r in json.loads(first)["cases"] if r["mode"]=="automatic"}
    final = {r["name"]:r for r in json.loads(second)["cases"]}
    check(list(base)==list(final) and len(base)==47,"paired case order")
    suites = {"original":[],"selected":[]}
    known = {}
    for name,case in base.items():
        a = case["source"].encode()
        b = final[name]["source"].encode()
        check(digest(a)==final[name]["source_sha256"] and digest(b)==final[name]["selected_source_sha256"]
              and (a!=b)==final[name]["changed"],"source relation")
        for key,text,core in (("original",a,case["assessment"]["proof"]["core_sha256"]),
                              ("selected",b,final[name]["candidate_assessment"]["proof"]["core_sha256"])):
            item = evaluate(name,text,core)
            check(item["machine_text_sha256"]==case["default_program_text_sha256"] if key=="original" else True,
                  "original default direct text changed")
            if text in known:
                check(item==known[text],"same input did not reproduce the same result")
            known[text] = item
            suites[key].append(item)
    check(len(known)==75,"distinct source count")
    return suites
