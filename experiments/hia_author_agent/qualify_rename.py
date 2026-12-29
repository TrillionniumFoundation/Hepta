# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay the fixed editor, supported surface versions and a scalar ELF fixture."""
import ctypes
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rename as r
from rename import digest, require, request, wire

BLEND = "61b68fd02775e9a636660d946f703bce111970398aa1dad1ca539f5bb666235f"
FLOW = """# helper 雪
hia-asm.v2 hepta.hia.program.v9 helper
exports(run)
fn helper(x:u8) -> (u8) effects() entry(helper)
block helper(*)
  ret(x)
end
fn run(x:u8,helper:u8) -> (u8) effects() entry(x)
block x(*)
\tflag:bool = compare.lt(x,helper)
\tbranch flag helper(x) left(helper)  # x and helper
block helper(a:u8)
  p:u8 = call helper(a)
  jump join(p)
block left(b:u8)
  q:u8 = call(b) {"function":"helper"}
  jump join(q)
block join(z:u8)
  ret(z)
end""".replace("\n", "\r\n")
LOAN = r'''hia-asm.v2 hepta.hia.program.v9 borrow
fn view(x:readbuf,y:u8) -> (readbuf,u8) effects() entry(start) return_loans(["\u0078",null])
block start(*)
  ret(x,y)
end'''


def edit(source, name, mapping):
    return request("rename", source=source, source_sha256=digest(source.encode()),
                   function=name, mapping=mapping)


def run_object(folder, body):
    # The only program loaded is the one fixed scalar result of all
    # fixture compilations below. No data from stdin enters this test.
    require(digest(body) == BLEND, "scalar object")
    obj, so = folder / "blend.o", folder / "blend.so"
    obj.write_bytes(body)
    subprocess.run(["/usr/bin/ld", "-shared", "-z", "now", "-z", "noexecstack", "-o", so, obj],
                   cwd=folder, env={"PATH": "/usr/bin:/bin"}, timeout=20, check=True)
    library = ctypes.CDLL(str(so))
    blend = library.blend
    blend.argtypes = [ctypes.c_uint8, ctypes.c_uint8]
    blend.restype = ctypes.c_uint8
    values = bytes(blend(x, y) for x in range(256) for y in range(256))
    require(values == bytes((x-y) & 255 for x in range(256) for y in range(256)), "all u8 pairs")
    return dict(shared_images_loaded=1, calls=len(values), results=digest(values))


def corpus(editor, compiler):
    from hepta.hia_agent_assembly import assemble_program, canonicalize_assembly
    from hepta.hia_program_runtime import execute_program
    rows, calls, refusals = [], 0, 0
    example = r.describe()["examples"][1]["arguments"]
    for version in range(6, 10):
        v2 = r.EXAMPLE.replace("v9", "v" + str(version))
        v1 = canonicalize_assembly(v2)["source"]
        for text in (v1, v2):
            out = r.dispatch(editor, edit(text, "blend", example["mapping"]))
            changed = out["source"]
            require(canonicalize_assembly(changed)["source"].startswith("hia-asm.v1 "), "canonical v1")
            inverse = {"y": "x", "x": "y", "difference": "v"}
            require(r.dispatch(editor, edit(changed, "blend", inverse))["source"] == text, "byte inverse")
            for code in (text, changed):
                program = assemble_program(code)
                for payload in (code.encode(), program.canonical_bytes):
                    image = r.invoke(compiler, payload)
                    require(len(image) == 832 and digest(image) == BLEND, "ELF drift")
                for x, y in ((0, 0), (0, 1), (0, 255), (1, 255), (128, 127),
                             (127, 128), (255, 0), (255, 255)):
                    require(execute_program(program, "blend", [x, y])["result"] == (x-y) & 255,
                            "reference subtraction")
                    calls += 1
            rows.append([version, text[:10], out["original_core_sha256"], out["core_sha256"],
                         len(out["edits"])])
        # Isolate export selection. The hosted parser accepts this source.
        implicit = v2.replace("exports(blend)\n", "")
        for payload in (implicit.encode(), assemble_program(implicit).canonical_bytes):
            check = subprocess.run([compiler], input=payload, capture_output=True,
                                   timeout=30, env={"PATH": ""})
            require(check.returncode == 2 and not check.stdout and not check.stderr, "implicit export")
            refusals += 1
    for a, b in zip(rows[::2], rows[1::2]):
        require(a[2:4] == b[2:4] and (a[4], b[4]) == (8, 6), "normalized surface pair")
    return image, dict(core_pairs=rows, references=calls, accepted_products=4*len(rows),
                       implicit_export_refusals=refusals, distinct_objects=1, object_sha256=BLEND)


