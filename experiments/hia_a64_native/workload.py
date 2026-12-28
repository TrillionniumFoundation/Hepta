"""Actual device replay of the predecessor's compiler and Agent requests."""
import importlib.util
import json
from pathlib import Path

import native
from native import Case, cycle, need, pin, HERE
from pins import PINS
import author
import wide

PRIOR = HERE.parent/"hia_compiler_android"
RECEIPT = "23e4b1893ed6591ec8092ce323c302327b78c8d49916e2359ccd6c11935c485c"


def predecessor():
    old = (PRIOR/"results.json").read_bytes()
    need(pin(old) == RECEIPT, "original request and result set")
    spec = importlib.util.spec_from_file_location("cross_reference", PRIOR/"run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, json.loads(old)


def adapter(raw, dispatch):
    """Set the observer workspace fields in HIA, keeping the original request intact."""
    n = len(wide.admit(raw).doc["functions"])
    code = """
def driver(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 64:
        return INVALID
    mode = byte(w, 0)
    fill_range(w, 0, length(w), 0)
    store_word(w, 40, mode & 3)
"""
    if dispatch:
        code += "    store_word(w, 0, mode >> 2)\n"
    else:
        code += "    store_word(w, 48, 1048576)\n    store_word(w, 56, 128)\n"
    code += """
    return original(s, o, w)

def original(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    return 0
"""
    wrapper = author.source(text=code, module="driver_dispatch" if dispatch else "driver_json")
    wrapper = wrapper[:wrapper.index(b"fn f1(")].replace(b'"function":"f1"', b'"function":"f%d"' % n)
    body = raw.split(b"\n", 1)[1]
    first, rest = body.split(b"fn f1(", 1)
    need(body.count(b"fn f0(") == 1 and first.startswith(b"fn f0("), "entry")
    out = wrapper+b"fn f1("+rest+first.replace(b"fn f0(", b"fn f%d(" % n)
    transformed = wide.admit(out)
    need(len(transformed.doc["functions"]) == n+1, "HIA workspace adapter")
    return out


def tools(root):
    selected = {k:(root/path).read_bytes() for k, path in cycle.link.prior.PROGRAMS.items()}
    for k in ("json", "dispatch"):
        selected[k+"_driver"] = adapter(selected[k], k == "dispatch")
    return selected


def replay(root, q, batch, executables):
    module, expected = predecessor()
    old = iter(expected["android"]["runs"])

    def invoke(key, requests):
        prior = next(old)
        need(key == prior["tool"], "same tool")
        specimens = []
        role = key+"_driver" if key in ("json", "dispatch") else key
        for request, row in zip(requests, prior["rows"], strict=True):
            need(request.key == row["key"] and pin(request.src) == row["input_sha256"] and
                 request.fill == row["fill"] and request.cap == row["cap"] and request.size == row["workspace"]
                 and request.profile == row["profile"] and request.phase == row["phase"] and
                 request.route == row["route"] and (request.error or request.route or row["output_bytes"])
                 == row["return_u64"], "held request "+request.key)
            fill = request.profile+4*request.phase if key != role else request.fill
            if key != role:
                need(request.fill == 0, "reserved workspace selector")
            specimens.append(Case(request.key, request.src, b"\xa5"*request.route, cap=request.cap, fill=fill,
                                  area=request.size, rc=row["return_u64"],
                                  digest=row["output_sha256"] if row["output_bytes"] else ""))
        actual = batch(executables[role], specimens)
        for row in prior["rows"]:
            if row["route"]:
                actual[row["key"]] = b""
            need(pin(actual[row["key"]]) == row["output_sha256"], "result "+row["key"])
        return actual

    outputs, calls = module.stages(root, q, invoke)
    need(next(old, None) is None and len(calls) == len(outputs) == 96, "complete historical workload")
    inventory = q.inspect_selfhost_object(outputs["object"])
    need(inventory == expected["verification"]["compiler_object"] and
         outputs["object"][64:64+628108] == outputs["selfhost"] == outputs["selfhost-restart"],
         "flat text and compiler object")
    need(all(pin(outputs[k]) == digest for k, digest in PINS.items()), "historical x86 output digests")
    return dict(calls=len(calls), target="Linux x86-64", prior=RECEIPT, compiler_object=inventory,
                products={k:pin(outputs[k]) for k in PINS})
