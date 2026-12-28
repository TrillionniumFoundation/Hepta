"""Re-admit a private M3 compiler, join Worker body identities and rebuild an Agent from it."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys


HERE = Path(__file__).resolve().parent
B3 = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
EXEC = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
WORKER = "f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6"
SOURCE = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
SYMBOLS = ["f32", "f66", "f67", "f92", "f96", "f97", "f98", "f99"]


def need(condition, label):
    if not condition:
        raise ValueError(label)


def pin(data):
    return sha256(data).hexdigest()


def digest(path):
    return pin(path.read_bytes())


def compare_text(blob, compiler):
    """Read only. The scalar object is neither linked nor made executable."""
    need(pin(blob) == WORKER and len(blob) == 629272 and pin(compiler) == B3, "object or compiler")
    header = unpack_from("<16sHHIQQQIHHHHHH", blob)
    need(header[1:3] == (1, 62) and header[-3:] == (64, 7, 4), "ET_REL")
    sections = [unpack_from("<IIQQQQIIQQ", blob, header[6] + i * 64) for i in range(7)]
    text, table, strings = sections[1:4]
    need(text[1:3] == (1, 6) and table[1] == 2 and table[6:8] == (3, 2) and table[-1] == 24
         and sections[6][5] == 0, "scalar layout")
    names = blob[strings[4]:strings[4] + strings[5]]
    code = blob[text[4]:text[4] + text[5]]
    exports = {}
    for i in range(2, table[5] // 24):
        j, info, other, idx, address, size = unpack_from("<IBBHQQ", blob, table[4] + i * 24)
        name = names[j:names.index(b"\0", j)].decode("ascii")
        need((info, other, idx) == (18, 0, 1) and name not in exports, "binding")
        exports[name] = (address, size)
    cut = min(x[0] for x in exports.values())
    pos = cut
    for address, size in sorted(exports.values()):
        need(pos == address and size > 0, "wrapper extent")
        pos += size
    need(pos == len(code) and sorted(exports) == SYMBOLS and cut == 628030, "scalar symbols")
    prefix = len(compiler) - cut
    need(prefix == 78 and code[:cut] == compiler[prefix:], "compiler body differs")
    return {"body_bytes": cut, "body_sha256": pin(code[:cut]), "wrapper_bytes": prefix,
            "scalar_exports": sorted(exports), "scalar_wrapper_bytes": pos - cut}


def evidence(root, chain, head, expected):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", "--no-replace-objects", *args],
                                       cwd=root, text=True).strip()
    need(git("rev-parse", "HEAD") == head and not git("status", "--porcelain"), "clean compiler checkout")
    raw = (chain / "chain.json").read_bytes()
    need(pin(raw) == expected, "expected private receipts")
    document = json.loads(raw)
    need(document["status"] == "LOCAL_M3_DEVELOPMENT_CHAIN_PASS" and document["head"] == head
         and document["driver_sha256"] == digest(root / "tools/qualify_hia_m3_chain.py"), "chain identity")
    stages = "cold m0 generations m3-interrupted m3 core-interrupted core json-interrupted json " \
             "core-controls json-controls m3-worker core-worker json-worker"
    records = {}
    for label, row in zip(stages.split(), document["steps"], strict=True):
        path = chain / row["receipt"]
        need(label == row["step"] and path.resolve() == path and chain in path.parents
             and row["returncode"] == int(label.endswith("-interrupted"))
             and digest(path) == row["sha256"], "step " + label)
        records[label] = json.loads(path.read_bytes())
        need(records[label]["status"] == row["status"] and
             (row["status"] == "HOLD") == label.endswith("-interrupted"), label)
    need(records["cold"]["generation_sha256"] == [B3] * 3, "cold compiler")
    manifest = chain / "m3/installation-files/module-generation-manifest.json"
    need(str(manifest) == records["m3"]["manifest"]
         and digest(manifest) == records["m3"]["manifest_sha256"], "wrong manifest")
    return manifest, records


def rebuild(args):
    root, chain, out = args.root, args.chain, args.output
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -IB")
    need(all(p.is_absolute() and p == p.resolve() for p in (root, chain, out))
         and all(d not in out.parents for d in (root, chain)), "absolute private paths")
    manifest, records = evidence(root, chain, args.head, args.digest)
    sys.path.insert(0, str(root))
    from hepta.hia_module_compiler_v9_generation_producer import ModuleV9GenerationSelection
    from tools import qualify_hia_selfhost as q
    selected = ModuleV9GenerationSelection(manifest, records["m3"]["manifest_sha256"])
    image = manifest.parent / "generation.m3-flat-2.compiler.image.bin"
    flat = image.read_bytes()
    need(pin(flat) == B3 and digest(q.SOURCE) == SOURCE, "compiler and source")
    objects = {}
    for stage in ("m3-worker", "core-worker", "json-worker"):
        data = records[stage]["complete_compiler"]
        need(data["complete_compiler_object_emitted"] and data["all_original_function_bodies_retained"]
             and data["source_sha256"] == SOURCE and data["object_sha256"] == WORKER
             and data["fresh_worker_request_replay_equal"] and not data["compiler_entry_f0_exported"]
             and data["native_target_executions"] == 0 and data["implicit_scalar_exports"] == SYMBOLS
             and data["borrowed_export_refusal"]["error"]["code"] == "E_HIA_TYPE", stage)
        objects[stage] = compare_text((chain / stage / "complete-compiler.o").read_bytes(), flat)
    print("M3 and three code bodies verified", flush=True)
    out.mkdir(mode=0o700)
    source = q.SOURCE.read_bytes()
    obj, _ = q.compile_stage(out, "compiler-elf", image, q.profile_source(source, "selfhost_elf"),
                              output_extension=".o")
    inventory = q.inspect_selfhost_object(obj.read_bytes())
    need(inventory["text_sha256"] == B3 and inventory["entry_wrapper_bytes"] == 78, "private f0 text")
    seed, _ = q.compile_stage(out, "compiler-exec", image, q.profile_source(source, "selfhost_exec"),
                              output_extension=".exe")
    need(digest(seed) == EXEC, "unreviewed executable compiler")
    changed = q.mutate_compiler(source)
    previous = image
    controlled = []
    for index, reference in enumerate(records["cold"]["modified_generation_sha256"]):
        previous, _ = q.compile_stage(out, "changed-%d" % index, previous, changed)
        need(digest(previous) == reference, "modified successor")
        controlled.append(reference)
    need(len(controlled) == 3 and controlled[0] != controlled[1] == controlled[2] != B3, "sensitivity")
    selected.check()
    print("Seed, private f0 and edited generation verified", flush=True)
    standalone = HERE / "standalone.sh"
    area = out / "native"
    trace = out / "launches.txt"
    proc = subprocess.run(["strace", "-f", "-qq", "-s", "1024", "-e", "trace=execve,execveat,connect",
                           "-o", trace, "/bin/bash", standalone, root, seed, area],
                          capture_output=True, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": str(out)},
                          cwd=out, timeout=240)
    (out / "native.stdout").write_bytes(proc.stdout)
    (out / "native.stderr").write_bytes(proc.stderr)
    need(proc.returncode == 0 and proc.stdout.endswith(b"M3_NATIVE_COMPILER_TO_AGENT_RELEASE_PASS\n")
         and not proc.stderr, "native stage %r %r" % (proc.returncode, proc.stderr[-200:]))
    raw = trace.read_text()
    need("execveat(" not in raw, "unidentified launch")
    programs, misses = {}, 0
    for line in raw.splitlines():
        entry = re.match(r'^(\d+)\s+execve\("([^"]+)"', line)
        if entry:
            programs[entry[1]] = entry[2]
        if "connect(" in line:
            miss = re.fullmatch(r'(\d+)\s+connect\(\d+, \{sa_family=AF_UNIX, '
                                r'sun_path="/var/run/nscd/socket"\}, 110\) = -1 ENOENT \(No such file or directory\)',
                                line)
            need(miss and programs.get(miss[1]) in ("/bin/bash", "/usr/bin/bash"),
                 "unexpected transport or non-shell caller")
            misses += 1
    calls = re.findall(r'execve\("([^"]+)"', raw)
    need(len(calls) == raw.count("execve("), "incomplete trace")
    tally = Counter(Path(p).name for p in calls)
    system = {"bash", "cat", "chmod", "cmp", "cp", "dirname", "mkdir", "sha256sum", "timeout"}
    native = {"compiler", "seed", "frame", "packer", "exec", "flat", "elf", "rframe", "ipack",
              "spack", "hia-native", "hia-release", "hia-select",
              *(prefix + str(n) for prefix in ("frame-", "compiler-") for n in (1, 2, 3))}
    need(set(tally) <= system | native and all(tally[n] for n in
         ("compiler-3", "hia-native", "hia-release", "hia-select", "packer")), "unexpected child " + str(tally))
    loc = root / "experiments/hia_agent_rebuild"
    checked = subprocess.check_output([sys.executable, "-IB", loc / "check_release.py", area / "private"],
                                      cwd=out, timeout=60)
    need(json.loads(checked) == {"positive": 4, "negative": 19, "status": "PASS"}, "release controls")
    files = {}
    for name in ("seed", "compiler-1", "compiler-2", "compiler-3", "flat-1", "flat-2", "flat-3", "packer",
                 "hia-native", "private/g3/hia-release", "private/g3/hia-select",
                 "private/g3/flat.pack", "private/g3/exec.pack", "private/g3/capabilities-1.json",
                 "private/g3/capabilities-2.json", "private/g3/capabilities-3.json"):
        files[name] = digest(area / name)
    need(files["seed"] == digest(seed) == EXEC and digest(image) == B3, "seed drift")
    selected.check()
    evidence(root, chain, args.head, args.digest)
    public = {"status": "M3_TO_PRIVATE_AGENT_PASS", "head": args.head, "chain_sha256": args.digest,
              "m3_manifest_sha256": digest(manifest), "compiler_source_sha256": SOURCE,
              "flat_sha256": B3, "worker_object_sha256": WORKER, "worker_text": objects,
              "worker_objects_executed": False, "private_f0": inventory, "modified": controlled,
              "files": files, "child_exec_attempts": dict(tally), "connections": 0,
              "shell_nscd_misses": misses,
              "release_controls": json.loads(checked), "active_service_changed": False,
              "driver_sha256": digest(Path(__file__)), "shell_sha256": digest(standalone)}
    (out / "report.json").write_text(json.dumps(public, indent=2, sort_keys=True) + "\n")
    print(public["status"], sum(tally.values()), digest(out / "report.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "chain", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--digest", required=True)
    rebuild(parser.parse_args())
