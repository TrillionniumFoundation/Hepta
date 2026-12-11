"""Move all nominal standalone command dispatch into the existing HIA owner.

The adapter retains its initial bounded argv admission and signal operation.
It captures a bounded NUL-terminated command prefix mechanically; HIA chooses
the existing handlers or packet continuation. The now-unreferenced byte
comparator and command literals are removed, and every affected object/pin is
regenerated from complete source bytes.
"""
from __future__ import annotations
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from tools import generate_hia_nominal_request_admission as previous
from tools.generate_hia_core_register_bindings import wrappers, function

ROOT = Path(__file__).resolve().parents[1]
OWNER, ADAPTER, HEAD, TAIL, CORE, LINK = (
    previous.OWNER, previous.ADAPTER, previous.HEAD, previous.TAIL, previous.CORE, previous.LINK)
NATIVE_PATHS = previous.NATIVE_PATHS
FIXTURE = "tests/fixtures/hia_nominal_command_dispatch_predecessor.json.gz"
MAGIC = b"HIANCM01"
COMMANDS = (
    ("hia-publish-program", "stdin_publish"),
    ("hia-render-assembly", "stdin_render"),
    ("hia-report-input-refusal", "stdin_input_refusal"),
    ("hia-verify-core-json", "stdin_verify"),
    ("hia-inspect-core-json", "stdin_inspect"),
    ("hia-normalize-core", "stdin_normalize"),
    ("hia-admit-agent-json", "stdin_agent_admit"),
)
CAPACITY = max(len(name) + 1 for name, _ in COMMANDS)
BASE = {
    OWNER: (163888, "20a218785ae804cb4d26d3ebf8df8fbfe7df22f365690bdd83a4aaf2cc07cfec"),
    ADAPTER: (47323, "8c38c9daec75431643aa4eb014e98376f5bbc7b4dcee570b854da0c2bc4aad8c"),
    HEAD: (241261, "323bf51c003dc51019ce0bdbef92b080d743e74c30c6934e6d86b20f7ee1a015"),
    TAIL: (246942, "88549cec8864a041fe86442d47ba4558111a050f984ea4edb7dfa4ae0bc81043"),
    CORE: (188840, "ab62999c36d81e74d8e0ffd1070e7da605148975a844f91d7cf16ddd22473ec4"),
    LINK: (375715, "e0c6809a50e731fc26a174bb60aa97f8d78fffcc0120b64deddcb331ee3288d4"),
}
DISPATCH = """ lea rsi,[rip+stdio_publish]
 call argument_equal
 test eax,eax
 jnz stdin_publish
 lea rsi,[rip+stdio_render]
 call argument_equal
 test eax,eax
 jnz stdin_render
 lea rsi,[rip+stdio_input_refusal]
 call argument_equal
 test eax,eax
 jnz stdin_input_refusal
 cmp QWORD PTR [rsp+8],1
 jne malformed
 lea rsi,[rip+stdio_verify]
 call argument_equal
 test eax,eax
 jnz stdin_verify
 lea rsi,[rip+stdio_inspect]
 call argument_equal
 test eax,eax
 jnz stdin_inspect
 lea rsi,[rip+stdio_normalize]
 call argument_equal
 test eax,eax
 jnz stdin_normalize
 lea rsi,[rip+stdio_agent_admit]
 call argument_equal
 test eax,eax
 jnz stdin_agent_admit
"""
COMPARATOR = """argument_equal:
 mov rdi,rbx
check_arg_byte:
 mov al,[rdi]
 cmp al,[rsi]
 jne different_argument
 inc rdi
 inc rsi
 test al,al
 jne check_arg_byte
 mov eax,1
 ret
different_argument:
 xor eax,eax
 ret
"""
NAMES = """stdio_verify: .asciz "hia-verify-core-json"
stdio_inspect: .asciz "hia-inspect-core-json"
stdio_normalize: .asciz "hia-normalize-core"
stdio_agent_admit: .asciz "hia-admit-agent-json"
stdio_publish: .asciz "hia-publish-program"
stdio_render: .asciz "hia-render-assembly"
.ifndef HIA_NOMINAL_BUILD
stdio_input_refusal: .asciz "hia-report-input-refusal"
.endif
"""


def bridge():
    result = f""" /* Capture only the bounded command bytes; HIA selects the handler. */
 sub rsp,72
 movabs rax,{int.from_bytes(MAGIC, "little")}
 mov [rsp],rax
 mov rax,[rsp+80]
 mov [rsp+8],rax
 mov QWORD PTR [rsp+16],1
 xor ecx,ecx
.Lnominal_command_capture:
 mov al,[rbx+rcx]
 mov [rsp+rcx+32],al
 inc ecx
 test al,al
 je .Lnominal_command_captured
 cmp ecx,{CAPACITY}
 jb .Lnominal_command_capture
.Lnominal_command_captured:
 mov rsi,rcx
 lea rdi,[rsp+32]
 lea rdx,[rsp+64]
 xor ecx,ecx
 mov r8,rsp
 mov r9d,24
 call owner
 add rsp,72
"""
    for code, (_, target) in enumerate(COMMANDS, 1):
        result += f" cmp eax,{code}\n je {target}\n"
    result += " cmp eax,8\n je malformed\n test eax,eax\n jne io_failure\n"
    return result


