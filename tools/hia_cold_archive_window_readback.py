"""Read-only equivalence controls for the sealed cold-archive journal window.

This module executes the actual old/new HIA policy functions as Python data
functions, using real pread on a sealed control memfd. It does not execute an
ELF, compiler, model, private task, archive owner or qualification command.
Complete original bytes and FAILED/empty evidence remain unchanged.
"""
from __future__ import annotations
import argparse
import ast
import copy
import errno
import fcntl
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import struct
import time
import zipfile

BASE = "b11771029bb1356fc5363fd9836dba5e4ad7b3d8"
OLD_AUTHOR = "991a617a949744a648a3f1def9033f0aaf2f55ea"
NEW_AUTHOR = "7a853f3113e8c924d3b1d45f402f28679e1a3c47"
AUTHOR = "tools/generate_hia_cold_master_archive.py"
ORIGINAL_AUTHOR = "tests/fixtures/hia_cold_archive_window_original_author.py.txt"
DEPENDENCIES = {
    "tools/generate_hia_cold_master_common.py": "a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2",
    "tools/generate_hia_release_owner.py": "022855709d5ac3e1a2ffe6f7644f346ba0c1d65b",
    "tools/hia_cold_byte_loops.py": "b6c5c59c996a47ba19e0318a8ea18993096cb57f",
    "tools/hia_cold_codec_loops.py": "5370387cef547eb3849965c32bdb91bb9253799e",
    "tools/hia_cold_journal_backrefs.py": "761ff13fb2517dc0598c4a43c9a81ba6780b91d2",
    "tools/hia_cold_master_syscalls.S": "191c9820de491d99e962b6a769d3f44d1c85ee79",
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
    return compile_function(author, "source", scope)()


def bound_sources(root):
    paths = {**DEPENDENCIES, AUTHOR: NEW_AUTHOR, ORIGINAL_AUTHOR: OLD_AUTHOR}
    inputs = {}
    for path, expected in paths.items():
        raw = source_bytes(root / path)
        require(pin(raw)["git_blob"] == expected, "source identity: " + path)
        inputs[path] = raw
    before = policy_source(inputs[ORIGINAL_AUTHOR], inputs)
    after = policy_source(inputs[AUTHOR], inputs)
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
        exec(compile(source, "<actual-pinned-HIA-policy-as-data>", "exec"), namespace)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    started = time.monotonic_ns()
    # This is a new read-only control deadline, not a renewed original 180s gate.
    deadline_ns = started + 120 * 1000000000
    output = args.output.resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": "hepta.cold-archive-window-original-readback.v1",
              "original_ids": ORIGINAL_IDS, "original_source": BASE, "original_archive": ARCHIVE_PIN,
              "started_ns": started, "control_deadline_ns": deadline_ns, "journals": [],
              "passed": False, "native_reexecutions": 0, "model_calls": 0,
              "original_business_allowance_renewed": False, "original_cold_qualified": False,
              "new_candidate_cold_qualified": False, "measured_native_speedup": None,
              "total_economic_cost": None}
    failure = None
    try:
        inputs, before, after = bound_sources(args.source.resolve())
        report["source_pins"] = {name: pin(raw) for name, raw in inputs.items()}
        report["policy_pins"] = {"before": pin(before.encode()), "after": pin(after.encode())}
        report["source_relation"] = source_relation(before, after)
        archive_before = physical(args.archive.lstat())
        require(stat.S_ISREG(archive_before[2]) and archive_before[5] == 1, "original archive regular file")
        archive_fd = os.open(args.archive, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        with os.fdopen(archive_fd, "rb") as stream:
            require(physical(os.fstat(stream.fileno())) == archive_before, "original archive descriptor")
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
                contract_raw = zipped.read(PREFIX + "cold/source/docs/HIA_SELFHOST_CORE_SUPPORT.json")
                require(pin(contract_raw)["git_blob"] == "77a1307b0bb81ef641dde429052b9288175163fb",
                        "complete original F source contract")
                expected, domain = exact_members(zipped, json.loads(contract_raw))
                report["original_domain"] = domain
                owner = zipped.read(PREFIX + "cold/process-owner.receipt")
                require(pin(owner)["sha256"] == "6e392e0689685926cd00c6e44cdd4ff9ab693fa11ab6f67e8c98bd06f2a377e3",
                        "exact original timed-out owner")
                words = struct.unpack("<32Q", owner[:256])
                require((words[1], words[9], words[10], words[11], words[22]) == (2, 124, 1, 0, 1),
                        "original timeout and actual reaped leader retained")
                report["original_cold_owner"] = {"pin": pin(owner), "complete_hex": owner.hex(),
                    "status": words[1], "leader_returncode": words[9], "timed_out": bool(words[10]),
                    "exit_observed_before_deadline": bool(words[11]), "leader_reaped": bool(words[22]),
                    "work_seconds": words[6], "cleanup_ns": words[7],
                    "original_work_elapsed_ns": words[19] - words[4]}
                for index, name in enumerate(expected):
                    one_start = time.monotonic_ns()
                    fd, captured = sealed_member(zipped, name, deadline_ns)
                    try:
                        frozen = physical(os.fstat(fd))
                        compared = replay_fd(before, after, fd, captured["bytes"], deadline_ns)
                        require(physical(os.fstat(fd)) == frozen and fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15,
                                "same immutable control fixture after replay")
                    finally:
                        os.close(fd)
                    row = {"member": name, "input": captured, "comparison": compared,
                           "control_started_ns": one_start, "control_ended_ns": time.monotonic_ns()}
                    report["journals"].append(row)
                    write_json(output / ("journal-" + str(index).zfill(2) + ".json"), row)
                    print(json.dumps({"index": index, "member": name, "input": captured, "comparison": compared},
                                     sort_keys=True), flush=True)
            require(physical(os.fstat(stream.fileno())) == archive_before == physical(args.archive.lstat()),
                    "original artifact unchanged after all reads")
        require(all(source_bytes(args.source.resolve() / name) == raw for name, raw in inputs.items()),
                "all source bytes stable after controls")
        report["totals"] = {version: {field: sum(row["comparison"][version][field] for row in report["journals"])
                                      for field in ("pread_calls", "pread_requested_bytes", "pread_returned_bytes",
                                                    "clock_calls", "eintr_returns")} for version in ("old", "new")}
        report["passed"] = len(report["journals"]) == 47
    except BaseException as error:
        failure = error
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    report["ended_ns"] = time.monotonic_ns()
    report["control_elapsed_ns"] = report["ended_ns"] - started
    result_pin = write_json(output / "RESULT.json", report)
    print(json.dumps({"result": result_pin, "passed": report["passed"], "journals": len(report["journals"])},
                     sort_keys=True), flush=True)
    if failure is not None:
        raise failure
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
