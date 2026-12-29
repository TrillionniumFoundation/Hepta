# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise the native spelling matcher, contextual choices and the refusal paths."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import subprocess
import sys

ASSIST = "5000870eeda0ea8bece3d7a280e07144f029f556365e04651ce7f1e372e8256d"
WORD = """hia-asm.v2 hepta.hia.program.v8 words
fn first(p:readbuf,i:usize) -> (u64) effects(read,trap) entry(start)
block start(*)
  n:u64 = buffer.load.u64.le(p,i)
  ret(n)
end
"""


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def relation(a, b):
    if a == b:
        return 1
    if b.startswith(a+"."):
        return 2
    if len(a) == len(b):
        if sum(x != y for x, y in zip(a, b)) == 1:
            return 3
        if any(a[:i]+a[i+1]+a[i]+a[i+2:] == b for i in range(len(a)-1)):
            return 4
    if any(b[:i]+b[i+1:] == a for i in range(len(b))):
        return 5
    if any(a[:i]+a[i+1:] == b for i in range(len(a))):
        return 6
    return 0


def main(root, g3):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "run Python -IB")
    path = Path(__file__).resolve().with_name("assist.py")
    need(not path.is_symlink() and sha256(path.read_bytes()).hexdigest() == ASSIST, "assist pin")
    lib = runpy.run_path(str(path))
    app = lib["Assistant"](root, g3)
    from hepta.hia_program_runtime import execute_program, HIAProgramTrap
    wire, digest, route = lib["wire"], lib["digest"], lib["route"]
    base = lib["base"]
    names = [c+"".join(s) for k in range(4) for c in "ab" for s in product("ab.", repeat=k)]
    counts = Counter()
    for a, b in product(names, repeat=2):
        checked = app.match(a, b)
        need(checked == relation(a, b), "different spelling relation")
        counts[checked] += 1
    need([counts[k] for k in range(7)] == [5304, 80, 68, 488, 110, 162, 188], "matcher histogram")
    need(app.match("z"*128, "z"*127) == 6 and app.match("a", "b") == 3, "matcher boundaries")
    negative = []
    requests = []
    trace = sha256()

    def ask(frame, denied=None):
        raw = wire(frame)
        reply = app.respond(raw)
        requests.append(frame)
        trace.update(sha256(raw).digest()+sha256(reply).digest())
        result = json.loads(reply)
        if denied is not None:
            need(result["ok"] is False and "result" not in result, denied)
            negative.append(denied)
            return
        need(result["ok"] is True, result.get("error"))
        return result["result"]

    def review(source):
        return ask(route("opcode_help", source=source, source_sha256=digest(source.encode())))

    def repair(source, choice, denied=None):
        return ask(route("opcode_repair", source=source, source_sha256=digest(source.encode()),
                         choice=choice), denied)

    profile = ask(route("describe"))
    need(len(profile["fields"]) == 10, "discovery")
    a, b = (ask(example) for example in profile["opcode_help"]["examples"])
    first, second = lib["MISSING_MODE"], lib["EXAMPLE"]
    need(a["diagnosis"]["diagnostic"]["code"] == "E_HIA_OPCODE" and
         a["context"]["opcode"]["text"] == "int.add" and
         a["context"]["inputs"] == [dict(name="x", type="u8"), dict(name="one", type="u8")],
         "structured typed operation")
    need(len(a["choices"]) == len(a["blocked"]) == 1 and
         a["choices"][0]["replacement"] == "int.add.wrap" and not a["auto_apply"] and
         a["blocked"][0]["replacement"] == "int.add.checked" and
         a["blocked"][0]["code"] == "E_HIA_EFFECT", "undeclared trap")
    choices = {v["replacement"]: v for v in b["choices"]}
    need(set(choices) == {"int.add.wrap", "int.add.checked"} and not b["blocked"], "ambiguous arithmetic")
    need(choices["int.add.checked"]["definition"]["effects"] == ["trap"]
         and choices["int.add.checked"]["definition"]["traps"] == ["overflow"]
         and choices["int.add.wrap"]["definition"]["effects"] == [], "catalog contracts")
    observations = {}
    for name, candidate in choices.items():
        answer = repair(second, candidate)
        need(answer["requires_review"] and not answer["equivalence_proved"]
             and not answer["program_executed"], "unexpected authority")
        core = app.asm.assemble_program(answer["source"])
        need(execute_program(core, "increment", [40])["result"] == 41, "ordinary input")
        try:
            observations[name] = execute_program(core, "increment", [255])["result"]
        except HIAProgramTrap as error:
            observations[name] = error.code
    need(observations == {"int.add.checked": "overflow", "int.add.wrap": 0}, "overflow distinction")

    exact = base["EXAMPLE"]
    for typo in ("int.add.wrep", "int.add.warp", "int.ad.wrap", "int.add.wrrap"):
        source = exact.replace("int.add.wrap", typo)
        item = review(source)
        need(len(item["choices"]) == 1, "single spelling")
        need(repair(source, item["choices"][0])["source"] == exact, "incorrect token replacement")
    decorated = ("# \u5b57\u6bb5 int.add\n" + first.replace("= int.add(x,one)",
                 "=\u00a0int.add(x,one) # int.add")).replace("\n", "\r\n").rstrip()
    annotation = review(decorated)
    span = annotation["context"]["opcode"]
    need(span["byte_column"] == span["column"]+1 and span["line"] == 6, "multibyte coordinates")
    fixed = repair(decorated, annotation["choices"][0])
    need(fixed["source"] == decorated.replace("int.add(x,one)", "int.add.wrap(x,one)"),
         "comment, indentation or final newline changed")
    read = ask(route("read", source=fixed["source"], source_sha256=fixed["source_sha256"],
                     start_byte=fixed["new"]["start_byte"], end_byte=fixed["new"]["end_byte"]))
    need(read["span"] == fixed["new"] and fixed["new"]["text"] == "int.add.wrap", "new range")

    known = review(exact.replace("x,one)", "x)"))
    need(known["status"] == "known_instruction" and known["definition"]["name"] == "int.add.wrap"
         and not known["choices"], "wrong arity changed semantics")
    future = review(WORD)
    need(future["status"] == "outside_schema" and future["since"] == 9 and not future["choices"],
         "silent Core upgrade")
    need(review(WORD.replace("program.v8", "program.v9"))["status"] == "already_accepted", "v9 word")
    need(review(exact)["status"] == "already_accepted", "accepted source")
    invalid = review(first.replace("answer:u8", "answer:bool"))
    need(not invalid["choices"] and len(invalid["blocked"]) == 2, "result type mismatch")
    unavailable = review(first.replace("int.add", "never.match.this"))
    need(not unavailable["choices"] and unavailable["status"] == "no_bounded_match", "unearned repair")
    repair(first, a["blocked"][0], "blocked alternative")
    repair(first, choices["int.add.wrap"], "different declared effects")
    repair(second+"# other\n", choices["int.add.wrap"], "changed comment")
    repair(second, None, "missing choice")
    repair(second, dict(choices["int.add.checked"], definition={}), "changed contract")
    repair(first, dict(a["choices"][0], replacement="int.sub.wrap"), "changed opcode")
    repair(first, dict(a["choices"][0], span=dict(a["choices"][0]["span"], start_byte=True)), "changed range")
    repair(first, dict(a["choices"][0], catalog_sha256="0"*64), "changed catalog")
    ask(route("opcode_help", source=first, source_sha256="0"*64), "stale source")

    # Separate mixed-fault refusal from single-fault repair and verified edits.
    mixed = first.replace("const 1", "const +1")
    syntax = review(mixed)
    need(not syntax["choices"] and not syntax["diagnosis"]["proposal"],
         "two independent faults must not produce a single admitted repair")
    one_fault = exact.replace("const 1", "const +1")
    suggestion = review(one_fault)["diagnosis"]["proposal"]
    repaired = ask(route("repair", source=one_fault, source_sha256=digest(one_fault.encode()),
                         proposal=suggestion))
    need(repaired["source"] == exact, "base repair")
    corrected = repair(first, a["choices"][0])
    start = dict(source=corrected["source"], source_sha256=corrected["source_sha256"])
    query = ask(route("edit_query", **start, selections=[profile["selection"]]))
    changed = ask(route("edit_apply", **start, ticket=query["ticket"], response=profile["edit_response"]))
    final = ask(route("diagnose", source=changed["source"]))
    need(changed["receipt"]["edit_query"]["entire_module_reverified"] and final["accepted"] and
         final["core_sha256"] == changed["core_sha256"], "whole module check")
    need(execute_program(app.asm.assemble_program(changed["source"]), "increment", [40])["result"] == 42,
         "unexpected edit result")
    stream = b"".join(wire(req)+b"\n" for req in requests)
    child = subprocess.run([sys.executable, "-IB", path, root, g3], input=stream, capture_output=True,
                           check=True, env={}, timeout=60)
    need(not child.stderr and len(child.stdout.splitlines()) == len(requests), "stdio count")
    replay = sha256()
    for frame, reply in zip(requests, child.stdout.splitlines()):
        replay.update(sha256(wire(frame)).digest()+sha256(reply).digest())
    need(trace.digest() == replay.digest(), "cold stdio reply changed")
    return dict(schema="hepta.experimental.hia.author-assistance.v1", base=base["BASE"],
                bridge_sha256=lib["BRIDGE"], assist_sha256=ASSIST, g3_sha256=base["G3"],
                opcode_source_sha256=lib["OPCODES"], spelling_source_sha256=lib["SOURCE"],
                spelling_image_sha256=lib["IMAGE"], requests=len(requests), stdio_replayed=len(requests),
                transcript_sha256=trace.hexdigest(), matcher_pairs=sum(counts.values()),
                histogram=[counts[k] for k in range(7)], denials=negative, at_255=observations,
                at_40_after_edit=42, undeclared_trap=a["blocked"][0]["code"],
                preserved_decorations=True, changed_program_published=False)


if __name__ == "__main__":
    need(len(sys.argv) == 3, "usage: python3 -IB qualify_assist.py HEPTA_ROOT G3_DIR")
    print(json.dumps(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()), sort_keys=True))
