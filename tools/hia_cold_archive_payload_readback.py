"""Pure source-driven controls for archive-only payload validation.

The complete pinned author functions are evaluated as Python data functions.
No assembler, compiler, ELF, provider or original qualification is launched.
The syscall output buffer is observed; this adapter cannot perform a syscall.
Decoded output may differ only when the original journal parser cannot read it,
or on an immediate original archive rejection. No whole-workspace equality or
native admission claim is made for those two cases.
"""
from __future__ import annotations
import ast
import copy
from functools import lru_cache
from hashlib import sha1, sha256
from pathlib import Path
import os
import stat
import struct

from tools.hia_cold_archive_payload import specialize_archive_payload
from tools.hia_cold_archive_lz_word import specialize_archive_lz_word
from tools.hia_cold_archive_reverse_fingerprint import validated_component_author


AUTHOR = "tools/generate_hia_cold_master_archive.py"
ORIGINAL = "tests/fixtures/hia_cold_archive_payload_original_author.py.txt"
ORIGINAL_PIN = "7a853f3113e8c924d3b1d45f402f28679e1a3c47"
DEPENDENCIES = {
    "tools/hia_cold_archive_lz_word.py": "1b99ae855d2bf28c0e9666f7852938eb23cddcc1",
    "tools/generate_hia_cold_master_common.py": "a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2",
    "tools/generate_hia_release_owner.py": "022855709d5ac3e1a2ffe6f7644f346ba0c1d65b",
    "tools/hia_cold_byte_loops.py": "b6c5c59c996a47ba19e0318a8ea18993096cb57f",
    "tools/hia_cold_codec_loops.py": "5370387cef547eb3849965c32bdb91bb9253799e",
    "tools/hia_cold_journal_backrefs.py": "761ff13fb2517dc0598c4a43c9a81ba6780b91d2",
}
U64 = (1 << 64) - 1
STATE_BYTES = 4194304
ENCODED = 800000
DECODED = 940000
DECODED_END = 1005504


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def physical(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def source_bytes(path):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "regular single-link source")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        require(physical(os.fstat(fd)) == physical(before), "opened source identity")
        parts = []
        while True:
            part = os.read(fd, 65536)
            if not part:
                break
            parts.append(part)
        require(physical(os.fstat(fd)) == physical(before) == physical(path.lstat()),
                "complete source changed during read")
    finally:
        os.close(fd)
    return b"".join(parts)


def literal(source, name, *, augmented=False):
    value = None
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            require(value is None, "unique source literal")
            value = ast.literal_eval(node.value)
        elif augmented and isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            require(isinstance(node.op, ast.Add) and isinstance(value, str), "literal append shape")
            value += ast.literal_eval(node.value)
    require(value is not None, "required original source literal: " + name)
    return value


def one_function(source, name, namespace):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name]
    require(len(nodes) == 1, "one source function: " + name)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<pinned-author:" + name + ">", "exec"), namespace)
    return namespace[name]


def policy_source(author, inputs):
    common = inputs["tools/generate_hia_cold_master_common.py"]
    released = literal(inputs["tools/generate_hia_release_owner.py"], "POLICY")
    helpers = one_function(common, "helpers", {
        "ast": ast, "RELEASE_HELPERS": released,
        "HELPER_NAMES": literal(common, "HELPER_NAMES"),
    })
    transforms = []
    for path in ("tools/hia_cold_byte_loops.py", "tools/hia_cold_codec_loops.py"):
        scope = {"__name__": "_pinned_pure_source_transform"}
        exec(compile(inputs[path], path, "exec"), scope)
        transforms.append(scope)
    scope = {
        "SOURCE": literal(author, "SOURCE", augmented=True),
        "DECODER": literal(common, "DECODER"),
        "BACKREF_HELPERS": literal(inputs["tools/hia_cold_journal_backrefs.py"], "HELPERS"),
        "helpers": helpers, "accelerate": transforms[0]["accelerate"],
        "specialize": transforms[1]["specialize"],
        "specialize_archive_payload": specialize_archive_payload,
        "specialize_archive_lz_word": specialize_archive_lz_word,
    }
    return one_function(author, "source", scope)()


# Keep the historical payload and LZ component controls on their complete
# pinned F3 author. Current sealed-backref behavior has separate source controls.
# The returned inputs still contain the actual current author bytes.
def component_author(raw):
    original_oid = "b68a8f9fca2a69b9e6ed68b082785dde0a71d298"
    if pin(raw)["git_blob"] == original_oid:
        return raw
    raw = validated_component_author(raw)
    require(pin(raw)["git_blob"] == "0c5b5e3f3da1130d899061bd3070be40bdf36930",
            "exact current archive author for historical component projection")
    added = b"from tools.hia_cold_archive_validated_backref import specialize_archive_validated_backref\n"
    before = b" return specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True))))"
    after = b" return specialize_archive_validated_backref(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True)))))"
    require(raw.count(added) == 1 and raw.count(after) == 1,
            "two exact current archive author changes")
    restored = raw.replace(added, b"", 1).replace(after, before, 1)
    require(pin(restored)["git_blob"] == original_oid, "complete F3 component author inverse")
    return restored


def bound_sources(root):
    inputs = {}
    for path, expected in {**DEPENDENCIES, ORIGINAL: ORIGINAL_PIN}.items():
        raw = source_bytes(root / path)
        require(pin(raw)["git_blob"] == expected, "complete source pin: " + path)
        inputs[path] = raw
    inputs[AUTHOR] = source_bytes(root / AUTHOR)
    before = policy_source(inputs[ORIGINAL], inputs)
    after = policy_source(component_author(inputs[AUTHOR]), inputs)
    return inputs, before, after


