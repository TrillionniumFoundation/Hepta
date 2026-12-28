"""Apply unchanged qualification families to the stock and compact HIA generations."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
COMMIT = "57627c2c9bf1f14af4938989fe1023ef56a3022c"
TREE = "08f4ddd2a518b5726b37cb604ce70838de88cf67"
SEED = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
BACKEND = "3999eb74880a7254c42bd35114532a908e3cd52cb4c5a476d9fb1001ab124aaa"
MANIFEST = "04bed6bc9af22dd9bd495b2eef5cde43ff2e0e2efaaf727d6a3138b5699f49a9"
EXECUTABLE = "88356122db8c5b7305b4694175fc7325342fb116caf8fda1f9e7824594d9a7ef"
COMPACT = "35d7f7440e3e85f352f460d3703d6f967df1f7feef32b070579b50f3a9f5f40f"


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source_tree(root):
    cmd = ["git", "--no-replace-objects", "-C", root, "rev-parse", "HEAD", "HEAD^{tree}"]
    require(subprocess.check_output(cmd, text=True, timeout=15).split() == [COMMIT, TREE], "source checkout")


def pinned(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, "different " + path.name)
    return raw


def config():
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "use -I -S -B")
    require(len(sys.argv) == 5, "arguments ROOT SEED BACKEND_DIRECTORY PRIVATE_OUTPUT")
    root, seed, backend, folder = map(Path, sys.argv[1:])
    require(all(p.resolve() == p for p in (root, seed, backend, folder))
            and all(not folder.is_relative_to(p) for p in (root, backend, HERE)), "absolute private paths")
    source_tree(root)
    pinned(seed, SEED)
    pinned(backend / "backend.py", BACKEND)
    os.umask(0o077)
    folder.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    return root, seed, backend, folder


def cli(exe, raw, cwd):
    env = {"PATH": "", "LANG": "C"}
    p = subprocess.run([exe], input=raw, capture_output=True, timeout=30, cwd=cwd, env=env)
    require(p.returncode == 0 and not p.stderr and p.stdout, "bad compiler CLI")
    return p.stdout


def setup(q, root, seed, backend, folder):
    program = subprocess.check_output([sys.executable, "-I", "-B", backend / "backend.py",
                                       "--root", root, "--mode", "compact"], cwd=folder, timeout=60)
    changed = program.replace(b" selfhost_exec\n", b" selfhost\n", 1)
    require(digest(changed) == COMPACT and changed != program, "different compact compiler")
    (folder / "modified-selfhost.hepta").write_bytes(changed)
    source = q.SOURCE.read_bytes()
    origin = folder / "stock-flat.bin"
    origin.write_bytes(cli(seed, source, folder))
    flat, stages = origin, []
    for key, payload in (("stock-rebuild", source), ("first", changed), ("second", changed), ("third", changed)):
        flat, receipt = q.compile_stage(folder, key, flat, payload)
        stages.append(receipt["produced_sha256"])
    require(stages[0] == digest(origin.read_bytes()) and stages[0] != stages[2]
            and stages[1] != stages[2] == stages[3], "flat fixed points")
    command, executables = seed, []
    for i in range(3):
        image = cli(command, program, folder)
        command = folder / f"cli-{i + 1}"
        command.write_bytes(image)
        command.chmod(0o500)
        executables.append(digest(image))
    require(executables[1] == executables[2] == EXECUTABLE and cli(command, changed, folder) == flat.read_bytes(),
            "CLI to flat backend mismatch")
    return {"original": origin, "modified": flat}, stages, executables


def run():
    root, seed, backend, work = config()
    from tools import qualify_hia_selfhost as q
    from tools.hia_selfhost_native_observer import build, independent_reference
    from tools.hia_selfhost_references import build_references
    q._require_native_loader_host()
    _, snapshot = q.validated_snapshot()
    require(q._phase_manifest_digest(snapshot) == MANIFEST, "source manifest")
    print("Building independent host references", flush=True)
    refs, _ = build_references(work, snapshot, q.PHASE_REFERENCE_FILES, q.QUALIFICATION_WORKERS)
    reference = independent_reference()
    require(reference["before_B0"] is True, "observer reference")
    compilers, stages, commands = setup(q, root, seed, backend, work)
    print("Flat fixed point", stages[-1], flush=True)
    observer, _ = build(work, compilers["original"], reference)
    pinned(observer, reference["expected_image_sha256"])
    sample = q.SAMPLE.read_bytes()
    for label, compiler in compilers.items():
        executable, _ = q.compile_stage(work, label + "-bytesum", compiler, sample)
        for i, payload in enumerate((b"", b"HIA native bootstrap", bytes(range(256)) * 4)):
            receipt, output = q.invoke(work, f"{label}-sample-{i}", executable, payload, capacity=1, workspace_size=1)
            require(receipt.get("status") == "returned" and receipt.get("core_u32") == q.hash_reference(payload)
                    and output == bytes([q.hash_reference(payload) & 255])
                    and receipt.get("source_unchanged") is True, "bytesum behavior")
    priority = ("names", "exports", "chain", "signed", "scalar-casts", "cli", "owned", "capacity")
    order = (*priority, *(f for f in q.QUALIFICATION_FAMILIES if f not in priority))
    require(len(order) == len(set(order)) == 19, "family inventory")
    print("Running official family workers", flush=True)
    with q._PhaseArchivePool() as archives:
        with ThreadPoolExecutor(max_workers=q.QUALIFICATION_WORKERS) as pool:
            scheduled = [(f, label, pool.submit(q._run_qualification_phase, work, f, label, compiler,
                                                MANIFEST, archives))
                         for f in order for label, compiler in compilers.items()]
            results = q._collect_qualification_phases(work, scheduled)
    checks = {}
    phases = q._merge_qualification_phases(results, checks)
    rows = []
    for (family, label), (report, receipt) in sorted(phases.items()):
        rows.append(dict(family=family, compiler=label, compiler_sha256=report["input_sha256"]["compiler"],
                         checks=len(report["checks"]), failed=sorted(k for k, v in report["checks"].items() if not v),
                         report_sha256=receipt["report_sha256"], returncode=receipt["returncode"],
                         status=report["status"]))
    require(q.source_manifest() == snapshot, "source drift")
    source_tree(root)
    pinned(seed, SEED)
    pinned(backend / "backend.py", BACKEND)
    passed = len(rows) == 38 and all(checks.values()) and all(r["returncode"] == 0 for r in rows)
    summary = dict(schema="hia.partition.backend-families.v1", commit=COMMIT, tree=TREE,
                   script_sha256=digest(Path(__file__).read_bytes()), source_manifest_sha256=MANIFEST,
                   seed_sha256=SEED, compact_source_sha256=COMPACT, flat_generations=stages, executable_generations=commands,
                   stock_observer_sha256=digest(observer.read_bytes()), reference_groups=sorted(refs),
                   checks=len(checks), failed=sum(not v for v in checks.values()), families=rows,
                   status="PASS" if passed else "HOLD")
    (work / "families.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(len(rows), len(checks), summary["failed"], summary["status"], flush=True)
    require(passed, "family qualification failed")


if __name__ == "__main__":
    run()