def check_sources(editor, compiler):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    mapping = dict(x="helper", helper="x", flag="test", a="b", b="a", p="q", q="p", z="result")
    changed = r.dispatch(editor, edit(FLOW, "run", mapping))
    text = changed["source"]
    require(text.startswith(FLOW[:FLOW.index("fn run")]) and
            "fn run(helper:u8,x:u8) -> (u8) effects() entry(x)\r\nblock x(*)" in text and
            "\tbranch test helper(helper) left(x)  # x and helper\r\n" in text and
            'p:u8 = call(a) {"function":"helper"}' in text and
            "q:u8 = call helper(b)" in text and text.endswith("ret(result)\r\nend"),
            "spelling and comments")
    reverse = {v: k for k, v in mapping.items()}
    require(r.dispatch(editor, edit(text, "run", reverse))["source"] == FLOW, "flow inverse")
    for module in (FLOW, text):
        checked = assemble_program(module)
        for args in ([0, 255], [255, 0], [2, 2], [3, 4]):
            require(execute_program(checked, "run", args)["result"] == min(args), "branch")
    loan = r.dispatch(editor, edit(LOAN, "view", {"x": "data"}))
    require('return_loans(["data",null])' in loan["source"] and
            'ret(data,y)' in loan["source"] and
            any(t["before"] == r"\u0078" for t in loan["edits"]), "escaped origin")
    # Rebuild the editor after simultaneously giving every SSA definition
    # in each function a new name. Continue from the first edited text.
    src = (HERE / "rename.hepta").read_text()
    rebuilt = []
    for func in ("rename", "copy"):
        fields = r.dispatch(editor, request("bindings", source=src, function=func))["bindings"]
        changes = {item["name"]: "variable" + str(i) for i, item in enumerate(fields)}
        result = r.dispatch(editor, edit(src, func, changes))
        src = result["source"]
        require(digest(r.invoke(compiler, src.encode())) == r.EDITOR, "rebuilt native editor")
        rebuilt.append([func, len(fields), len(result["edits"]), result["core_sha256"]])
    return dict(flow_edits=len(changed["edits"]), flow_source=digest(text.encode()),
                flow_interpreter_calls=8, origin_edits=len(loan["edits"]), same_editor=rebuilt)


def check_limit(editor):
    def case(n):
        lines = ["hia-asm.v2 hepta.hia.program.v9 size",
                 "fn inc(v0:u8) -> (u8) effects() entry(start)", "block start(*)"]
        lines += [f"  v{i}:u8 = int.add.wrap(v{i-1},v0)" for i in range(1, n)]
        lines += [f"  ret(v{n-1})", "end"]
        return edit("\n".join(lines), "inc", {f"v{i}": f"v{(i+1)%n}" for i in range(n)})
    rotated = r.dispatch(editor, case(256))
    require(len(rotated["edits"]) == 767, "rotation spans")
    row = r.decode(r.respond(editor, wire(case(257))))
    require(not row["ok"] and row["error"]["message"] == "expected 1..256 renamings", "rotation limit")
    return dict(bindings=256, edits=767, source=rotated["source_sha256"], declined=257)


def stdio(editor, root, compiler):
    good = [request("describe"), *r.describe()["examples"]]
    bad = [edit(r.EXAMPLE, "blend", m) for m in
           ({}, {"x": "x"}, {"x": "y"}, {"x": "q", "y": "q"}, {"x": "__hia_a"},
            {"x": "é"}, {"x": "a" * 129}, {"missing": "value"}, {"x": 7})]
    bad.append(edit(r.EXAMPLE, "absent", {"x": "value"}))
    stale = edit(r.EXAMPLE, "blend", {"x": "value"})
    stale["arguments"]["source"] += "# changed\n"
    bad.append(stale)
    bad.append(edit(r.EXAMPLE.replace("int.sub.wrap", "int.sub"), "blend", {"x": "arg"}))
    lines = [wire(row) for row in good + bad + [good[-1]]]
    expected = [r.respond(editor, line) for line in lines]
    require([r.decode(line)["ok"] for line in expected] ==
            [True]*len(good) + [False]*len(bad) + [True], "response sequence")
    incoming = b"\n".join(lines) + b"\n"
    process = subprocess.run([sys.executable, "-IB", HERE / "rename.py", root, compiler],
                             input=incoming, capture_output=True, timeout=60, check=True)
    require(not process.stderr and process.stdout == b"\n".join(expected) + b"\n", "stdio replay")
    return dict(requests=len(lines), accepted=len(good)+1, refused=len(bad),
                responses=digest(process.stdout))


def qualify(root, compiler):
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        editor = folder / "rename"
        r.build(root, compiler, editor)
        from hepta.hia_agent_assembly import assemble_program
        image, matrix = corpus(editor, compiler)
        return dict(schema="hepta.experimental.hia.rename-checks.v1", compiler=r.COMPILER,
                    source=r.SOURCE, editor=r.EDITOR, editor_bytes=editor.stat().st_size,
                    core=assemble_program((HERE / "rename.hepta").read_bytes()).sha256,
                    scripts={n: digest((HERE / n).read_bytes()) for n in
                             ("rename.py", "bridge.py", "qualify_rename.py")},
                    spelling=check_sources(editor, compiler), versions=matrix,
                    native=run_object(folder, image), limit=check_limit(editor),
                    protocol=stdio(editor, root, compiler), production_changed=False)


if __name__ == "__main__":
    print(json.dumps(qualify(Path(sys.argv[1]).resolve(strict=True),
                             Path(sys.argv[2]).resolve(strict=True)), sort_keys=True, indent=2))
