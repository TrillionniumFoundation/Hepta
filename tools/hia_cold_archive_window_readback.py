"""Read-only equivalence controls for the sealed cold-archive journal window.

This module executes the actual old/new HIA policy functions as Python data
functions, using real pread on a sealed control memfd. It does not execute an
ELF, compiler, model, private task, archive owner or qualification command.
Complete original bytes and FAILED/empty evidence remain unchanged.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
from functools import lru_cache
import ast
import copy
import errno
import fcntl
from hashlib import sha1, sha256
import json
import os
import resource
from pathlib import Path
import stat
import struct
import subprocess
import sys
import time
import zipfile

BASE = "b11771029bb1356fc5363fd9836dba5e4ad7b3d8"
OLD_AUTHOR = "991a617a949744a648a3f1def9033f0aaf2f55ea"
NEW_AUTHOR = "b68a8f9fca2a69b9e6ed68b082785dde0a71d298"
AUTHOR = "tools/generate_hia_cold_master_archive.py"
ORIGINAL_AUTHOR = "tests/fixtures/hia_cold_archive_window_original_author.py.txt"
WINDOW_AUTHOR = "tests/fixtures/hia_cold_archive_payload_original_author.py.txt"
WINDOW_AUTHOR_PIN = "7a853f3113e8c924d3b1d45f402f28679e1a3c47"
ORIGINAL_CODEC = "tests/fixtures/hia_cold_archive_codec_loops_original.py.txt"
ORIGINAL_CODEC_PIN = "5370387cef547eb3849965c32bdb91bb9253799e"
DEPENDENCIES = {
    "tools/generate_hia_cold_master_common.py": "a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2",
    "tools/generate_hia_release_owner.py": "022855709d5ac3e1a2ffe6f7644f346ba0c1d65b",
    "tools/hia_cold_byte_loops.py": "b6c5c59c996a47ba19e0318a8ea18993096cb57f",
    "tools/hia_cold_codec_loops.py": "97d5b567d78a8e3d3e6ec1994f8f5dd195378e32",
    "tools/hia_cold_journal_backrefs.py": "761ff13fb2517dc0598c4a43c9a81ba6780b91d2",
    "tools/hia_cold_master_syscalls.S": "191c9820de491d99e962b6a769d3f44d1c85ee79",
    "tools/hia_cold_archive_payload.py": "210edef908a0b2f2d1e8bfaf563b5927fa94d823",
    "tools/hia_cold_archive_lz_word.py": "1b99ae855d2bf28c0e9666f7852938eb23cddcc1",
}
ARCHIVE_PIN = {
    "bytes": 345269229,
    "sha256": "497387aa8167b1c8f84a3427aa99c456f9112be2b10c58ce88c2f32d1e625a13",
}
ORIGINAL_IDS = {"run": 47411177114, "job": 145314782107, "artifact": 15883002746}
PREFIX = "hia-formal-cold.native-cold/"
U64 = (1 << 64) - 1
STATE_BYTES = 4194304
WINDOW = (3866624, 3932160)
STATE_WORDS = (2304, 2368)
AZ03 = int.from_bytes(b"HIAQAZ03", "little")


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def physical(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def source_bytes(path):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "regular single-link source")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        require(physical(os.fstat(fd)) == physical(before), "source open identity")
        chunks = []
        while True:
            block = os.read(fd, 65536)
            if not block:
                break
            chunks.append(block)
        require(physical(os.fstat(fd)) == physical(before) == physical(path.lstat()),
                "source changed during complete read")
    finally:
        os.close(fd)
    return b"".join(chunks)


def literal(source, name, *, augmented=False):
    result = None
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            require(result is None, "duplicate literal " + name)
            result = ast.literal_eval(node.value)
        elif augmented and isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            require(isinstance(node.op, ast.Add) and isinstance(result, str), "literal append shape")
            result += ast.literal_eval(node.value)
    require(result is not None, "missing literal " + name)
    return result


def compile_function(source, name, namespace):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name]
    require(len(nodes) == 1, "one original function " + name)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<original-source:" + name + ">", "exec"), namespace)
    return namespace[name]


def policy_source(author, inputs):
    common = inputs["tools/generate_hia_cold_master_common.py"].decode()
    released = literal(inputs["tools/generate_hia_release_owner.py"], "POLICY")
    namespace = {"ast": ast, "RELEASE_HELPERS": released,
                 "HELPER_NAMES": literal(common, "HELPER_NAMES")}
    original_helpers = compile_function(common, "helpers", namespace)
    transforms = []
    for name in ("tools/hia_cold_byte_loops.py", "tools/hia_cold_codec_loops.py"):
        scope = {"__name__": "_pinned_source_transform"}
        exec(compile(inputs[name], name, "exec"), scope)
        transforms.append(scope)
    scope = {
        "SOURCE": literal(author, "SOURCE", augmented=True),
        "DECODER": literal(common, "DECODER"),
        "BACKREF_HELPERS": literal(inputs["tools/hia_cold_journal_backrefs.py"], "HELPERS"),
        "helpers": original_helpers,
        "accelerate": transforms[0]["accelerate"],
        "specialize": transforms[1]["specialize"],
    }
    for path, name in (("tools/hia_cold_archive_payload.py", "specialize_archive_payload"),
                       ("tools/hia_cold_archive_lz_word.py", "specialize_archive_lz_word")):
        transform = {"__name__": "_pinned_archive_source_transform"}
        exec(compile(inputs[path], path, "exec"), transform)
        scope[name] = transform[name]
    return compile_function(author, "source", scope)()


def bound_sources(root):
    paths = {**DEPENDENCIES, AUTHOR: NEW_AUTHOR, ORIGINAL_AUTHOR: OLD_AUTHOR,
             WINDOW_AUTHOR: WINDOW_AUTHOR_PIN, ORIGINAL_CODEC: ORIGINAL_CODEC_PIN}
    inputs = {}
    for path, expected in paths.items():
        raw = source_bytes(root / path)
        require(pin(raw)["git_blob"] == expected, "source identity: " + path)
        inputs[path] = raw
    before = policy_source(inputs[ORIGINAL_AUTHOR], inputs)
    after = policy_source(inputs[WINDOW_AUTHOR], inputs)
    # Retain the exact window-only comparison after the production author adds
    # the separately controlled payload and token-read layers. Bind the entire
    # actual candidate to that ordered composition as well.
    from tools.hia_cold_archive_payload import specialize_archive_payload
    from tools.hia_cold_archive_lz_word import specialize_archive_lz_word
    require(policy_source(inputs[AUTHOR], inputs) ==
            specialize_archive_lz_word(specialize_archive_payload(after)),
            "complete production candidate equals the three controlled layers")
    historical = dict(inputs)
    historical["tools/hia_cold_codec_loops.py"] = inputs[ORIGINAL_CODEC]
    for path in (ORIGINAL_AUTHOR, WINDOW_AUTHOR, AUTHOR):
        require(policy_source(inputs[path], inputs) == policy_source(inputs[path], historical),
                "archive policy unchanged by packing-only codec extension: " + path)
    return inputs, before, after


def functions(source):
    return {n.name: n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}


def same_ast(a, b):
    return ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)


def source_relation(before, after):
    old, new = functions(before), functions(after)
    require(set(new) == set(old) | {"journal_window_read"}, "one added policy function")
    unchanged = sorted(set(old) - {"admission", "journal_scan"})
    for name in unchanged:
        require(same_ast(old[name], new[name]), "original validation/helper changed: " + name)
    admission = copy.deepcopy(new["admission"])
    stage24 = [n for n in admission.body if isinstance(n, ast.If)
               and ast.unparse(n.test) == "p == 24"]
    require(len(stage24) == 1, "original admission stage")
    body = stage24[0].body
    require([ast.unparse(n) for n in body[-3:-1]] == ["put(w, 2304, 0)", "put(w, 2312, 0)"],
            "window invalidated after original full sealed-copy hash")
    del body[-3:-1]
    require(same_ast(admission, old["admission"]), "admission whole inverse")
    scan = copy.deepcopy(new["journal_scan"])
    additions = [n for n in scan.body if isinstance(n, ast.If) and ast.unparse(n.test) == "p == 510"]
    require(len(additions) == 1, "single completed-window stage")
    scan.body.remove(additions[0])
    replacements = 0

    class Restore(ast.NodeTransformer):
        def visit_Call(self, node):
            nonlocal replacements
            if isinstance(node.func, ast.Name) and node.func.id == "journal_window_read":
                require(len(node.args) == 7 and [ast.unparse(n) for n in node.args[:3]] == ["s", "o", "w"],
                        "sequential read call shape")
                buffer, count, offset, end = [ast.unparse(n) for n in node.args[3:]]
                require((buffer, count, offset, end) in {
                    ("800000", "32", "get(w, 2032)", "502"),
                    ("800032", "8", "get(w, 2032) + 32", "505"),
                    ("800032", "size", "get(w, 2032) + 32", "503"),
                }, "only original sequential requests")
                replacements += 1
                return ast.parse("reading(o, w, get(w, 2008), " + ", ".join((buffer, count, offset, end)) + ")",
                                 mode="eval").body
            return self.generic_visit(node)

    Restore().visit(scan)
    require(replacements == 3 and same_ast(scan, old["journal_scan"]), "scanner whole inverse")
    # This is a source range argument, not a CPU/ISA or memory-safety proof.
    require(3342336 + 8192 * 64 == WINDOW[0] and WINDOW[1] - WINDOW[0] == 65536,
            "cache and copy scratch are adjacent")
    require(WINDOW[1] <= STATE_BYTES and STATE_WORDS[1] <= 4096, "original workspace bounds")
    return {"unchanged_functions": unchanged, "admission_whole_ast_inverse": True,
            "scanner_whole_ast_inverse": True, "sequential_call_replacements": replacements,
            "workspace_bytes": STATE_BYTES, "window_half_open": WINDOW,
            "window_words_half_open": STATE_WORDS,
            "back_reference_cache_half_open": [3342336, 3866624],
            "encoded_buffer_half_open": [800000, 865536],
            "decoded_buffer_half_open": [940000, 1005504],
            "copy_scratch_lifetime": "Original admission copy stages 21/22 finish before sealed-copy full hash stage 24; only subsequent sequential journal reads use the window.",
            "back_reference_reads": "Original p505/p506 direct reading calls and all p507 checks are unchanged.",
            "extra_product_fds": 0, "hardware_or_full_program_proof": False}


def word(buffer, at):
    require(type(at) is int and 0 <= at <= len(buffer) - 8, "word range")
    return struct.unpack_from("<Q", buffer, at)[0]


def put(buffer, at, value):
    require(type(at) is int and 0 <= at <= len(buffer) - 8, "word store range")
    struct.pack_into("<Q", buffer, at, value & U64)
    return 0


def byte(buffer, at):
    require(type(at) is int and 0 <= at < len(buffer), "byte range")
    return buffer[at]


def store_byte(buffer, at, value):
    require(type(at) is int and 0 <= at < len(buffer) and 0 <= value <= 255, "byte store range")
    buffer[at] = value
    return 0


def move(buffer, target, source, count):
    require(0 <= target <= len(buffer) and 0 <= source <= len(buffer)
            and 0 <= count <= len(buffer) - max(target, source), "move range")
    buffer[target:target + count] = buffer[source:source + count]
    return 0


def fill(buffer, at, count, value):
    require(0 <= at <= len(buffer) and 0 <= count <= len(buffer) - at
            and 0 <= value <= 255, "fill range")
    buffer[at:at + count] = bytes([value]) * count
    return 0


class PolicyExit(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__("original policy exit " + str(code))


@lru_cache(maxsize=2)
def compiled_policy(source):
    """Cache only immutable code, keyed by the entire source string.

    Each ReadPolicy still gets a new global namespace, workspace, descriptor
    binding and counters. Neither returned data nor any execution is cached.
    """
    require(type(source) is str, "complete policy source string")
    return compile(source, "<actual-pinned-HIA-policy-as-data>", "exec")


class ReadPolicy:
    """Actual policy state machine with a two-syscall read-only adapter.

    The caller initializes a component fixture at journal_scan, after verifying
    and sealing the fixture bytes. This is not a TerminalAuditReadback or proof
    that an original owner/whole admission lifecycle ran.
    """
    def __init__(self, source, fd, size, *, deadline_ns, pread=os.pread, clock=time.monotonic_ns):
        require(type(fd) is int and fd >= 3 and type(size) is int and size >= 0
                and os.fstat(fd).st_size == size and fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15,
                "exact sealed component input")
        self.state = bytearray(STATE_BYTES)
        self.output = bytearray(128)
        self.request = bytearray(128)
        put(self.request, 16, deadline_ns)
        put(self.state, 2008, fd)
        put(self.state, 10024, size)
        self.fd = fd
        self.pread = pread
        self.clock = clock
        self.stats = {"pread_calls": 0, "pread_returned_bytes": 0, "pread_requested_bytes": 0,
                      "clock_calls": 0, "eintr_returns": 0}
        self.trace = []
        namespace = {"readbuf": bytes, "mutbuf": bytearray, "u64": int, "u32": int,
                     "length": len, "byte": byte, "store": store_byte,
                     "word_load": word, "word_store": put, "move_within": move,
                     "fill_range": fill, "choose": lambda c, a, b: a if c else b}
        exec(compiled_policy(source), namespace)
        self.advance = namespace["advance"]
        self.window_read = namespace.get("journal_window_read")

    def syscall(self):
        number = word(self.output, 0)
        if number == 60:
            raise PolicyExit(word(self.output, 8))
        if number == 228:
            require(word(self.output, 8) == 1 and word(self.output, 16) == 1400, "original monotonic clock request")
            now = self.clock()
            put(self.state, 1400, now // 1000000000)
            put(self.state, 1408, now % 1000000000)
            self.stats["clock_calls"] += 1
            put(self.state, 8, 0)
            return
        require(number == 17, "no syscall except original clock/pread/exit")
        fd, target, count, offset = [word(self.output, at) for at in (8, 16, 24, 32)]
        require(fd == self.fd and 0 < count <= 65536 and target + count <= STATE_BYTES,
                "bounded original input descriptor request")
        self.stats["pread_calls"] += 1
        self.stats["pread_requested_bytes"] += count
        try:
            raw = self.pread(fd, count, offset)
        except OSError as error:
            require(error.errno is not None, "kernel errno")
            put(self.state, 8, (-error.errno) & U64)
            if error.errno == errno.EINTR:
                self.stats["eintr_returns"] += 1
            return
        require(type(raw) is bytes, "pread bytes")
        if len(raw) <= count:
            self.state[target:target + len(raw)] = raw
        self.stats["pread_returned_bytes"] += len(raw)
        self.trace.append((offset, count, len(raw)))
        put(self.state, 8, len(raw))

    def drive(self, start, stop):
        put(self.state, 0, start)
        put(self.state, 8, 0)
        steps = 0
        while word(self.state, 0) not in stop:
            steps += 1
            require(steps <= 100000, "finite component step bound")
            action = self.advance(self.request, self.output, self.state)
            if action == 1:
                self.syscall()
            else:
                require(action == 4, "no hash, relocation or native execution in read slice")
        return word(self.state, 0)


def checked_pair(old, new, start, stop, target, count, digest):
    a, b = old.drive(start, stop), new.drive(start, stop)
    require(a == b, "same resume phase")
    first, second = bytes(old.state[target:target + count]), bytes(new.state[target:target + count])
    require(first == second and len(first) == count, "complete returned request bytes differ")
    digest.update(struct.pack("<4Q", start, a, target, count))
    digest.update(first)
    return a, first


def replay_fd(before, after, fd, size, deadline_ns):
    old = ReadPolicy(before, fd, size, deadline_ns=deadline_ns)
    new = ReadPolicy(after, fd, size, deadline_ns=deadline_ns)
    at = 0
    chunks = 0
    references = 0
    logical_reads = 0
    digest = sha256()
    while at < size:
        require(time.monotonic_ns() < deadline_ns, "read-only comparison deadline")
        put(old.state, 2032, at)
        put(new.state, 2032, at)
        _, raw = checked_pair(old, new, 500, {502}, 800000, 32, digest)
        magic, raw_size, payload, mode = struct.unpack("<4Q", raw)
        logical_reads += 1
        _, body = checked_pair(old, new, 502, {503, 505}, 800032, payload, digest)
        logical_reads += 1
        if magic == AZ03:
            require(payload == 8 and mode == 3, "original reference framing")
            prior = struct.unpack("<Q", body)[0]
            _, prior_header = checked_pair(old, new, 505, {506}, 800000, 32, digest)
            prior_size = struct.unpack("<4Q", prior_header)[2]
            _, prior_body = checked_pair(old, new, 506, {507}, 800032, prior_size, digest)
            require(len(prior_body) == prior_size and prior < at, "original prior bytes")
            logical_reads += 2
            references += 1
        at += 32 + payload
        chunks += 1
        # These trace lists are optional per-test diagnostics, not an unbounded
        # receipt inventory. Complete stream identity is retained by the digest.
        old.trace.clear()
        new.trace.clear()
    require(at == size, "complete physical byte extent")
    require(old.stats["clock_calls"] == new.stats["clock_calls"] == chunks,
            "one unchanged original deadline check per physical chunk")
    return {"physical_chunks": chunks, "back_reference_chunks": references,
            "complete_returned_requests": logical_reads,
            "request_and_returned_byte_stream_sha256": digest.hexdigest(),
            "all_returned_bytes_equal": True, "old": old.stats, "new": new.stats,
            "logical_journal_decoding_rerun": False,
            "original_journal_semantic_admission_or_execution_qualified": False}


def sealed_member(zipped, name, deadline_ns):
    fd = os.memfd_create("archive-window-original-readback", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        os.fchmod(fd, 0o600)
        size = 0
        digest = sha256()
        with zipped.open(name) as stream:
            while True:
                require(time.monotonic_ns() < deadline_ns, "read-only capture deadline")
                block = stream.read(65536)
                if not block:
                    break
                digest.update(block)
                size += len(block)
                written = 0
                while written < len(block):
                    n = os.write(fd, block[written:])
                    require(n > 0, "complete fixture copy")
                    written += n
        require(size == zipped.getinfo(name).file_size, "whole original journal member")
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
        require(fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15, "immutable control memfd")
        second = sha256()
        at = 0
        reads = 0
        while at < size:
            require(time.monotonic_ns() < deadline_ns, "read-only complete hash deadline")
            block = os.pread(fd, min(65536, size - at), at)
            require(block, "no truncated sealed fixture")
            second.update(block)
            at += len(block)
            reads += 1
        require(second.digest() == digest.digest() and os.fstat(fd).st_size == size,
                "complete sealed fixture hash")
        return fd, {"bytes": size, "sha256": digest.hexdigest(),
                    "sealed_full_readback_pread_calls": reads,
                    "sealed_full_readback_bytes": size, "seal_bits": 15}
    except BaseException:
        os.close(fd)
        raise


def exact_members(zipped, contract):
    names = zipped.namelist()
    require(len(names) == len(set(names)) == 2187, "original complete archive inventory")
    catalog = contract["native_cold_qualification"]["phase_plan_catalog"]
    require(len(catalog) == 60 and sum(r["node_count"] for r in catalog) == 479882,
            "original fixed plan denominator")
    expected = [PREFIX + "toolchain/build-evidence/s" + str(i) + "/evidence.hiaqj" for i in range(7)]
    expected += [PREFIX + "cold/qualification/" + row["id"] + "/evidence.hiaqj" for row in catalog[:40]]
    actual = sorted(name for name in names if name.endswith("/evidence.hiaqj"))
    require(sorted(expected) == actual and len(actual) == 47, "exact original 47 journal members")
    zero = PREFIX + "cold/qualification/modified-capacity/evidence.hiaqj"
    empty_archive = PREFIX + "cold/qualification/original-owned.hiaqar"
    require(zipped.read(zero) == b"" and zipped.read(empty_archive) == b"",
            "original empty journal and unfinished archive retained")
    return expected, {"phase_count": 60, "planned_node_count": 479882,
                      "journal_members_present": 40, "missing_journal_phase_ids": [r["id"] for r in catalog[40:]],
                      "empty_modified_capacity_journal": zero, "unfinished_empty_original_owned_archive": empty_archive,
                      "qualification": False}


def write_json(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)


def cpu_snapshot(who=resource.RUSAGE_SELF):
    observed = resource.getrusage(who)
    return {"user_seconds": observed.ru_utime, "system_seconds": observed.ru_stime,
            "max_rss_kib": observed.ru_maxrss}


def cpu_delta(before, after):
    return {"user_seconds": after["user_seconds"] - before["user_seconds"],
            "system_seconds": after["system_seconds"] - before["system_seconds"],
            "max_rss_kib_observed": after["max_rss_kib"],
            "cpu_resolution_is_getrusage_seconds": True}


def partition_indices(index):
    require(type(index) is int and index in (0, 1), "one of exactly two reader workers")
    return list(range(index, 47, 2))


def boot_id():
    value = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    require(len(value) == 36, "current boot identifier")
    return value


@contextmanager
def original_archive(path, deadline_ns, expected_physical=None):
    before = physical(path.lstat())
    require(stat.S_ISREG(before[2]) and before[5] == 1, "original archive regular file")
    require(expected_physical is None or before == expected_physical, "same original artifact physical identity")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        require(physical(os.fstat(stream.fileno())) == before, "original archive descriptor")
        started = time.monotonic_ns()
        digest = sha256()
        size = 0
        while True:
            require(time.monotonic_ns() < deadline_ns, "original artifact read deadline")
            block = stream.read(65536)
            if not block:
                break
            size += len(block)
            digest.update(block)
        require({"bytes": size, "sha256": digest.hexdigest()} == ARCHIVE_PIN, "exact complete original artifact")
        stream.seek(0)
        with zipfile.ZipFile(stream) as zipped:
            yield zipped, before, {"started_ns": started, "ended_ns": time.monotonic_ns(),
                                   "complete_bytes": size, "sha256": digest.hexdigest()}
        require(physical(os.fstat(stream.fileno())) == before == physical(path.lstat()),
                "original artifact unchanged after all reads")


def original_domain(zipped):
    contract_raw = zipped.read(PREFIX + "cold/source/docs/HIA_SELFHOST_CORE_SUPPORT.json")
    require(pin(contract_raw)["git_blob"] == "77a1307b0bb81ef641dde429052b9288175163fb",
            "complete original F source contract")
    expected, domain = exact_members(zipped, json.loads(contract_raw))
    owner = zipped.read(PREFIX + "cold/process-owner.receipt")
    require(pin(owner)["sha256"] == "6e392e0689685926cd00c6e44cdd4ff9ab693fa11ab6f67e8c98bd06f2a377e3",
            "exact original timed-out owner")
    words = struct.unpack("<32Q", owner[:256])
    require((words[1], words[9], words[10], words[11], words[22]) == (2, 124, 1, 0, 1),
            "original timeout and actual reaped leader retained")
    prior_owner = {"pin": pin(owner), "complete_hex": owner.hex(),
        "status": words[1], "leader_returncode": words[9], "timed_out": bool(words[10]),
        "exit_observed_before_deadline": bool(words[11]), "leader_reaped": bool(words[22]),
        "work_seconds": words[6], "cleanup_ns": words[7],
        "original_work_elapsed_ns": words[19] - words[4]}
    return expected, domain, prior_owner


def validate_request(request, index, reader_pin, now_ns):
    require(type(request) is dict and request.get("schema") == "hepta.cold-archive-read-workers.v2",
            "original read-only worker request")
    require(type(request.get("started_ns")) is int and type(request.get("deadline_ns")) is int
            and request["deadline_ns"] - request["started_ns"] == 120 * 1000000000
            and request["started_ns"] <= now_ns < request["deadline_ns"],
            "one existing 120-second control interval, never renewed by workers")
    require(request.get("worker_count") == 2 and request.get("reader_pin") == reader_pin
            and request.get("original_archive") == ARCHIVE_PIN and request.get("original_ids") == ORIGINAL_IDS,
            "same exact implementation, original input and two-worker bound")
    require(request.get("partitions") == [partition_indices(0), partition_indices(1)],
            "complete fixed disjoint 47-member assignment")
    require(type(request.get("members")) is list and len(request["members"]) == 47
            and len(set(request["members"])) == 47, "complete original member order")
    require(type(request.get("parent_pid")) is int and request["parent_pid"] > 0
            and type(request.get("parent_pgid")) is int and request["parent_pgid"] > 0,
            "actual original caller identity")
    partition_indices(index)


def compared_member(zipped, name, index, before, after, deadline_ns):
    one_start = time.monotonic_ns()
    cpu_before = cpu_snapshot()
    fd, captured = sealed_member(zipped, name, deadline_ns)
    captured_end = time.monotonic_ns()
    try:
        frozen = physical(os.fstat(fd))
        compared = replay_fd(before, after, fd, captured["bytes"], deadline_ns)
        require(physical(os.fstat(fd)) == frozen and fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15,
                "same immutable control fixture after replay")
    finally:
        os.close(fd)
    return {"index": index, "member": name, "input": captured, "comparison": compared,
            "control_started_ns": one_start, "capture_ended_ns": captured_end,
            "control_ended_ns": time.monotonic_ns(),
            "cpu": cpu_delta(cpu_before, cpu_snapshot())}


def worker_main(request_path, expected_sha256, index):
    started = time.monotonic_ns()
    cpu_before = cpu_snapshot()
    raw = source_bytes(request_path)
    require(sha256(raw).hexdigest() == expected_sha256, "complete original worker request bytes")
    request = json.loads(raw)
    reader = source_bytes(Path(__file__).resolve())
    validate_request(request, index, pin(reader), started)
    require(os.getppid() == request["parent_pid"] and os.getpgrp() == request["parent_pgid"]
            and boot_id() == request["boot_id"], "direct child in the original owner group and boot")
    output = Path(request["output"]) / ("worker-" + str(index))
    require(output.is_dir() and not (output / "RESULT.json").exists(), "one new worker output")
    report = {"schema": "hepta.cold-archive-read-worker-result.v2", "passed": False,
              "worker_index": index, "pid": os.getpid(), "parent_pid": os.getppid(),
              "process_group": os.getpgrp(), "boot_id": request["boot_id"],
              "request_pin": pin(raw), "reader_pin": pin(reader),
              "assigned_indices": partition_indices(index), "journals": [],
              "started_ns": started, "control_deadline_ns": request["deadline_ns"],
              "native_reexecutions": 0, "model_calls": 0, "result_reuse": False}
    failure = None
    try:
        source = Path(request["source"])
        inputs, before, after = bound_sources(source)
        report["source_pins"] = {name: pin(value) for name, value in inputs.items()}
        report["policy_pins"] = {"before": pin(before.encode()), "after": pin(after.encode())}
        require(report["source_pins"] == request["source_pins"]
                and report["policy_pins"] == request["policy_pins"], "complete original policy sources")
        # Each process opens its own ZIP descriptor. No forked ZipFile or result
        # is shared; each member receives a fresh sealed memfd and two new states.
        with original_archive(Path(request["archive"]), request["deadline_ns"],
                              request["archive_physical"]) as (zipped, _, archive_read):
            report["archive_read"] = archive_read
            expected, domain, owner = original_domain(zipped)
            require(expected == request["members"] and domain == request["original_domain"]
                    and owner == request["original_cold_owner"], "same complete original domain and timed-out owner")
            for number in partition_indices(index):
                row = compared_member(zipped, expected[number], number, before, after, request["deadline_ns"])
                report["journals"].append(row)
                write_json(output / ("journal-" + str(number).zfill(2) + ".json"), row)
                print(json.dumps(row, sort_keys=True), flush=True)
        require(all(source_bytes(source / name) == value for name, value in inputs.items()),
                "all source bytes stable after this worker")
        require(source_bytes(request_path) == raw and source_bytes(Path(__file__).resolve()) == reader
                and os.getppid() == request["parent_pid"] and boot_id() == request["boot_id"],
                "same original caller, request, reader bytes and boot at terminal")
        require(time.monotonic_ns() < request["deadline_ns"], "worker finished inside original control deadline")
        report["passed"] = len(report["journals"]) == len(partition_indices(index))
    except BaseException as error:
        failure = error
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    report["ended_ns"] = time.monotonic_ns()
    report["cpu"] = cpu_delta(cpu_before, cpu_snapshot())
    report["compiled_code_cache"] = compiled_policy.cache_info()._asdict()
    report["self_report_is_not_process_exit"] = True
    write_json(output / "RESULT.json", report)
    if failure is not None:
        raise failure
    return 0 if report["passed"] else 1


def launch_two_workers(commands, output, deadline_ns):
    """Observe actual direct-child waits; original outer owner owns descendants.

    This helper never starts a session or enlarges the existing control budget.
    On any error it kills/waits its own children; only the unchanged outer
    process owner may grant complete group/ECHILD cleanup authority.
    """
    require(type(commands) is list and len(commands) == 2, "exactly two read-only worker commands")
    launched = []
    failure = None
    try:
        for index, command in enumerate(commands):
            require(time.monotonic_ns() < deadline_ns, "original control deadline before dispatch")
            directory = output / ("worker-" + str(index))
            directory.mkdir(mode=0o700)
            intent = {"index": index, "argv": command, "parent_pid": os.getpid(),
                      "parent_pgid": os.getpgrp(), "started_ns": time.monotonic_ns(),
                      "deadline_ns": deadline_ns, "new_session": False, "close_fds": True}
            write_json(directory / "INTENT.json", intent)
            with (directory / "stdout").open("xb") as stdout, (directory / "stderr").open("xb") as stderr:
                process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                           close_fds=True, start_new_session=False)
            launched.append((process, directory, {**intent, "pid": process.pid,
                                                 "returncode": None, "wait_observed_ns": None}))
        while any(row["returncode"] is None for _, _, row in launched):
            require(time.monotonic_ns() < deadline_ns, "original control deadline while waiting")
            for process, directory, row in launched:
                if row["returncode"] is None:
                    code = process.poll()  # Popen performs the actual waitpid here.
                    if code is not None:
                        row.update(returncode=code, wait_observed_ns=time.monotonic_ns())
            if any(row["returncode"] is None for _, _, row in launched):
                time.sleep(0.005)
    except BaseException as error:
        failure = error
    finally:
        cleanup_started = time.monotonic_ns()
        cleanup_deadline = cleanup_started + 3 * 1000000000
        for process, _, row in launched:
            if process.poll() is None:
                try:
                    process.kill()
                    row["cleanup_kill_sent"] = True
                except ProcessLookupError:
                    pass
        for process, directory, row in launched:
            if row["returncode"] is None:
                try:
                    row["returncode"] = process.wait(timeout=max(0.001, (cleanup_deadline - time.monotonic_ns()) / 1e9))
                    row["wait_observed_ns"] = time.monotonic_ns()
                except subprocess.TimeoutExpired:
                    row["direct_child_terminal_unknown"] = True
            row["direct_child_reaped"] = row["returncode"] is not None
            row["descendant_cleanup_authority"] = False
            row["cleanup_started_ns"] = cleanup_started
            row["cleanup_ended_ns"] = time.monotonic_ns()
            if row["direct_child_reaped"]:
                row["stdout"] = pin(source_bytes(directory / "stdout"))
                row["stderr"] = pin(source_bytes(directory / "stderr"))
            write_json(directory / "CALLER-OBSERVATION.json", row)
    records = [row for _, _, row in launched]
    write_json(output / "WORKER-LIFECYCLES.json", {"workers": records,
        "actual_direct_children_reaped": len(records) == 2 and all(row["direct_child_reaped"] for row in records),
        "complete_group_echild_requires_original_outer_owner": True,
        "error": None if failure is None else {"type": type(failure).__name__, "message": str(failure)}})
    if failure is not None:
        raise failure
    require(len(records) == 2 and all(row["returncode"] == 0 and row["wait_observed_ns"] < deadline_ns
                                     for row in records), "both actual worker terminals before original deadline")
    return records


def validate_worker_result(document, request, request_pin, index, actual_pid):
    require(document.get("schema") == "hepta.cold-archive-read-worker-result.v2"
            and document.get("worker_index") == index and document.get("pid") == actual_pid
            and document.get("parent_pid") == request["parent_pid"]
            and document.get("process_group") == request["parent_pgid"]
            and document.get("boot_id") == request["boot_id"]
            and document.get("request_pin") == request_pin and document.get("reader_pin") == request["reader_pin"]
            and document.get("assigned_indices") == partition_indices(index)
            and document.get("control_deadline_ns") == request["deadline_ns"],
            "worker result belongs to the actual original child/request")
    require(document.get("source_pins") == request["source_pins"]
            and document.get("policy_pins") == request["policy_pins"], "complete worker source binding")
    require(document.get("passed") is True and document.get("result_reuse") is False
            and document.get("native_reexecutions") == document.get("model_calls") == 0,
            "complete read-only worker, never reused results")
    rows = document.get("journals")
    require(type(rows) is list and [row.get("index") for row in rows] == partition_indices(index),
            "all assigned journals exactly once in original order")
    for row in rows:
        require(row["member"] == request["members"][row["index"]]
                and row["comparison"]["all_returned_bytes_equal"] is True,
                "each full original member comparison")
    require(request["started_ns"] <= document["started_ns"] <= document["ended_ns"] < request["deadline_ns"],
            "worker original control interval")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker-request", type=Path)
    parser.add_argument("--worker-request-sha256")
    parser.add_argument("--worker-index", type=int)
    args = parser.parse_args(argv)
    if args.worker_request is not None:
        require(args.source is None and args.archive is None and args.output is None
                and args.worker_request_sha256 is not None and args.worker_index is not None,
                "one original worker request only")
        return worker_main(args.worker_request, args.worker_request_sha256, args.worker_index)
    require(args.source is not None and args.archive is not None and args.output is not None
            and args.worker_request_sha256 is None and args.worker_index is None, "complete original control inputs")
    started = time.monotonic_ns()
    cpu_before = cpu_snapshot()
    child_cpu_before = cpu_snapshot(resource.RUSAGE_CHILDREN)
    # The unchanged original outer owner enforces its earlier 120+3 interval.
    # This local deadline can never authorize a renewal or an extra worker budget.
    deadline_ns = started + 120 * 1000000000
    source, archive, output = args.source.resolve(), args.archive.resolve(), args.output.resolve()
    require(not output.is_relative_to(source) and output != archive and not output.is_relative_to(archive),
            "independent new readback output")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": "hepta.cold-archive-window-original-readback.v2",
              "original_ids": ORIGINAL_IDS, "original_source": BASE, "original_archive": ARCHIVE_PIN,
              "started_ns": started, "control_deadline_ns": deadline_ns, "journals": [],
              "passed": False, "native_reexecutions": 0, "model_calls": 0,
              "original_business_allowance_renewed": False, "original_cold_qualified": False,
              "new_candidate_cold_qualified": False, "measured_native_speedup": None,
              "total_economic_cost": None, "read_only_worker_count": 2, "expected_journal_count": 47,
              "previous_episode_results_reused": False, "original_outer_owner_required": True}
    failure = None
    try:
        inputs, before, after = bound_sources(source)
        report["source_pins"] = {name: pin(raw) for name, raw in inputs.items()}
        report["policy_pins"] = {"before": pin(before.encode()), "after": pin(after.encode())}
        report["source_relation"] = source_relation(before, after)
        reader = source_bytes(Path(__file__).resolve())
        with original_archive(archive, deadline_ns) as (zipped, archive_physical, archive_read):
            expected, domain, owner = original_domain(zipped)
            report.update(original_domain=domain, original_cold_owner=owner, archive_read=archive_read)
        request = {"schema": "hepta.cold-archive-read-workers.v2",
                   "started_ns": started, "deadline_ns": deadline_ns,
                   "worker_count": 2, "partitions": [partition_indices(0), partition_indices(1)],
                   "source": str(source), "archive": str(archive), "output": str(output),
                   "reader_pin": pin(reader), "source_pins": report["source_pins"],
                   "policy_pins": report["policy_pins"], "original_archive": ARCHIVE_PIN,
                   "archive_physical": archive_physical, "original_ids": ORIGINAL_IDS,
                   "members": expected, "original_domain": domain, "original_cold_owner": owner,
                   "parent_pid": os.getpid(), "parent_pgid": os.getpgrp(), "boot_id": boot_id()}
        request_path = output / "WORKER-REQUEST.json"
        request_pin = write_json(request_path, request)
        report["worker_request"] = request_pin
        commands = [[sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                     "--worker-request", str(request_path), "--worker-request-sha256", request_pin["sha256"],
                     "--worker-index", str(index)] for index in range(2)]
        lifecycles = launch_two_workers(commands, output, deadline_ns)
        report["worker_lifecycles"] = lifecycles
        result_files = []
        for index, lifecycle in enumerate(lifecycles):
            raw = source_bytes(output / ("worker-" + str(index)) / "RESULT.json")
            document = json.loads(raw)
            rows = validate_worker_result(document, request, request_pin, index, lifecycle["pid"])
            report["journals"].extend(rows)
            result_files.append({"index": index, "pin": pin(raw), "cpu": document["cpu"],
                                 "started_ns": document["started_ns"], "ended_ns": document["ended_ns"],
                                 "compiled_code_cache": document["compiled_code_cache"]})
        report["worker_result_files"] = result_files
        report["journals"].sort(key=lambda row: row["index"])
        require([row["index"] for row in report["journals"]] == list(range(47)),
                "this episode completed all 47 original journals, with no results from other runs")
        for row in report["journals"]:
            write_json(output / ("journal-" + str(row["index"]).zfill(2) + ".json"), row)
            print(json.dumps(row, sort_keys=True), flush=True)
        require(all(source_bytes(source / name) == raw for name, raw in inputs.items())
                and source_bytes(Path(__file__).resolve()) == reader
                and pin(source_bytes(request_path)) == request_pin, "all complete source and request bytes stable")
        with original_archive(archive, deadline_ns, archive_physical) as (zipped, _, final_archive_read):
            require(original_domain(zipped) == (expected, domain, owner), "complete original terminal domain unchanged")
            report["terminal_archive_full_read"] = final_archive_read
        report["totals"] = {version: {field: sum(row["comparison"][version][field] for row in report["journals"])
                                      for field in ("pread_calls", "pread_requested_bytes", "pread_returned_bytes",
                                                    "clock_calls", "eintr_returns")} for version in ("old", "new")}
        require(time.monotonic_ns() < deadline_ns, "all readback and terminal verification inside original interval")
        report["passed"] = True
    except BaseException as error:
        failure = error
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    report["ended_ns"] = time.monotonic_ns()
    report["control_elapsed_ns"] = report["ended_ns"] - started
    report["caller_cpu"] = cpu_delta(cpu_before, cpu_snapshot())
    report["reaped_child_cpu"] = cpu_delta(child_cpu_before, cpu_snapshot(resource.RUSAGE_CHILDREN))
    report["accounting"] = {
        "wall_is_one_caller_interval_not_sum_of_parallel_worker_spans": True,
        "worker_cpu_reports_are_nested_in_reaped_child_cpu_not_added_twice": True,
        "member_spans_are_nested_in_worker_spans": True,
        "final_report_serialization_and_caller_exit_are_in_original_outer_owner": True,
        "self_report_is_not_complete_economic_or_group_cleanup_authority": True}
    result_pin = write_json(output / "RESULT.json", report)
    print(json.dumps({"result": result_pin, "passed": report["passed"], "journals": len(report["journals"])},
                     sort_keys=True), flush=True)
    if failure is not None:
        raise failure
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
