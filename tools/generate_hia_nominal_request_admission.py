"""Move the complete nominal 64-byte transport header admission into HIA.

The existing owner receives private fixed-size metadata. Every original owner
function remains complete, and every adapter byte outside the single source
span is retained. Existing object templates and complete digest bindings are
regenerated without changing any acceptance rule or compiler limit.
"""
from __future__ import annotations

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory

from tools.generate_hia_core_register_bindings import wrappers, function
from tools.generate_hia_relocatable_templates import render_objects, assemble
from tools.generate_hia_publication_loader_admission import check_program

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = "tools/hia_nominal_constructor.S"
OWNER = "examples/hia_bootstrap/composite_constructor_owner.hepta"
HEAD = "examples/hia_bootstrap/nominal_constructor_transport_adapters.hepta"
TAIL = "examples/hia_bootstrap/nominal_constructor_transport_tail.hepta"
CORE = "examples/hia_bootstrap/core_edit/nominal_constructor_adapter.hepta"
LINK = "examples/hia_bootstrap/source_core_edit_link.hepta"
NATIVE_PATHS = (OWNER, ADAPTER, HEAD, TAIL, CORE, LINK)
FIXTURE = "tests/fixtures/hia_nominal_request_admission_predecessor.json.gz"
MAGIC = b"HIANHA01"
INPUT_MAGIC = b"HIACSX01"
HANDOFF_MAGIC = b"HIACBX01"
RAW_LIMIT = 8 << 20
BASE = {
    ADAPTER: (47485, "2088f72aa419a0787fb2a348f1e3ae44ce5942ab0efe2e3777b9997bb33e0fbd"),
    OWNER: (159090, "477ca1ecd2c831d02f7fc1c144abfb2056d1e6f10b53ebd755fb226cbf3e45bf"),
    HEAD: (241248, "0690cafc81ac86a1497dbae55955c2fe920def3ae199971f07a85525c74c6463"),
    TAIL: (251008, "c20baffea9d334c1cd9ccdabe3be84b2ec57cfd951ffb016c069d53951cf3698"),
    CORE: (188841, "388cc11f774372fe8666ca8176be31f7d115f47d7f984afe00087c825c4d2d36"),
    LINK: (375716, "f34b4a0028ece21670863a05f44e478500b00b57d8a646f04a01cf665f21127b"),
}
HEADER = """ mov rax,INPUT_MAGIC
 cmp QWORD PTR [rip+request],rax
 je normal_header
 mov rax,HANDOFF_INPUT
 cmp QWORD PTR [rip+request],rax
 jne malformed
 mov rax,[rip+request+32]
 test rax,rax
 je malformed
 cmp rax,9
 ja malformed
 mov [rip+handoff_role],rax
 jmp reserved_header
normal_header:
 cmp QWORD PTR [rip+request+32],0
 jne malformed
reserved_header:
 mov rax,[rip+request+40]
 or rax,[rip+request+48]
 or rax,[rip+request+56]
 jne malformed
 cmp QWORD PTR [rip+request+16],1
 ja malformed
 mov r15,[rip+request+24]
 cmp r15,RAW_LIMIT
 ja too_large
"""
BRIDGE = f""" /* The HIA owner admits the complete captured nominal transport header. */
 sub rsp,24
 movabs rax,{int.from_bytes(MAGIC, "little")}
 mov [rsp],rax
 mov QWORD PTR [rsp+8],1
 lea rdi,[rip+request]
 mov esi,64
 lea rdx,[rip+handoff_role]
 mov ecx,8
 mov r8,rsp
 mov r9d,16
 call owner
 add rsp,24
 test eax,eax
 je malformed
 mov r15,[rip+request+24]
 cmp eax,2
 je too_large
 cmp eax,1
 jne io_failure
"""
POLICY = """def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) == 16:
        if f64(w, 0) == META_MAGIC:
            if f64(w, 8) == 1:
                return nominal_request_admission(s, o)
    return f0_before_nominal_request_admission(s, o, w)

def nominal_request_admission(s:readbuf, o:mutbuf) -> u32:
    if length(s) != 64 or length(o) != 8:
        return 0
    magic = f62(s, 0)
    role = f62(s, 32)
    if magic == INPUT_MAGIC:
        if role != 0:
            return 0
    else:
        if magic != HANDOFF_MAGIC:
            return 0
        if role == 0 or role > 9:
            return 0
        f63(o, 0, role)
    if f62(s, 40) != 0 or f62(s, 48) != 0 or f62(s, 56) != 0:
        return 0
    if f62(s, 16) > 1:
        return 0
    if f62(s, 24) > 8388608:
        return 2
    return 1
"""


def checked(path, raw):
    if type(raw) is not bytes or (len(raw), sha256(raw).hexdigest()) != BASE[path]:
        raise ValueError("complete nominal request predecessor differs: " + path)
    return raw


def fixture(root=ROOT):
    item = json.loads(gzip.decompress((Path(root) / FIXTURE).read_bytes()))
    if set(item) != {"schema", "sources"} or item["schema"] != "hepta.hia.nominal-request-admission-predecessor.v1":
        raise ValueError("nominal request predecessor schema differs")
    if set(item["sources"]) != set(NATIVE_PATHS):
        raise ValueError("nominal request predecessor domain differs")
    return {p: checked(p, text.encode("ascii")) for p, text in item["sources"].items()}