def policy():
    result = f"""def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) == 24:
        if f64(w, 0) == {int.from_bytes(MAGIC, "little")}:
            if f64(w, 16) == 1:
                return nominal_command_dispatch(s, o, f64(w, 8))
    return f0_before_nominal_command_dispatch(s, o, w)

def nominal_command_dispatch(s:readbuf, o:mutbuf, count:u64) -> u32:
    if length(o) != 0 or length(s) < 1 or length(s) > {CAPACITY}:
        return 8
    if count < 1 or count > 2:
        return 8
"""
    for code in range(1, 4):
        result += f"    if nominal_command_match_{code}(s) != 0:\n        return {code}\n"
    result += "    if count != 1:\n        return 8\n"
    for code in range(4, 8):
        result += f"    if nominal_command_match_{code}(s) != 0:\n        return {code}\n"
    result += "    return 0\n"
    for code, (name, _) in enumerate(COMMANDS, 1):
        raw = name.encode("ascii") + b"\0"
        result += f"\ndef nominal_command_match_{code}(s:readbuf) -> u64:\n"
        result += f"    if length(s) != {len(raw)}:\n        return 0\n"
        for offset, value in enumerate(raw):
            result += f"    if byte(s, {offset}) != {value}:\n        return 0\n"
        result += "    return 1\n"
    return result


def checked(path, raw):
    if type(raw) is not bytes or (len(raw), sha256(raw).hexdigest()) != BASE[path]:
        raise ValueError("complete nominal command predecessor differs: " + path)
    return raw


def fixture(root=ROOT):
    item = json.loads(gzip.decompress((Path(root) / FIXTURE).read_bytes()))
    if set(item) != {"schema", "sources"} or item["schema"] != "hepta.hia.nominal-command-dispatch-predecessor.v1":
        raise ValueError("nominal command predecessor schema differs")
    if set(item["sources"]) != set(NATIVE_PATHS):
        raise ValueError("nominal command predecessor domain differs")
    return {p: checked(p, text.encode("ascii")) for p, text in item["sources"].items()}


def owner_transform(raw):
    text = checked(OWNER, raw).decode("ascii")
    if text.count("fn f0(") != 1 or '"function":"f0"' in text:
        raise ValueError("nominal command predecessor entry differs")
    header, body = text.split("\n", 1)
    body = body.replace("fn f0(", "fn f0_before_nominal_command_dispatch(", 1)
    addition = wrappers(header + "\n" + body, policy(), "nominal_command_dispatch")
    return (header + "\n" + addition + body).encode("ascii")


def adapter_transform(raw):
    text = checked(ADAPTER, raw).decode("ascii")
    if text.count(DISPATCH) != 1 or text.count(COMPARATOR) != 1 or text.count(NAMES) != 1:
        raise ValueError("complete nominal command source spans differ")
    if text.count(" call argument_equal\n") != len(COMMANDS):
        raise ValueError("the nominal comparator has another caller")
    if text.count(" jne io_failure\n" + DISPATCH + " lea rsi,[rip+request]\n") != 1:
        raise ValueError("nominal dispatch no longer follows the original signal operation")
    result = text.replace(DISPATCH, bridge(), 1).replace(COMPARATOR, "", 1).replace(NAMES, "", 1)
    if "argument_equal" in result or "check_arg_byte" in result or "different_argument" in result:
        raise ValueError("an old nominal command comparator reference remains")
    if re.search(r"\bstdio_(verify|inspect|normalize|agent_admit|publish|render|input_refusal)\b", result):
        raise ValueError("an old nominal command literal reference remains")
    return result.encode("ascii")


def pin_transform(raw, before_source, after_source):
    text = checked(LINK, raw).decode("ascii")
    before_object = previous.object_bytes(before_source, embedded=True)
    after_object = previous.object_bytes(after_source, embedded=True)
    old_words = struct.unpack("<8Q", sha256(before_source).digest() + sha256(before_object).digest())
    new_words = struct.unpack("<8Q", sha256(after_source).digest() + sha256(after_object).digest())
    match = function(text, "pin_3")
    block = match.group()
    for name, old_word, new_word in zip(previous.PIN_VALUES, old_words, new_words):
        pattern = r"(" + name + r':u64 = const\(\) \{"value":)' + str(old_word) + r"(\})"
        block, count = re.subn(pattern, lambda item: item[1] + str(new_word) + item[2], block)
        if count != 1:
            raise ValueError("complete role-15 predecessor digest word differs: " + name)
    return (text[:match.start()] + block + text[match.end():]).encode("ascii")


def transform(root=ROOT):
    old = fixture(root)
    adapter = adapter_transform(old[ADAPTER])
    current = {OWNER: owner_transform(old[OWNER]), ADAPTER: adapter, **previous.templates(adapter),
               LINK: pin_transform(old[LINK], old[ADAPTER], adapter)}
    if set(current) != set(NATIVE_PATHS):
        raise ValueError("complete nominal command successor domain differs")
    for path, raw in current.items():
        if path.endswith(".hepta"):
            previous.check_program(raw)
    return old, current


def generated(root=ROOT):
    old, current = transform(root)
    for path, raw in current.items():
        if (Path(root) / path).read_bytes() not in (old[path], raw):
            raise ValueError("unrelated complete nominal command endpoint: " + path)
    return current


def predecessor(path, raw, root=ROOT):
    old, current = transform(root)
    if path not in old or type(raw) is not bytes or raw not in (old[path], current[path]):
        raise ValueError("unrelated complete nominal command source")
    return old[path]


def retained_reader(read, root=ROOT):
    old, current = transform(root)
    for path in NATIVE_PATHS:
        if read(path) != current[path]:
            raise ValueError("current complete nominal command endpoint differs: " + path)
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
            raise ValueError("current nominal command endpoint differs: " + path)
        if changed:
            target.write_bytes(raw)
            target.chmod(0o644)
        rows.append({"path": path, "bytes": len(raw), "sha256": sha256(raw).hexdigest(), "changed": changed})
    print(json.dumps({"outputs": rows, "native_limits_changed": False, "new_native_roles": [],
                      "whole_nominal_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
