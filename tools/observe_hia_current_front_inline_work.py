"""Compare complete captured cold-plan inputs using independently built frontends.

This is a bounded development observation, not a whole-cold qualification.
The original nineteen assembly calls, input bytes and argv are retained. Two
rounds alternate original/current order. All producer and source bytes are
captured before entry and rechecked after the final child is reaped.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import signal
import stat
import struct
import subprocess
import time
import traceback

HEAD = "15be815a7233693fa6978a45419c35cc89929f66"
TREE = "36ce4f04d19892b576ddb97522973ba8b3ae0e10"
PLAN_PIN = (6949, "f31e7eaa35d9f759cc3e2ecb006aad7ae274327c7888b854dc13684f31afc949")
IMAGES = {
    "original": (1172649, "0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0"),
    "current": (1175318, "6f84f559510aeb55096dc2ffb72f36dbfb4ffa68801dff2e399e188aff2f528f"),
}
PHASES = (
    ("reference-capacity", 501, 28719, "0972e347d243175a1897e5bf1f1c6c4d30f311fccf7b2211180564ba0bcd597f", 12),
    ("reference-cli", 309, 2568519, "fff7bc260cee856127f1ee123fe6de4ac268435af507c646505a71e01375b7f8", 7),
)
CASE_PIN = (11192933, "0e1b9a51c8b0ceb3c5ad0eebc064e6bb62f3a912523185cbbc3a5401c9b94f2a")
WORK, CLEANUP, ROUNDS = 180, 3, 2


def require(value, message):
    if not value:
        raise ValueError(message)


def pair(raw):
    return len(raw), sha256(raw).hexdigest()


def pin(raw):
    count, digest = pair(raw)
    return {"bytes": count, "sha256": digest}


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def identity(info):
    return info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns


class Captures:
    def __init__(self):
        self.files = {}
        self.trees = []

    def read(self, path):
        path = Path(path).absolute()
        if path in self.files:
            descriptor, before, wanted = self.files[path]
            require(identity(path.lstat()) == before, "captured path identity changed")
        else:
            descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            info = os.fstat(descriptor)
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 128 << 20,
                    "bounded single-link regular capture required")
            before, wanted = identity(info), None
            self.files[path] = descriptor, before, wanted
        os.lseek(descriptor, 0, os.SEEK_SET)
        chunks = []
        while True:
            part = os.read(descriptor, 1 << 20)
            if not part:
                break
            chunks.append(part)
        raw = b"".join(chunks)
        require(identity(os.fstat(descriptor)) == before == identity(path.lstat()) and len(raw) == before[4],
                "captured file changed while reading")
        require(wanted is None or pair(raw) == wanted, "captured file bytes changed")
        self.files[path] = descriptor, before, pair(raw)
        return raw

    @staticmethod
    def members(root):
        result = {}
        for parent, directories, files in os.walk(root, followlinks=False):
            for name in directories:
                path = Path(parent) / name
                require(stat.S_ISDIR(path.lstat().st_mode), "producer directory symlink refused")
            for name in files:
                path = Path(parent) / name
                result[str(path.relative_to(root))] = path
        return result

    def tree(self, root):
        root = Path(root).absolute()
        require(stat.S_ISDIR(root.lstat().st_mode), "producer tree required")
        members = self.members(root)
        require(0 < len(members) < 700, "bounded complete producer tree required")
        self.trees.append((root, set(members)))
        for path in members.values():
            self.read(path)

    def recheck(self):
        for root, names in self.trees:
            require(set(self.members(root)) == names, "complete producer member domain changed")
        for path in self.files:
            self.read(path)

    def close(self):
        for descriptor, _, _ in self.files.values():
            os.close(descriptor)


def selected_calls(raw, phase, count, cases):
    """Read the complete frozen plan; reconstruct only literals and pure slices."""
    position, live, selected = 32, {}, []
    for node in range(count):
        op, ident, length, size = struct.unpack_from("<4Q", raw, position)
        position += 32
        args = struct.unpack_from("<" + "Q" * length, raw, position)
        position += length * 8
        data = raw[position:position + size]
        require(len(data) == size, "truncated complete plan")
        position += size
        value = None
        if op == 1:
            value = ("image", data.decode()) if data != b"case_sources" else cases
        elif op == 2:
            value = data
        elif op == 3 and isinstance(live[args[0]], bytes):
            source, offset, extent = live[args[0]], args[1], args[2]
            extent = len(source) - offset if extent == (1 << 64) - 1 else extent
            require(offset <= len(source) and extent <= len(source) - offset, "source slice bounds differ")
            value = source[offset:offset + extent]
        elif op == 4 and all(isinstance(live[x], bytes) for x in args):
            value = b"".join(live[x] for x in args)
        elif op == 5 and live[args[0]] == ("image", "assembly"):
            require(isinstance(live[args[1]], bytes) and args[2] == 20 and args[4] == 0,
                    "original concrete assembly input/budget required")
            cursor, argv = 8, []
            for _ in range(struct.unpack_from("<Q", data)[0]):
                size = struct.unpack_from("<Q", data, cursor)[0]
                cursor += 8
                argv.append(data[cursor:cursor + size].decode())
                cursor += size
            require(cursor == len(data) and argv in (["child"], ["child", "--agent-compact"]),
                    "original complete argv differs")
            selected.append({"phase": phase, "node": node, "argv": argv, "seconds": args[2],
                             "raw": live[args[1]], "input": pin(live[args[1]])})
        if op == 11:
            for dropped in args:
                del live[dropped]
        if ident:
            live[ident] = value
    require(position == len(raw), "complete source-plan traversal differs")
    return selected


def observe(source, construction, output):
    source, construction, output = source.resolve(strict=True), construction.resolve(strict=True), output.absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    captures = Captures()
    report = {"schema": "hepta.hia.current-frontend-work-observation.v1", "passed": False,
              "whole_cold_qualified": False, "whole_delivery_qualified": False, "cases": 0,
              "native_calls": 0, "work_seconds": WORK, "cleanup_seconds": CLEANUP,
              "rounds": ROUNDS, "original_call_seconds": 20, "observations": []}
    began = time.monotonic_ns()
    def deadline(signum, frame):
        raise TimeoutError("fixed 180-second development observation or external termination")
    previous_alarm, previous_term = signal.signal(signal.SIGALRM, deadline), signal.signal(signal.SIGTERM, deadline)
    signal.setitimer(signal.ITIMER_REAL, WORK)
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(source), *args])
    try:
        report["observer"] = pin(captures.read(Path(__file__)))
        require(git("rev-parse", "HEAD").decode().strip() == HEAD and
                git("rev-parse", "HEAD^{tree}").decode().strip() == TREE and
                git("status", "--porcelain=v1", "--untracked-files=all") == b"", "exact clean predecessor source required")
        captures.tree(construction)
        plan_raw = captures.read(construction / "FROZEN-PLAN.json")
        require(pair(plan_raw) == PLAN_PIN, "actual construction plan differs")
        plan = json.loads(plan_raw)
        built_raw = captures.read(construction / "CONSTRUCTION.json")
        built = json.loads(built_raw)
        require(built["passed"] is True and built["native_calls"] == 92 and built["echild"] is True and
                built["source"] == plan["source"] == {"head": HEAD, "tree": TREE} and built["plan"] == pin(plan_raw),
                "complete actual producer construction differs")
        def source_bytes(name, wanted):
            raw = captures.read(source / name)
            require(pin(raw) == wanted and raw == git("cat-file", "blob", HEAD + ":" + name),
                    "complete source identity differs: " + name)
            return raw
        for name, wanted in plan["source_files"].items():
            source_bytes(name, wanted)
        for name, wanted in built["products"].items():
            require(pin(captures.read(construction / "products" / name)) == wanted, "complete actual product differs")
        calls = json.loads(captures.read(construction / "construction" / "construction.json"))["calls"]
        require(len(calls) == 92, "all ninety-two actual producer calls required")
        for index, row in enumerate(calls):
            require(row["call"] == index and row["returncode"] == 0 and row["child_reaped"] is True and
                    row["timeout_seconds"] == 30, "actual producer return/budget differs")
            for suffix, field in (("input", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
                raw = captures.read(construction / "construction" / (row["raw_prefix"] + "." + suffix))
                require(pin(raw) == row[field] and (suffix != "stderr" or raw == b""), "actual producer raw differs")
            candidates = [p for p, (_, _, pp) in captures.files.items()
                          if p.name == row["tool"] and {"bytes": pp[0], "sha256": pp[1]} == row["tool_image"]]
            require(bool(candidates), "actual producer image binding absent")
        images = {variant: construction / "products" / (variant + "-assembly.elf") for variant in IMAGES}
        for variant, path in images.items():
            require(pair(captures.read(path)) == IMAGES[variant], "complete comparison image differs")
        cases = source_bytes("examples/hia_bootstrap/cold_plans/capacity.hiadat",
                             {"bytes": CASE_PIN[0], "sha256": CASE_PIN[1]})
        selected = []
        for phase, nodes, size, digest, expected in PHASES:
            raw = source_bytes("examples/hia_bootstrap/cold_plans/" + phase + ".hiacases",
                               {"bytes": size, "sha256": digest})
            rows = selected_calls(raw, phase, nodes, cases)
            require(len(rows) == expected, "all original selected phase calls required")
            selected.extend(rows)
        require(len(selected) == 19, "exact nineteen complete cold inputs required")
        for index, row in enumerate(selected):
            (output / ("input-%02d.bin" % index)).write_bytes(row["raw"])
        report["source"] = {"head": HEAD, "tree": TREE}
        report["construction"] = pin(built_raw)
        report["source_and_producer_captures"] = len(captures.files)
        report["cases"] = len(selected)
        report["pre_entry_elapsed_ns"] = time.monotonic_ns() - began
        for round_index in range(ROUNDS):
            for index, row in enumerate(selected):
                comparison = []
                order = ("original", "current") if (round_index + index) % 2 == 0 else ("current", "original")
                for variant in order:
                    started, usage = time.monotonic_ns(), resource.getrusage(resource.RUSAGE_CHILDREN)
                    child = subprocess.Popen(row["argv"], executable=images[variant], stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True,
                        env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"})
                    try:
                        stdout, stderr = child.communicate(row["raw"], timeout=row["seconds"])
                    except BaseException:
                        child.kill()
                        child.communicate(timeout=CLEANUP)
                        raise
                    after = resource.getrusage(resource.RUSAGE_CHILDREN)
                    stem = "call-%03d" % report["native_calls"]
                    (output / (stem + ".stdout")).write_bytes(stdout)
                    (output / (stem + ".stderr")).write_bytes(stderr)
                    observed = {"round": round_index, "case": index, "phase": row["phase"], "node": row["node"],
                        "variant": variant, "order": list(order), "argv": row["argv"], "input": row["input"],
                        "image": {"bytes": IMAGES[variant][0], "sha256": IMAGES[variant][1]},
                        "pid": child.pid, "returncode": child.returncode, "child_reaped": child.returncode is not None,
                        "stdout": pin(stdout), "stderr": pin(stderr), "wall_ns": time.monotonic_ns() - started,
                        "user_seconds": after.ru_utime - usage.ru_utime, "system_seconds": after.ru_stime - usage.ru_stime,
                        "raw_prefix": stem}
                    require(observed["child_reaped"], "comparison child was not reaped")
                    report["observations"].append(observed)
                    report["native_calls"] += 1
                    comparison.append((child.returncode, stdout, stderr))
                    save(output / "REPORT.json", report)
                require(comparison[0] == comparison[1], "complete original/current return or output differs")
                print("PAIR", round_index, index, row["phase"], row["node"], "IDENTICAL", flush=True)
        require(report["native_calls"] == 76, "all seventy-six native calls required")
        captures.recheck()
        require(git("rev-parse", "HEAD").decode().strip() == HEAD and
                git("status", "--porcelain=v1", "--untracked-files=all") == b"", "predecessor source changed")
        try:
            os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            report["echild"] = True
        else:
            raise ValueError("unreaped comparison child")
        report["totals"] = {variant: {metric: sum(x[metric] for x in report["observations"] if x["variant"] == variant)
            for metric in ("wall_ns", "user_seconds", "system_seconds")} for variant in IMAGES}
        report["passed"] = True
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_alarm)
        signal.signal(signal.SIGTERM, previous_term)
        report["elapsed_ns"] = time.monotonic_ns() - began
        try:
            captures.recheck()
            report["final_captures_unchanged"] = True
        except BaseException:
            report["passed"] = False
            report["final_capture_error"] = traceback.format_exc()
            raise
        finally:
            captures.close()
            save(output / "REPORT.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--construction", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = observe(args.source, args.construction, args.output)
    print("DEVELOPMENT_WORK_OBSERVATION_PASS", json.dumps({key: result[key] for key in
        ("passed", "cases", "native_calls", "elapsed_ns", "pre_entry_elapsed_ns", "totals", "echild",
         "whole_cold_qualified", "whole_delivery_qualified")}, sort_keys=True), flush=True)
