"""Shell ART + Bionic observer for one pre-authorized USB Android development target."""
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare import digest, HEAD, HERE, inputs, require, TREE

BINARIES = ("classes.dex", "libhiascalar.so", "reopen")
LAUNCHERS = ("dalvikvm64", "reopen", "app_process64")


def expected(workload, images):
    texts = [f"TEXT {i} {obj.text_bytes.hex()}" for i, obj in enumerate(images)]
    values = [case["expected"] for row in workload for case in row["cases"]]
    require(len(texts) == 11 and len(values) == 868, "frozen workload")
    return ("\n".join(texts + [f"CASE {i} {value:x}" for i, value in enumerate(values)] + texts) + "\n").encode()


def parse(raw, name, oracle):
    require(name in LAUNCHERS, "unknown launcher")
    direct = name == "reopen"
    tag = b"CLOSED " if direct else b"JNI "
    pids = []
    for _ in range(2 if direct else 1):
        require(raw.startswith(oracle), "all result values and loaded text before and after")
        raw = raw[len(oracle):]
        line, end, raw = raw.partition(b"\n")
        require(end and re.fullmatch(tag + rb"[1-9][0-9]{0,9}", line), "expected process terminator")
        pids.append(int(line[len(tag):]))
    require(not raw and len(set(pids)) == 1, "process continuity and no trailing output")
    return pids


def observe(tools, binary_dir, file_hashes, oracle, output):
    from tools.qualify_hia_android_arm64_scalar import pinned_tools, require_shell_v2_feature
    adb = pinned_tools(tools)["adb"]["invocation_path"]
    device = tools["device"]
    transport = device["transport_id"]
    require(type(transport) is int and transport > 0, "pre-observed USB transport")
    prefix = [adb, "-t", str(transport)]

    def run(*args):
        job = subprocess.run([*prefix, *args], stdin=subprocess.DEVNULL, timeout=15, capture_output=True)
        require(job.returncode == 0, f"device operation failed with {job.returncode}")
        return job.stdout

    def bind():
        raw = subprocess.check_output([adb, "devices", "-l"], text=True, timeout=10)
        rows = [line.split() for line in raw.splitlines() if len(line.split()) > 1 and line.split()[1] == "device"]
        require(len(rows) == 1 and f"transport_id:{transport}" in rows[0]
                and any(part.startswith("usb:") for part in rows[0]), "unique USB target")
        boot = run("shell", "cat", "/proc/sys/kernel/random/boot_id").decode().strip()
        fingerprint = run("shell", "getprop", "ro.build.fingerprint").decode().strip()
        require(digest("\0".join((rows[0][0], boot, fingerprint)).encode()) == device["binding_sha256"],
                "same device, boot and build as pre-observed target")

    bind()
    require_shell_v2_feature(run("features").decode())
    abi = run("shell", "getprop", "ro.product.cpu.abi").decode().strip()
    api = int(run("shell", "getprop", "ro.build.version.sdk").strip())
    require(abi == "arm64-v8a" and api >= 26 and run("shell", "getprop", "ro.kernel.qemu").strip() != b"1",
            "ordinary ARM64 Android target")
    folder = "/data/local/tmp/hia-scalar-" + secrets.token_hex(16)
    files = {n: folder + "/" + n for n in BINARIES}

    def hashes():
        for name, path in files.items():
            observed = run("shell", "sha256sum", path).decode().split()
            require(observed == [file_hashes[name], path]
                    and digest((binary_dir / name).read_bytes()) == file_hashes[name], "artifact identity")

    commands = {
        "dalvikvm64": ["dalvikvm64", "-Xcheck:jni", "-cp", files["classes.dex"], "HiaScalar"],
        "reopen": [files["reopen"]],
        "app_process64": ["env", "CLASSPATH=" + files["classes.dex"], "app_process64", "/system/bin", "HiaScalar"],
    }
    runs = []
    pids = []
    (output / "device-path.private").write_text(folder + "\n")
    run("shell", "mkdir", "-m", "700", folder)
    try:
        for name, path in files.items():
            run("push", str(binary_dir / name), path)
            run("shell", "chmod", "500" if name == "reopen" else "400", path)
        run("shell", "chmod", "500", folder)
        hashes()
        for name in LAUNCHERS:
            bind()
            args = [*prefix, "shell", "-T", *commands[name], files["libhiascalar.so"]]
            result = subprocess.run(args, stdin=subprocess.DEVNULL, timeout=35, capture_output=True)
            (output / (name + ".stdout")).write_bytes(result.stdout)
            (output / (name + ".stderr")).write_bytes(result.stderr)
            require(result.returncode == 0, f"{name} exit code {result.returncode}")
            ids = parse(result.stdout, name, oracle)
            pids.extend(ids)
            runs.append(dict(launcher=name, phases=len(ids), exit_status=result.returncode,
                             stdout_sha256=digest(result.stdout), stderr_sha256=digest(result.stderr),
                             stderr_bytes=len(result.stderr)))
            print(name, "verified", len(ids), flush=True)
        hashes()
    finally:
        bind()
        run("shell", "chmod", "700", folder)
        for path in files.values():
            run("shell", "rm", "-f", path)
        run("shell", "rmdir", folder)
        run("shell", "test", "!", "-e", folder)
        bind()
        print("CLEANUP_CONFIRMED", flush=True)
    require(len(set(pids)) == 3 and pids[1] == pids[2], "distinct ART processes and one reload process")
    require(pinned_tools(tools)["adb"]["invocation_path"] == adb, "same tools")
    return dict(abi=abi, api=api, shell_v2=True, binding_stable=True, files_stable=True, cleanup_confirmed=True,
                process_pattern=[0, 1, 1, 2], runs=runs)


def main(root, binary_dir, manifest, manifest_pin, tools_path, output):
    require(not output.is_relative_to(root) and not output.exists(), "fresh external output")
    output.mkdir(mode=0o700)
    workload, images = inputs(root)
    raw = manifest.read_bytes()
    require(digest(raw) == manifest_pin, "explicit reviewed input identity")
    file_hashes = json.loads(raw)
    require(set(file_hashes) == set(BINARIES), "frozen binary set")
    for name in BINARIES:
        require(digest((binary_dir / name).read_bytes()) == file_hashes[name], "reviewed binary identity")
    oracle = expected(workload, images)
    tools = json.loads(tools_path.read_bytes())
    observations = observe(tools, binary_dir, file_hashes, oracle, output)
    report = dict(schema="hepta.hia.scalar-android-runtime.v1", source_commit=HEAD, source_tree=TREE,
                  binary_sha256=file_hashes, oracle_sha256=digest(oracle), programs=11, cases_per_phase=868,
                  calls=3472, phases=4, jni_invocations_of_scalar_cases=1736,
                  loaded_text_matches_before_and_after=True, rx_private_ranges_observed=True,
                  app_installed=False, app_lifecycle_tested=False, global_performance_claim=False,
                  objects={row["name"]: digest(obj.object_bytes) for row, obj in zip(workload, images, strict=True)},
                  sources={p.name: digest(p.read_bytes()) for p in HERE.iterdir()
                           if p.suffix in (".py", ".c", ".sh", ".java")}, observations=observations)
    (output / "result.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    root, binaries, manifest, pin, tools_path, output = sys.argv[1:]
    main(Path(root).resolve(), Path(binaries).resolve(), Path(manifest).resolve(), pin,
         Path(tools_path).resolve(), Path(output).resolve())
