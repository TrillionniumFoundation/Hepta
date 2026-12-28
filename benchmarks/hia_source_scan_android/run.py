"""Run the same temporary ARM64 ELF library in two ART processes and a reload probe."""
import argparse
import json
from pathlib import Path
import secrets
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build
from a64 import digest, require, ROOT, KERNELS, LIMIT, PROFILES

STAGES = ("art_first", "direct_open", "direct_reopen", "art_second")


def payload(root, base, files, output):
    answers, corpora = [], []
    with output.open("xb") as stream:
        for suffixes in ([".hepta"], [".py", ".md", ".json"]):
            count, data = base.corpus(root, files, suffixes)
            stream.write(data)
            rows = [[base.oracle(data[i:i+LIMIT], k) for k in KERNELS]
                    for i in range(0, len(data), LIMIT)]
            require([sum(z) for z in zip(*rows)] == [data.count(b"\n"), len(data.decode("utf-8"))],
                    "aggregate oracle")
            answers.append(rows)
            corpora.append(dict(files=count, bytes=len(data), sha256=digest(data)))
    return answers, corpora


def parse(stdout, art, answers, corpora, objects):
    lines = iter(stdout.decode("ascii").splitlines())

    def expect(*args):
        require(next(lines, None) == " ".join(map(str, args)), "unexpected " + str(args[0]) + " record")

    def read(prefix, size):
        columns = next(lines, "").split()
        require(len(columns) == size and columns[0] == prefix, "record " + prefix)
        return list(map(int, columns[1:]))

    def texts(phase):
        observed = []
        for index, (profile, kernel) in enumerate((p, k) for p in PROFILES for k in KERNELS):
            item = objects[profile]["text"][kernel]
            expect("TEXT", phase, index, item["bytes"], item["sha256"])
            observed.append(item["sha256"])
        return observed

    if art:
        before = texts(0)
        expect("JNI_CONTROLS", 197)
    phases, pids = [], []
    for phase in range(1 if art else 2):
        pid, = read("PROCESS", 2)
        require(pid > 0, "process id")
        pids.append(pid)
        times = []
        for stream, chunks in enumerate(answers):
            for index, counts in enumerate(chunks):
                expect("CHUNK", stream, index, *counts)
            for kernel in range(2):
                samples = []
                for r in range(24):
                    a, b, k, *ns = read("TIME", 10)
                    require((a, b, k) == (stream, kernel, r) and all(x > 0 for x in ns), "timing")
                    samples.append(ns)
                times.append(samples)
            if art:
                value = corpora[stream]["sha256"]
                expect("BYTES", stream, value, value)
        if not art:
            expect("CLOSED", phase)
        phases.append(times)
    if art:
        require(before == texts(1), "changed loaded functions")
        expect("JNI_DONE")
    require(next(lines, None) is None, "unexpected trailing output")
    return phases, pids


