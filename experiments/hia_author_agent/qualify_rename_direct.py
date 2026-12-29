# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Direct source command versus the separate hosted source-map implementation."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rename as r
from rename import digest, require, wire
from qualify_rename import edit, BLEND, FLOW, LOAN
from rename_direct_corpus import EDITOR, rename, native

SOURCE = "5e1a7cc5e93717306ce83ba32a076c93a071d11f7001fd43086b65635794789e"
CORE = "207410cdedd74a23c31a12329550ba5a85289abb5875df35cf3d134ce3946bcb"


def check(folder, compiler, reference):
    from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map, canonicalize_assembly
    editor = folder / "editor"
    src = r.pinned(folder / "editor.hepta", SOURCE)
    image = r.pinned(editor, EDITOR)
    require(image == (folder / "rebuilt").read_bytes(), "self edit compiler product")
    require(src == (folder / "restored.hepta").read_bytes(), "self edit reverse text")
    checked, locations = assemble_program_with_map(src)
    require(checked.sha256 == CORE, "direct command Core")
    retained = [x for x in locations["nodes"] if x["kind"] in ("value_definition", "value_use")
                or (x["kind"] == "returned_loan_origin" and x.get("value") is not None)]
    changes = []

    def one(source, fn, old, new, *, exact=True):
        payload = source.encode()
        candidate = rename(editor, payload, fn, old, new)
        result = r.dispatch(reference, edit(source, fn, {old: new}))
        require(result["alpha_checked"] and result["source"].encode() == candidate,
                "hosted and direct edits differ")
        inverse = rename(editor, candidate, fn, new, old)
        if exact:
            require(inverse == payload, "source inverse")
        else:
            require(inverse != payload and assemble_program(inverse).sha256 == result["original_core_sha256"],
                    "escaped token inverse")
        changes.append([fn, old, new, digest(payload), digest(candidate), digest(inverse),
                        len(result["edits"]), exact])
        return candidate

    updated = one(src.decode(), "change", "source", "original")
    require(updated == (folder / "edited.hepta").read_bytes(), "self edit replay")
    versions = []
    for v in range(6, 10):
        v2 = r.EXAMPLE.replace("v9", "v" + str(v))
        v1 = canonicalize_assembly(v2)["source"]
        for text in (v1, v2):
            for old, new in (("x", "left"), ("y", "right"), ("v", "diff")):
                body = one(text, "blend", old, new)
                require(digest(r.invoke(compiler, body)) == BLEND, "subtraction object")
                versions.append([text[:10], v, old, new])
    one(r.EXAMPLE, "blend", "v", "q" * 128)
    one(LOAN, "view", "x", "data", exact=False)
    plain = LOAN.replace(r"\u0078", "x")
    one(plain, "view", "x", "data")
    one(plain, "view", "y", "null")
    # The input has two literal characters and four mixed-case escapes.
    escaped = LOAN.replace("x:readbuf", "Jo_xZa:readbuf").replace("ret(x,", "ret(Jo_xZa,")
    escaped = escaped.replace(r"\u0078", r"\u004A\u006f_x\u005a\u0061")
    one(escaped, "view", "Jo_xZa", "bytes", exact=False)
    for fn in ("run", "helper"):
        for name in r.bindings(r.function(assemble_program(FLOW).as_dict(), fn)):
            one(FLOW, fn, name["name"], "arg")
    one(FLOW, "helper", "x", "helper")
    one(FLOW, "run", "flag", "left")
    # Independently rename each of the packet editor's definitions.
    packet = (HERE / "rename.hepta").read_text()
    packet_cases = 0
    for fn in assemble_program(packet).as_dict()["functions"]:
        for name in r.bindings(fn):
            one(packet, fn["name"], name["name"], "changed")
            packet_cases += 1
    repeated = r.EXAMPLE.replace("int.sub.wrap(x,y)", "int.sub.wrap(x,x)")
    one(repeated, "blend", "x", "both")
    one(repeated, "blend", "y", "unused")

    # Names are taken literally. A selected declaration must exist.
    controls = [
        ("identity", "rename blend x x"), ("parameter", "rename blend x y"),
        ("later_result", "rename blend x v"), ("unknown_source", "rename blend z value"),
        ("unknown_function", "rename missing x value"), ("reserved", "rename blend x __hia_"),
        ("reserved_prefix", "rename blend x __hia_test"), ("digit_first", "rename blend x 3a"),
        ("empty_name", "rename blend x "), ("extra", "rename blend x y z"),
        ("too_long", "rename blend x " + "z" * 129), ("non_ascii", "rename blend x á"),
        ("wrong_command", "substitute blend x value"),
    ]
    for label, header in controls:
        require(native(editor, (header + "\n" + r.EXAMPLE).encode()) == (2, digest(b"")), label)
    require(digest(editor.read_bytes()) == EDITOR, "direct editor after checks")
    return dict(schema="hepta.experimental.hia.direct-rename-controls.v1",
                compiler=r.COMPILER, editor=EDITOR, editor_bytes=len(image),
                assembled_source=SOURCE, source_bytes=len(src), core=CORE, edited=digest(updated),
                source_positions=len(locations["nodes"]), retained_positions=len(retained),
                changes=len(changes), spans=sum(x[6] for x in changes),
                exact_inverse=sum(x[7] for x in changes), canonical_inverse=len(changes),
                packet_editor=r.EDITOR, packet_definitions=packet_cases,
                reassembled_scalar_objects=len(versions), scalar_object=BLEND,
                ordered_edits=digest(wire(changes)), declined=[x[0] for x in controls],
                drivers={k: digest((HERE / k).read_bytes()) for k in (
                    "rename_direct.sh", "rename_direct.hia.inc", "rename_direct_corpus.py",
                    "rename.py", "rename.hepta", "bridge.py", "rename_corpus.py",
                    "qualify_rename.py", "qualify_rename_direct.py")})


def main():
    root, compiler, folder = [Path(x).resolve(strict=True) for x in sys.argv[1:]]
    with TemporaryDirectory() as temp:
        reference = Path(temp) / "reference"
        r.build(root, compiler, reference)
        print(json.dumps(check(folder, compiler, reference), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
