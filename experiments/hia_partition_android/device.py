"""Run only a freshly identified, no-permission test package on the bound device."""
import argparse
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import SOURCES, need, sha, verify_apk


def parse(raw, trial, build):
    lines = raw.strip().splitlines()
    need(len(lines) == 2 and lines[1] == "INSTRUMENTATION_CODE: -1", "instrumentation status")
    prefix = f"INSTRUMENTATION_RESULT: verified={trial} 62 200888 42060 "
    need(lines[0].startswith(prefix), "complete app workload")
    output, text, initial, repeat = lines[0][len(prefix):].split()
    need(output == build["members"]["assets/answers.bin"] and text == build["text_sha256"] and
         all(x.isdigit() and 0 < int(x) < 75000000000 for x in (initial, repeat)), "returned digests and times")
    return dict(trial=trial, initial_ns=int(initial), warm_ns=int(repeat), output_sha256=output,
                loaded_text_sha256=text, result_sha256=sha(raw.encode()))


def validate(apk, folder, metadata, expected):
    need(sha(metadata) == expected, "pinned build metadata")
    build = json.loads(metadata)
    package, actual = verify_apk(apk, folder)
    need(all(build[k] == v for k, v in actual.items()) and
         build["sources"] == {name: sha((HERE / name).read_bytes()) for name in SOURCES} and
         build["signature_schemes"] == [2, 3] and build["requested_permissions"] == [] and
         build["signing_key_removed"] is True, "verified build and sources")
    return package, build


def run(args):
    sys.path.insert(0, str(args.root.resolve()))
    from tools.qualify_hia_android_arm64_scalar import pinned_tools, require_shell_v2_feature
    raw = args.tools.read_bytes()
    manifest = json.loads(raw)
    tools = pinned_tools(manifest)
    adb = tools["adb"]["invocation_path"]
    device = manifest["device"]
    t = device["transport_id"]
    need(type(t) is int and t > 0, "selected ADB transport")
    package, build = validate(args.apk.read_bytes(), args.inputs, args.build.read_bytes(), args.digest)
    need(re.fullmatch(r"org\.hepta\.partition\.run[0-9a-f]{20}", package), "unique package name")
    folder = "/data/local/tmp/hia-partition-" + secrets.token_hex(12)
    staged = folder + "/trial.apk"
    prefix = [adb, "-t", str(t)]
    record = dict(schema="hepta.hia.partition.android.v1", apk_sha256=build["apk_sha256"],
                  package_sha256=build["package_sha256"], build_sha256=args.digest,
                  adb_sha256=tools["adb"]["sha256"], driver_sha256=sha(Path(__file__).read_bytes()),
                  abi="arm64-v8a", status="HOLD", runs=[], installation_checked=False,
                  package_removed=False, staging_removed=False)

    def call(*params, timeout=20):
        completed = subprocess.run([*prefix, *params], timeout=timeout, capture_output=True, text=True)
        need(completed.returncode == 0, "ADB " + params[0] + " exit " + str(completed.returncode))
        return completed.stdout.strip()

    def shell(*params, timeout=20):
        return call("shell", *params, timeout=timeout)

    def bind():
        lines = subprocess.check_output([adb, "devices", "-l"], text=True, timeout=10).splitlines()
        rows = [r.split() for r in lines if len(r.split()) >= 2 and r.split()[1] == "device"]
        need(len(rows) == 1 and f"transport_id:{t}" in rows[0], "ordinary unique device")
        identity = "\0".join((rows[0][0], shell("cat", "/proc/sys/kernel/random/boot_id"),
                              shell("getprop", "ro.build.fingerprint")))
        need(sha(identity.encode()) == device["binding_sha256"], "same device boot and build")

    bind()
    require_shell_v2_feature(call("features"))
    record["api"] = int(shell("getprop", "ro.build.version.sdk"))
    need(shell("getprop", "ro.product.cpu.abi") == record["abi"] and record["api"] >= 26 and
         shell("getprop", "ro.kernel.qemu") != "1", "physical Android arm64")
    user = shell("am", "get-current-user")
    need(user.isdigit() and "-R: disallow replacement of existing application" in shell("pm", "help"),
         "current user and no replacement")

    def present():
        lines = shell("pm", "list", "packages", "--user", user, package).splitlines()
        return "package:"+package in lines

    def installed_bytes():
        entry, = shell("pm", "path", "--user", user, package).splitlines()
        need(entry.startswith("package:/data/app/") and entry.endswith("/base.apk") and
             package in entry and re.fullmatch(r"package:[A-Za-z0-9._~+/=-]+", entry), "one private test APK")
        return shell("sha256sum", entry[len("package:"):]).split()[0]

    need(not present(), "existing application")
    args.output.mkdir(mode=0o700)
    made = attempted = installed = False
    try:
        shell("mkdir", "-m", "700", folder)
        made = True
        call("push", str(args.apk.resolve()), staged, timeout=45)
        need(shell("sha256sum", staged).split()[0] == build["apk_sha256"], "staged package")
        bind()
        need(user == shell("am", "get-current-user") and not present(), "user or package changed")
        attempted = True
        message = shell("pm", "install", "-R", "-t", "--user", user, staged, timeout=90)
        need(message == "Success", "test-only install refused")
        installed = True
        need(present() and installed_bytes() == build["apk_sha256"], "exact installed APK")
        record["installation_checked"] = True
        print("new no-permission application verified", flush=True)
        for trial in (1, 2):
            bind()
            need(user == shell("am", "get-current-user") and installed_bytes() == build["apk_sha256"],
                 "user and package unchanged")
            if trial == 2:
                shell("am", "force-stop", "--user", user, package)
            start = time.monotonic_ns()
            output = shell("am", "instrument", "--user", user, "-w", "-r", "-e", "trial", str(trial),
                           "-e", "code", build["text_sha256"], "-e", "answers", build["members"]["assets/answers.bin"],
                           package+"/org.hepta.partition.Check", timeout=75)+"\n"
            wall = time.monotonic_ns() - start
            (args.output / f"trial-{trial}.txt").write_text(output)
            row = parse(output, trial, build)
            row["instrumentation_wall_ns"] = wall
            record["runs"].append(row)
            print("verified initial and warm calls, activity, service", trial, flush=True)
    finally:
        try:
            if attempted:
                bind()
                if present():
                    if not installed or record["installation_checked"]:
                        need(installed_bytes() == build["apk_sha256"], "only remove this test package")
                    need(shell("pm", "uninstall", "--user", user, package, timeout=55) == "Success",
                         "test package uninstall")
                need(not present(), "post-uninstall readback")
                record["package_removed"] = True
        finally:
            if made:
                bind()
                shell("rm", "-f", staged)
                shell("rmdir", folder)
                record["staging_removed"] = True
            if (len(record["runs"]) == 2 and record["installation_checked"] and record["package_removed"] and
                    record["staging_removed"] and args.tools.read_bytes() == raw and pinned_tools(manifest) == tools):
                record["status"] = "PASS"
            payload = (json.dumps(record, sort_keys=True, indent=2)+"\n").encode()
            (args.output / "receipt.json").write_bytes(payload)
            print("cleanup", record["package_removed"], record["staging_removed"], sha(payload), flush=True)
    need(record["status"] == "PASS", "incomplete run")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "tools", "apk", "inputs", "build", "output"):
        parser.add_argument("--"+key, type=Path, required=True)
    parser.add_argument("--digest", required=True)
    run(parser.parse_args())