def owner_transform(raw):
    text = checked(OWNER, raw).decode("ascii")
    if text.count("fn f0(") != 1 or '"function":"f0"' in text:
        raise ValueError("nominal owner predecessor entry differs")
    header, body = text.split("\n", 1)
    body = body.replace("fn f0(", "fn f0_before_nominal_request_admission(", 1)
    policy = POLICY
    for name, magic in (("META_MAGIC", MAGIC), ("INPUT_MAGIC", INPUT_MAGIC), ("HANDOFF_MAGIC", HANDOFF_MAGIC)):
        policy = policy.replace(name, str(int.from_bytes(magic, "little")))
    addition = wrappers(header + "\n" + body, policy, "nominal_request_admission")
    return (header + "\n" + addition + body).encode("ascii")


def adapter_transform(raw):
    text = checked(ADAPTER, raw).decode("ascii")
    before = " lea rsi,[rip+request]\n mov edx,64\n call read_exact\n"
    after = " mov esi,1\n test r15,r15\n cmovnz rsi,r15\n call map_private\n"
    if text.count(before + HEADER + after) != 1:
        raise ValueError("complete nominal header admission span differs")
    return text.replace(HEADER, BRIDGE, 1).encode("ascii")


def object_bytes(source, *, embedded):
    prefix = b".set HIA_NOMINAL_BUILD,1\n" if embedded else b".set HIA_NOMINAL_EXTERNAL_OBJECTS,1\n"
    with TemporaryDirectory(prefix="hia-nominal-header-object-") as folder:
        return assemble(Path(folder), ADAPTER, prefix + source)


def templates(source):
    read_source = lambda path: source if path == ADAPTER else (_ for _ in ()).throw(ValueError("unexpected nominal template source"))
    standalone = ((ADAPTER, 0, b".set HIA_NOMINAL_EXTERNAL_OBJECTS,1\n"),)
    result = {
        HEAD: render_objects(HEAD, standalone, record_slice=slice(0, 14 * 1024),
                             read_source=read_source).encode("ascii"),
        TAIL: render_objects(TAIL, standalone, record_slice=slice(14 * 1024, None),
                             read_source=read_source).encode("ascii"),
        CORE: render_objects(CORE, ((ADAPTER, 15, b".set HIA_NOMINAL_BUILD,1\n"),),
                             read_source=read_source, zero_fill=True, literal_words=4).encode("ascii"),
    }
    return result


PIN_VALUES = ("v28", "v34", "v41", "v48", "v79", "v85", "v92", "v99")


def pin_transform(raw, before_source, after_source):
    text = checked(LINK, raw).decode("ascii")
    before_object = object_bytes(before_source, embedded=True)
    after_object = object_bytes(after_source, embedded=True)
    if before_object != after_object:
        raise ValueError("the embedded nominal adapter changed outside the standalone admission")
    old_words = struct.unpack("<8Q", sha256(before_source).digest() + sha256(before_object).digest())
    new_words = struct.unpack("<8Q", sha256(after_source).digest() + sha256(after_object).digest())
    match = function(text, "pin_3")
    original = match.group()
    block = original
    for name, old_word, new_word in zip(PIN_VALUES, old_words, new_words):
        pattern = r"(" + name + r':u64 = const\(\) \{"value":)' + str(old_word) + r"(\})"
        block, count = re.subn(pattern, lambda item: item[1] + str(new_word) + item[2], block)
        if count != 1:
            raise ValueError("existing complete role-15 digest word differs: " + name)
    return (text[:match.start()] + block + text[match.end():]).encode("ascii")


def transform(root=ROOT):
    old = fixture(root)
    adapter = adapter_transform(old[ADAPTER])
    result = {OWNER: owner_transform(old[OWNER]), ADAPTER: adapter, **templates(adapter),
              LINK: pin_transform(old[LINK], old[ADAPTER], adapter)}
    if set(result) != set(NATIVE_PATHS):
        raise ValueError("nominal request successor domain differs")
    for path, raw in result.items():
        if path.endswith(".hepta"):
            check_program(raw)
    return old, result


def generated(root=ROOT):
    old, result = transform(root)
    for path, raw in result.items():
        if (Path(root) / path).read_bytes() not in (old[path], raw):
            raise ValueError("unrelated complete nominal request endpoint: " + path)
    return result


def predecessor(path, raw, root=ROOT):
    old, current = transform(root)
    if path not in old or type(raw) is not bytes or raw not in (old[path], current[path]):
        raise ValueError("unrelated complete nominal request source")
    return old[path]


def retained_reader(read, root=ROOT):
    old, current = transform(root)
    for path in NATIVE_PATHS:
        if read(path) != current[path]:
            raise ValueError("current complete nominal request endpoint differs: " + path)
    return lambda path: old[path] if path in old else read(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = []
    for path, raw in generated().items():
        target = ROOT / path
        changed = target.read_bytes() != raw
        if args.check and changed:
            raise ValueError("current nominal request endpoint differs: " + path)
        if changed:
            target.write_bytes(raw)
            target.chmod(0o644)
        rows.append({"path": path, "bytes": len(raw), "sha256": sha256(raw).hexdigest(), "changed": changed})
    print(json.dumps({"outputs": rows, "native_limits_changed": False,
                      "new_native_roles": [], "whole_nominal_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
