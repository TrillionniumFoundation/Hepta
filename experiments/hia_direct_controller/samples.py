"""Generate compact catalog instances, checked independently with JSON Schema 2020-12."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def combine(a,b):
    merged = {**a, **b}
    if "properties" in a and "properties" in b:
        merged["properties"] = {**a["properties"],**b["properties"]}
        for key in a["properties"].keys() & b["properties"].keys():
            merged["properties"][key]=combine(a["properties"][key],b["properties"][key])
    merged["required"]=list(dict.fromkeys(a.get("required",[])+b.get("required",[])))
    return merged


def witness(s, index=0):
    if "const" in s:
        return s["const"]
    if "enum" in s:
        return s["enum"][0]
    for k in ("oneOf","anyOf"):
        if k in s:
            top = dict(s)
            options = top.pop(k)
            return witness(combine(top, options[index]))
    kind=s.get("type","object")
    if kind=="object":
        return {k:witness(s["properties"][k]) for k in s.get("required",[])}
    if kind=="array":
        return [witness(s.get("contains",s["items"])) for _ in range(s.get("minItems",0))]
    if kind=="string":
        pattern=s.get("pattern","")
        if pattern.startswith("^[0-9a-f]"):
            return "a"*64
        if pattern.startswith("^hia:"):
            return "hia://artifacts/item"
        if pattern.startswith("^(0|"):
            return "0"
        return "x"*max(1,s.get("minLength",1))
    if kind=="integer":
        return s.get("minimum",0)
    return {"null":None,"boolean":False}[kind]


def cases(raw):
    from jsonschema import Draft202012Validator
    if sha256(raw).hexdigest() != "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9":
        raise ValueError("catalog")
    for role,tool in enumerate(json.loads(raw)["tools"],1):
        for field in ["inputSchema","outputSchema"]:
            spec=tool[field]
            check=Draft202012Validator(spec)
            for index in range(len(spec.get("oneOf",[None]))):
                row=witness(spec,index)
                errors=list(check.iter_errors(row))
                if errors:
                    raise ValueError((role,field,index,errors[0].message[:100]))
                yield role,field,index,row


if __name__=="__main__":
    data=list(cases(Path(sys.argv[1]).read_bytes()))
    if len(data)!=60:
        raise ValueError("sample coverage")
    print(json.dumps(data,separators=(",",":"),sort_keys=True))