def observe(adb, device, features, inventory, work, answers, corpora, objects):
    transport = device["transport_id"]
    require(type(transport) is int and transport > 0, "pre-observed transport")
    prefix = [adb, "-t", str(transport)]

    def run(*args, timeout=12):
        return subprocess.check_output([*prefix, *args], timeout=timeout)

    def bind():
        raw = subprocess.check_output([adb, "devices", "-l"], timeout=12, text=True)
        online = [s.split() for s in raw.splitlines() if len(s.split()) >= 2 and s.split()[1] == "device"]
        require(len(online) == 1 and f"transport_id:{transport}" in online[0], "unique transport")
        boot = run("shell", "cat", "/proc/sys/kernel/random/boot_id").decode().strip()
        build_id = run("shell", "getprop", "ro.build.fingerprint").decode().strip()
        require(digest("\0".join((online[0][0], boot, build_id)).encode()) == device["binding_sha256"],
                "device binding changed")

    bind()
    features(run("features").decode())
    abi = run("shell", "getprop", "ro.product.cpu.abi").decode().strip()
    api = run("shell", "getprop", "ro.build.version.sdk").decode().strip()
    require(abi == "arm64-v8a" and api.isdigit() and int(api) >= 26, "ARM64 Android API 26+")
    require(run("shell", "getprop", "ro.kernel.qemu").strip() != b"1", "unexpected emulator")
    folder = "/data/local/tmp/hia-life-" + secrets.token_hex(12)

    def hashes():
        for name, (path, expected) in inventory.items():
            value = run("shell", "sha256sum", folder + "/" + name, timeout=25).split()[0].decode()
            require(value == expected == digest(path.read_bytes()), "changed " + name)

    pids, passes, commands = [], [], []
    run("shell", "mkdir", "-m", "700", folder)
    try:
        for name, (source, _) in inventory.items():
            target = folder + "/" + name
            run("push", str(source), target, timeout=75)
            run("shell", "chmod", "500" if name == "reopen" else "400", target)
        run("shell", "chmod", "500", folder)
        hashes()
        for index, art in enumerate((True, False, True)):
            launcher = (["dalvikvm64", "-Xcheck:jni", "-cp", folder + "/classes.dex", "HiaRun"]
                        if art else [folder + "/reopen"])
            args = [*prefix, "shell", "-T", *launcher, folder + "/libheptascan.so", folder + "/corpus.bin"]
            result = subprocess.run(args, timeout=110, capture_output=True)
            (work / f"run-{index}.stdout").write_bytes(result.stdout)
            (work / f"run-{index}.stderr").write_bytes(result.stderr)
            require(result.returncode == 0, f"run {index} exited {result.returncode}")
            phases, ids = parse(result.stdout, art, answers, corpora, objects)
            passes.extend(phases)
            pids.extend(ids)
            commands.append(dict(kind="art" if art else "direct", exit_status=0,
                                 stdout_sha256=digest(result.stdout), stderr_sha256=digest(result.stderr),
                                 stderr_bytes=len(result.stderr)))
            print("accepted", index, len(phases), "passes, stderr bytes", len(result.stderr), flush=True)
        hashes()
    finally:
        bind()
        run("shell", "chmod", "700", folder)
        for name in inventory:
            run("shell", "rm", "-f", folder + "/" + name)
        run("shell", "rmdir", folder)
        print("temporary device files and folder removed", flush=True)
    require(len(set(pids)) == 3 and pids[1] == pids[2], "distinct process and reload evidence")
    return dict(abi=abi, api=int(api), binding_stable=True, shell_v2=True, cleanup=True,
                file_hashes_before_after=True, process_pattern=[0, 1, 1, 2],
                runs=commands, samples_ns=dict(zip(STAGES, passes)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--tool-device-manifest", type=Path, required=True)
    parser.add_argument("--built", type=Path, required=True)
    parser.add_argument("--build-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root, work, built = args.source.resolve(), args.out.resolve(), args.built.resolve()
    require(not work.is_relative_to(root), "external output")
    work.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan import run as base
    from tools.qualify_hia_android_arm64_scalar import pinned_tools, require_shell_v2_feature
    require(base.HERE == root / "benchmarks/hia_source_scan", "snapshot driver")
    sources = build.sources()
    runner = digest(Path(__file__).read_bytes())
    manifest = json.loads(args.tool_device_manifest.read_bytes())
    tools = pinned_tools(manifest)
    files, tree = base.snapshot(root, ROOT)
    raw = (built / "build.json").read_bytes()
    require(digest(raw) == args.build_sha256, "build digest")
    receipt = json.loads(raw)
    require(receipt["sources"] == sources and receipt["commit"] == ROOT and receipt["tree"] == tree,
            "build input")
    for profile in PROFILES:
        _, _, info = build.a64.build(build.measure.program(root, profile), profile, "elf")
        require(receipt["objects"][profile] == info, "ELF object reproduction")
    inventory = {name: (built / name, receipt["binaries"][name]) for name in build.FILES}
    for path, expected in inventory.values():
        require(digest(path.read_bytes()) == expected, "caller binary")
    corpus = work / "corpus.bin"
    answers, corpora = payload(root, base, files, corpus)
    inventory["corpus.bin"] = (corpus, digest(corpus.read_bytes()))
    observed = observe(tools["adb"]["invocation_path"], manifest["device"], require_shell_v2_feature,
                       inventory, work, answers, corpora, receipt["objects"])
    require(base.snapshot(root, ROOT) == (files, tree), "source changed")
    require(build.sources() == sources and digest(Path(__file__).read_bytes()) == runner, "driver changed")
    require(pinned_tools(manifest) == tools, "tool changed")
    report = dict(schema="hepta.android.source-scan.lifecycle.v1", build=receipt, build_sha256=digest(raw),
                  arms=build.ARMS, runner_sha256=runner, adb_sha256=tools["adb"]["sha256"],
                  corpus_sha256=inventory["corpus.bin"][1], chunks=answers, streams=corpora,
                  observations=observed)
    (work / "results.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")
    print("validated two checked JNI processes and one direct two-load process")


if __name__ == "__main__":
    main()
