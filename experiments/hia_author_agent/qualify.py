# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline Linux x86-64 regression. Print a report only after all checks."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

BRIDGE = "9a1f25d5aea3a03a706aad5a71545b3ca13cc48999c85903d833b2489070a673"
CASES = "edd0b6907d0f84aa2645a314a0ae25631569cb236df9de97349fe0a1789d1bfc"
FLAT = "f496ddea675db4918ba422c335a4852583c27261ed0b3511439d0dce5d693266"

# Two fixed, trusted programs. Only G3 assembly runs for the buffer example.
MACHINE = """hia-asm.v1 hepta.hia.program.v9 learn
fn f0(p:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,w:mutbuf)
  x:u32 = const() {"value":7}
  result:u32 = call(x) {"function":"f1"}
  ret(result)
end
fn f1(a:u32) -> (u32) effects() entry(second)
block second(a:u32)
  inc:u32 = const() {"value":1}
  final:u32 = int.add.wrap(a,inc)
  ret(final)
end
"""
EXPORTED = """# Exact conveniences, explicit semantics
hia-asm.v2 hepta.hia.program.v9 add_three
exports(transform)
fn helper(x:u8) -> (u8) effects() entry(start)
block start(*)
  three:u8 = const 3
  result:u8 = int.add.wrap(x,three)
  ret(result)
end
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  result:u8 = call helper(x) # explicit typed call
  ret(result)
end
"""
BLOCK = """hia-asm.v2 hepta.hia.program.v9 blocks
fn make(x:u8) -> (u8) effects() entry(start)
block start(*)
  jump second()
block second(*)
  two:u8 = const 2
  ret(two)
end
"""


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def main(root, g3):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python3 -IB")
    bridge = Path(__file__).resolve().with_name("bridge.py")
    need(not bridge.is_symlink() and sha256(bridge.read_bytes()).hexdigest() == BRIDGE, "bridge pin")
    lib = runpy.run_path(str(bridge))
    digest, route, wire = lib["digest"], lib["route"], lib["wire"]
    ex, v1, v2 = lib["EXAMPLE"], lib["V1"], lib["V2"]
    app = lib["Bridge"](root, g3)
    from hepta.cli import hia_main
    from hepta.hia_program_runtime import execute_program
    cases = json.loads(lib["pinned"](root / "tests/fixtures/hia_source_locations/cases.json", CASES))["cases"]
    need(len(cases) == 36, "case count")
    requests = 0
    transcript = sha256()
    negative = []

    def ask(request, *, denied=None):
        nonlocal requests
        raw = request if type(request) is bytes else wire(request)
        result = app.respond(raw)
        receipt = json.loads(result)
        transcript.update(sha256(raw).digest() + sha256(result).digest())
        requests += 1
        need(receipt["schema"] == lib["SCHEMA"], "schema")
        if denied is not None:
            need(receipt["ok"] is False and "error" in receipt and "result" not in receipt, denied)
            negative.append(denied)
            return
        need(receipt["ok"] is True, (request.get("tool"), receipt.get("error")))
        return receipt["result"]

    def call(tool, source, *, denied=None, **args):
        if tool != "diagnose":
            args.setdefault("source_sha256", digest(source.encode()))
        return ask(route(tool, source=source, **args), denied=denied)

    paths = 0

    def reversible(before, to):
        nonlocal paths
        changed = call("convert", before, to=to)
        need(changed["version"] == to, "output version")
        a = app.asm.assemble_program(before)
        b = app.asm.assemble_program(changed["source"])
        need(changed["core_sha256"] == a.sha256 and a.canonical_bytes == b.canonical_bytes, "Core drift")
        original = call("restore", changed["source"], original_sha256=digest(before.encode()),
                        inverse=changed["inverse"])
        need(original["source"].encode() == before.encode() and original["core_sha256"] == a.sha256,
             "source bytes changed")
        need(original["version"] == app.asm.declared_assembly_header(before), "restored version")
        paths += 1
        return changed

    profile = ask(route("describe"))
    need(set(profile["fields"]) == set(lib["FIELDS"]), "discovery")
    accepted, migration, single = (ask(sample) for sample in profile["examples"])
    need(accepted["accepted"] and accepted["core_sha256"] == migration["core_sha256"], "example")
    need(" = const() " in migration["source"] and "block start(x:u8)" in migration["source"], "canonical")
    need("check-assembly" in profile["default_actions"] and single["response_shape"] == "fields",
         "CLI/edit discovery")
    exact, projected, unknown = 0, 0, 0
    for case in cases:
        original = case["source"]
        report = call("diagnose", original)
        need(report["accepted"] is False and report["diagnostic"]["code"] == case["v1_code"], case["id"])
        need(report["diagnostic"] == app.asm.diagnose_assembly(original)["diagnostic"], "lost diagnostic")
        primary = report["primary"]
        if primary is None:
            unknown += 1
        else:
            projected += 1
        for span in ([primary] if primary else []) + report["related"]:
            a, b = span["start_byte"], span["end_byte"]
            read = call("read", original, start_byte=a, end_byte=b)
            need(read["span"] == span and span["text"].encode() == original.encode()[a:b], "bad read")
        if "primary" in case["labels"]:
            need(primary is not None and any(
                (primary["line"], primary["byte_column"], primary["start_byte"], primary["end_byte"])
                == (label["line"], label["column"], label["start_byte"], label["end_byte"])
                for label in case["labels"]["primary"]), case["id"])
            exact += 1
        fixed = case["corrected"]
        compact = reversible(fixed, v2)
        reversible(compact["source"], v1)
    need(exact == 24 and projected + unknown == 36, "diagnostic count")

    source = ("# \u4e2d\u6587 notes\n" + EXPORTED).replace("\n", "\r\n").rstrip()
    explicit = reversible(source, v1)
    compact = reversible(explicit["source"], v2)
    need("call helper(x)" in compact["source"] and "const 3" in compact["source"]
         and "exports(transform)" in compact["source"] and "#" not in compact["source"], "typed sugar")
    need(reversible(compact["source"], v2)["source"] == compact["source"], "unstable v2")
    need(reversible(explicit["source"], v1)["source"] == explicit["source"], "unstable v1")
    i = source.encode().index(b"notes")
    pos = call("read", source, start_byte=i, end_byte=i+5)["span"]
    need((pos["line"], pos["column"], pos["byte_column"], pos["text"]) == (1, 6, 10, "notes"), "UTF-8")
    n = len(source.encode())
    need(call("read", source, start_byte=n, end_byte=n)["span"]["text"] == "", "EOF")
    call("read", source, start_byte=3, end_byte=i, denied="split UTF-8")
    call("read", source, start_byte=-1, end_byte=i, denied="negative offset")
    call("read", source, start_byte=True, end_byte=i, denied="bool offset")
    call("read", source, start_byte=5, end_byte=4, denied="reversed range")
    call("read", source, start_byte=0, end_byte=n+1, denied="past EOF")
    call("read", source, start_byte=0, end_byte=i, source_sha256="0"*64, denied="stale source")
    call("convert", source, to="hia-asm.v3", denied="unsupported version")
    inverse = explicit["inverse"]
    original_sha = digest(source.encode())
    call("restore", explicit["source"], original_sha256="0"*64, inverse=inverse, denied="wrong original")
    call("restore", explicit["source"], original_sha256=original_sha,
         inverse=dict(inverse, replacement=inverse["replacement"]+" "), denied="inverse bytes")
    call("restore", explicit["source"], original_sha256=original_sha,
         inverse=dict(inverse, core_sha256="0"*64), denied="inverse binding")
    call("restore", explicit["source"]+"\n", original_sha256=original_sha,
         inverse=inverse, denied="changed rendered bytes")

    malformed = ex.replace("const 1", "const +1")
    fixes = [(malformed, ex, "+"), (ex.replace(v2, v1), ex, "1"),
             (BLOCK, BLOCK.replace("second(*)", "second()"), "*")]
    for invalid, valid, token in fixes:
        problem = call("diagnose", invalid)
        need(not problem["accepted"] and problem["primary"] is not None and problem["advice"], "location")
        proposal = problem["proposal"]
        need(proposal and proposal["span"]["text"] == token, "wrong repair span")
        recovered = call("repair", invalid, proposal=proposal)
        need(recovered["source"] == valid and recovered["requires_review"] is True
             and not recovered["equivalence_proved"], "unreviewed replacement")
    call("repair", invalid, proposal=dict(proposal, replacement="x"), denied="forged proposal")
    call("repair", invalid+"\n", proposal=proposal, denied="stale proposal")
    call("repair", ex, proposal=None, denied="no proposal")
    need(not call("diagnose", ex.replace(v2, "hia-asm.v3"))["accepted"], "unknown header admitted")
    need(call("diagnose", ex.replace("ret(answer)", "ret(missing)"))["proposal"] is None,
         "unearned semantic fix")

    changed = call("edit_apply", ex, ticket=single["ticket"], response=profile["edit_response"])
    query = call("edit_query", ex, selections=profile["batch_selections"])
    double = call("edit_apply", ex, ticket=query["ticket"], response=profile["batch_response"])
    need(changed["receipt"]["edit_query"]["entire_module_reverified"] and
         double["receipt"]["edit_batch"]["entire_module_reverified"] and
         not double["receipt"]["edit_batch"]["intermediate_candidates_admitted"], "partial edit")
    need(single["context"] and query["context"] and changed["version"] == double["version"] == v2,
         "empty presentation or wrong version")
    programs = [app.asm.assemble_program(s) for s in (ex, changed["source"], double["source"])]
    need(len({p.sha256 for p in programs}) == 3, "edit ignored")
    for x in (0, 1, 3, 9, 127, 254, 255):
        outputs = [execute_program(p, "increment", [x])["result"] for p in programs]
        need(outputs == [(x+1)&255, (x+2)&255, (x-3)&255], "edit behavior")
    call("edit_query", ex, selections=[lib["SELECT"]]*2, denied="overlap")
    call("edit_query", ex, selections=[], denied="no sites")
    call("edit_query", ex, selections=[lib["SELECT"]]*17, denied="too many sites")
    call("edit_apply", ex, ticket=single["ticket"], response={"op": "int.mul.wrap"}, denied="scope")
    call("edit_apply", ex, ticket=single["ticket"], response={"attrs": {"value": 256}}, denied="u8")
    call("edit_apply", ex, ticket=dict(single["ticket"], query_sha256="0"*64),
         response=profile["edit_response"], denied="ticket identity")
    call("edit_apply", ex+"# unchanged Core\n", ticket=single["ticket"],
         response=profile["edit_response"], denied="new comment")
    call("edit_apply", ex, ticket=query["ticket"],
         response={"edits": profile["batch_response"]["edits"][:1]}, denied="missing site")
    call("edit_apply", ex, ticket=query["ticket"],
         response={"edits": [dict(site=False, changes=profile["edit_response"]),
                              profile["batch_response"]["edits"][1]]}, denied="bool site")
    bad_response = {"edits": [profile["batch_response"]["edits"][0],
                              dict(site=1, changes={"op": "bool.and"})]}
    call("edit_apply", ex, ticket=query["ticket"], response=bad_response, denied="invalid second operation")
    need(call("edit_query", ex, selections=profile["batch_selections"]) == query, "partial state")
    ask(b'{"schema":1,"schema":1}', denied="duplicate fields")
    ask(b'{"a":NaN}', denied="nonfinite number")
    ask(b'"\xff"', denied="invalid UTF-8")
    ask(dict(route("describe"), schema="other"), denied="wrong schema")
    ask(route("run"), denied="execution request")
    ask(route("describe", path="foo"), denied="file argument")
    call("diagnose", "a"*(lib["LIMIT"]+1), denied="source limit")

    with tempfile.TemporaryDirectory(prefix="author-") as tmp:
        path = Path(tmp) / "example.hepta"
        for spelling in (source, malformed):
            path.write_bytes(spelling.encode())
            out = io.StringIO()
            with redirect_stdout(out):
                status = hia_main(["check-assembly", str(path)])
            cli = json.loads(out.getvalue())
            via = call("diagnose", spelling)
            need(status == (0 if via["accepted"] else 1) and cli["accepted"] == via["accepted"], "CLI")
            if via["accepted"]:
                need(cli["core_sha256"] == via["core_sha256"], "CLI Core")
            else:
                for item in ("code", "phase", "span", "source_sha256"):
                    need(cli["diagnostic"][item] == via["diagnostic"][item], "CLI " + item)

    native = reversible(MACHINE, v2)
    for spelling in (MACHINE, native["source"]):
        obj = subprocess.run([g3 / "flat", "assemble"], input=spelling.encode(), capture_output=True,
                             env={}, timeout=30, check=True)
        need(not obj.stderr and len(obj.stdout) == 328 and digest(obj.stdout) == FLAT, "image round trip")
    frames = [b"{}", wire(route("describe")), wire(route("diagnose", source=ex))]
    run = subprocess.run([sys.executable, "-IB", bridge, root, g3], input=b"\n".join(frames)+b"\n",
                         capture_output=True, check=True, timeout=60, env={})
    records = [json.loads(x) for x in run.stdout.splitlines()]
    need(not run.stderr and len(records) == 3 and not records[0]["ok"] and
         records[1]["result"] == profile and records[2]["result"] == accepted, "stdio replay")
    return dict(schema="hepta.experimental.hia.author-qualification.v1", base=lib["BASE"],
                bridge_sha256=BRIDGE, hia_sha256=lib["SOURCE"], image_sha256=lib["IMAGE"],
                g3_sha256=lib["G3"], cases_sha256=CASES, fixture_refusals=len(cases),
                unique_labels_exact=exact, primary_available=projected, primary_unknown=unknown,
                conversion_restorations=paths, cli_checks=2, repairs=len(fixes),
                program_edit_results_checked=21, edit_sites=[1, 2], tools=sorted(lib["FIELDS"]),
                machine_source_versions=[v1, v2], example_image_sha256=FLAT, example_image_bytes=328,
                requests=requests, transcript_sha256=transcript.hexdigest(), denied=negative,
                stdio_frames=len(records), production_changes=False)


if __name__ == "__main__":
    need(len(sys.argv) == 3, "usage: python3 -IB qualify.py HEPTA_ROOT G3_DIR")
    print(json.dumps(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()), sort_keys=True))