def source_relation(before, after):
    old = {n.name: n for n in ast.parse(before).body}
    new = {n.name: n for n in ast.parse(after).body}
    require(set(new) == set(old) | {"archive_validate_chunk_rle", "archive_unpack_chunk"},
            "exact two private functions added")
    unchanged = sorted(set(old) - {"journal_scan"})
    for name in unchanged:
        require(ast.dump(old[name]) == ast.dump(new[name]), "original function unchanged: " + name)
    scan = copy.deepcopy(new["journal_scan"])
    count = 0
    for node in ast.walk(scan):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "archive_unpack_chunk":
            node.func.id = "unpack_chunk"
            count += 1
    require(count == 2 and ast.dump(scan) == ast.dump(old["journal_scan"]), "scanner complete inverse")
    # Compare every rejecting guard and its return, in original order. The only
    # extra guard is the fallback to the untouched materializing decoder.
    guards = lambda node: [(ast.dump(x.test), ast.dump(x.body[0])) for x in ast.walk(node)
                           if isinstance(x, ast.If) and len(x.body) == 1
                           and isinstance(x.body[0], ast.Return)
                           and isinstance(x.body[0].value, ast.Constant)
                           and x.body[0].value.value == 0]
    require(guards(old["unpack_chunk_rle"]) == guards(new["archive_validate_chunk_rle"]),
            "every original RLE rejection guard")
    require(guards(old["unpack_chunk"]) == guards(new["archive_unpack_chunk"]),
            "every original LZ rejection guard")
    for name in ("archive_validate_chunk_rle", "archive_unpack_chunk"):
        calls = [n.func.id for n in ast.walk(new[name]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
        require(not set(calls) & {"copyw", "copy_forward", "move_within", "fill_range", "store", "put", "word_store"},
                "new validator writes no output or state")
    return {"unchanged_functions": unchanged, "scanner_whole_ast_inverse": True,
            "original_rejection_guards_equal": True, "added_private_functions": 2,
            "ordinary_decoder_unchanged": True, "driver_changed": False,
            "workspace_bytes": STATE_BYTES, "extra_product_fds": 0,
            "decoded_output_half_open": [DECODED, DECODED_END],
            "native_execution_or_qualification": False}


@lru_cache(maxsize=2)
def compiled_source(source):
    return compile(source, "<actual-HIA-source-as-data>", "exec")


class Workspace:
    """Finite data adapter; actual original policy, no kernel syscall dispatch."""
    def __init__(self, source):
        self.state = bytearray(STATE_BYTES)
        self.output = bytearray(128)
        self.request = bytearray(128)
        self.state[DECODED:DECODED_END] = b"\xa7" * (DECODED_END - DECODED)
        self.decoded_reads = 0
        self.decoded_writes = 0
        scope = {"readbuf": bytes, "mutbuf": bytearray, "u64": int, "u32": int,
                 "length": len, "byte": self.byte, "store": self.store,
                 "word_load": self.word, "word_store": self.put,
                 "move_within": self.move, "fill_range": self.fill,
                 "choose": lambda condition, yes, no: yes if condition else no}
        exec(compiled_source(source), scope)
        # FNV arithmetic in HIA is u64. Returning the low 64 bits of this
        # source's multiply/xor polynomial is the same ring computation; this
        # adapter is needed only when observing scanner/backref controls.
        original_fingerprint = scope["chunk_fingerprint"]
        scope["chunk_fingerprint"] = lambda w, at, size: original_fingerprint(w, at, size) & U64
        self.functions = scope

    def _range(self, buffer, at, count, *, write=False):
        require(type(at) is int and type(count) is int and 0 <= at <= len(buffer)
                and 0 <= count <= len(buffer) - at, "original workspace range")
        if buffer is self.state:
            overlap = max(0, min(at + count, DECODED_END) - max(at, DECODED))
            if write:
                self.decoded_writes += overlap
            else:
                self.decoded_reads += overlap

    def word(self, buffer, at):
        self._range(buffer, at, 8)
        return struct.unpack_from("<Q", buffer, at)[0]

    def put(self, buffer, at, value):
        self._range(buffer, at, 8, write=True)
        struct.pack_into("<Q", buffer, at, value & U64)
        return 0

    def byte(self, buffer, at):
        self._range(buffer, at, 1)
        return buffer[at]

    def store(self, buffer, at, value):
        self._range(buffer, at, 1, write=True)
        require(0 <= value <= 255, "original byte store")
        buffer[at] = value
        return 0

    def move(self, buffer, target, source, count):
        self._range(buffer, source, count)
        self._range(buffer, target, count, write=True)
        buffer[target:target + count] = buffer[source:source + count]
        return 0

    def fill(self, buffer, target, count, value):
        self._range(buffer, target, count, write=True)
        require(0 <= value <= 255, "original fill byte")
        buffer[target:target + count] = bytes([value]) * count
        return 0

    def set_word(self, at, value):
        self.put(self.state, at, value)

    def get_word(self, at):
        return self.word(self.state, at)

    def load(self, raw):
        require(len(raw) <= 65536, "finite encoded chunk")
        self.state[ENCODED:ENCODED + 65536] = b"\xcc" * 65536
        self.state[ENCODED:ENCODED + len(raw)] = raw
        self.decoded_reads = self.decoded_writes = 0

    def decode(self, raw, *, candidate):
        self.load(raw)
        name = "archive_unpack_chunk" if candidate and "archive_unpack_chunk" in self.functions else "unpack_chunk"
        return self.functions[name](self.state, len(raw))

    def parse(self, size):
        return self.functions["journal_bytes"](self.state, size)

    def scan(self, phase):
        return self.functions["journal_scan"](self.request, self.output, self.state, phase, 0)

    def observable_state(self):
        return bytes(self.state[:DECODED]), bytes(self.state[DECODED_END:])
