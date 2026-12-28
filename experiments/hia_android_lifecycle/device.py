"""Run one unique, signed, test-only package on the pre-bound Android development device."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import zipfile


def require(value, msg):
    if not value:
        raise ValueError(msg)


def pin(data):
    return sha256(data).hexdigest()


def probe(args):
    sys.path.insert(0, str(args.root.resolve()))
    from tools.qualify_hia_android_arm64_scalar import pinned_tools, require_shell_v2_feature
    doc = json.loads(args.tools.read_bytes())
    tools = pinned_tools(doc)
    adb = tools["adb"]["invocation_path"]
    device = doc["device"]
    transport = device["transport_id"]
    require(type(transport) is int and transport > 0, "missing transport")
    apk = args.apk.resolve(strict=True)
    require(pin(apk.read_bytes()) == args.digest, "unverified APK")
    package = (apk.parent / "package").read_text().strip()
    require(re.fullmatch(r"org\.hepta\.qualification\.run[0-9a-f]{20}", package), "package ID")
    with zipfile.ZipFile(apk) as z:
        manifest = z.read("AndroidManifest.xml")
        require(package.encode("utf-16le") in manifest or package.encode() in manifest, "package mismatch")
        require("uses-permission".encode("utf-16le") not in manifest and b"uses-permission" not in manifest,
                "unexpected permissions")
        members = {name: pin(z.read(name)) for name in ("classes.dex", "lib/arm64-v8a/libhia_probe.so")}
    record = {"apk_sha256": args.digest, "members": members, "adb_sha256": tools["adb"]["sha256"],
              "api": 36, "abi": "arm64-v8a", "rounds": [], "status": "HOLD",
              "package_removed": False, "temporary_files_removed": False}

    def call(*command, timeout=25):
        result = subprocess.run([adb, "-t", str(transport), *command], timeout=timeout,
                                capture_output=True, text=True)
        if result.returncode != 0:
            raise ValueError("device command failed " + str(command[:2]) + " " +
                             (result.stderr + result.stdout).replace(package, "TEST")[:230])
        return result.stdout.strip()

    def shell(*command, timeout=25):
        return call("shell", *command, timeout=timeout)

    def bind():
        lines = subprocess.check_output([adb, "devices", "-l"], timeout=15, text=True)
        rows = [x.split() for x in lines.splitlines() if len(x.split()) > 1 and x.split()[1] == "device"]
        require(len(rows) == 1 and "transport_id:" + str(transport) in rows[0], "transport drift")
        identity = "\0".join([rows[0][0], shell("cat", "/proc/sys/kernel/random/boot_id"),
                              shell("getprop", "ro.build.fingerprint")])
        require(pin(identity.encode()) == device["binding_sha256"], "device binding drift")

    bind()
    require_shell_v2_feature(call("features"))
    require(shell("getprop", "ro.product.cpu.abi") == record["abi"]
            and shell("getprop", "ro.build.version.sdk") == "36"
            and shell("getprop", "ro.kernel.qemu") != "1", "Android hardware profile")
    user = shell("am", "get-current-user")
    require(user.isdigit(), "current Android user")
    require("-R: disallow replacement of existing application" in shell("pm", "help"), "install mode")
    folder = "/data/local/tmp/hia-test-" + secrets.token_hex(12)
    path = folder + "/trial.apk"

    def present():
        return ("package:" + package) in shell("pm", "list", "packages", "--user", user, package).splitlines()

    require(not present(), "application already exists")
    args.output.mkdir(mode=0o700)
    installed = made = False
    try:
        shell("mkdir", "-m", "700", folder)
        made = True
        call("push", str(apk), path)
        require(shell("sha256sum", path).split()[0] == args.digest, "device APK drift")
        bind()
        require(user == shell("am", "get-current-user") and not present(), "user or package changed")
        msg = shell("pm", "install", "-R", "-t", "--user", user, path, timeout=90)
        require(msg == "Success", "test-only install refused " + msg[:100])
        installed = True
        require(present(), "installation readback")
        print("Private test package installed", flush=True)
        for trial in (1, 2):
            bind()
            shell("am", "force-stop", "--user", user, package)
            output = shell("am", "instrument", "--user", user, "-w", "-r", "-e", "trial",
                           str(trial), package + "/org.hepta.qualification.Probe", timeout=75)
            (args.output / ("trial-" + str(trial) + ".txt")).write_text(output + "\n")
            result = output.splitlines()
            require("INSTRUMENTATION_RESULT: verified=round-%d-checks-936" % trial in result
                    and result[-1] == "INSTRUMENTATION_CODE: -1", "instrumentation " +
                    " ".join(r for r in result if r.startswith(("INSTRUMENTATION_CODE:",
                         "INSTRUMENTATION_RESULT: reason=")))[:180])
            record["rounds"].append({"trial": trial, "checks": 936, "result_sha256": pin((output + "\n").encode())})
            print("Activity, service, process state and 936 checks passed", trial, flush=True)
    finally:
        try:
            if installed:
                bind()
                msg = shell("pm", "uninstall", "--user", user, package, timeout=55)
                require(msg == "Success" and not present(), "test package cleanup")
                record["package_removed"] = True
        finally:
            if made:
                bind()
                shell("rm", "-f", path)
                shell("rmdir", folder)
                record["temporary_files_removed"] = True
            if len(record["rounds"]) == 2 and record["package_removed"] and record["temporary_files_removed"]:
                record["status"] = "PASS"
            (args.output / "receipt.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
            print("cleanup", record["package_removed"], record["temporary_files_removed"], flush=True)
    require(record["status"] == "PASS", "incomplete run")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "tools", "apk", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--digest", required=True)
    probe(parser.parse_args())
