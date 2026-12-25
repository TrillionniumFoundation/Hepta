"""Check a copied HIA stdio compiler and standalone ET_EXEC generations.

Python only orchestrates the test. The initial stdio build needs an admitted
cold report, and the child processes run with empty PATH in a fresh directory.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
COMPILER = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def study(root, installation):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args])

    require(git("rev-parse", "HEAD").decode().strip() == PIN and
            not git("status", "--porcelain"), "wrong sources")
    build = json.loads((installation / "build.json").read_bytes())
    binary = (installation / "hia-native").read_bytes()
    require(build["status"] == "NATIVE_AGENT_STDIO_BUILT" and build["output_profile"] == "exec"
            and build["compiler_sha256"] == COMPILER and digest(binary) == build["executable"]["sha256"],
            "wrong build")
    sys.path.insert(0, str(root))
    sys.path.insert(1, str(Path(__file__).resolve().parent))
    from tools.hia_selfhost_names import profile_source
    from tools.qualify_hia_selfhost import mutate_compiler
    from tools.qualify_hia_selfhost_cli import echo_source, inspect_executable
    from short_view import compact

    original = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    echo = profile_source(echo_source(), "selfhost_exec")
    records = []
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)
        def place(name, data):
            info = inspect_executable(data)
            require(info["interpreter"] is None and info["dynamic_loader"] is False, "dynamic program")
            path = directory / name
            with path.open("xb") as outgoing:
                outgoing.write(data)
            path.chmod(0o500)
            require(path.read_bytes() == data, "copy drift")
            return path

        def invoke(path, payload, *args, reject=False):
            run = subprocess.run([str(path), *args], cwd=directory, env={"PATH": "", "LANG": "C"},
                                 input=payload, capture_output=True, timeout=20)
            if reject:
                require(run.returncode == 2 and not run.stdout, "source should be refused")
            else:
                require(run.returncode == 0 and not run.stderr, "child status " +
                        str(run.returncode) + " " + str(run.stderr[:160]))
            return run.stdout

        stdio = place("stdio", binary)
        caps = json.loads(invoke(stdio, b"", "capabilities"))
        require(caps["build_profile"] == 2 and "hia-asm.v2" in caps["assembly_inputs"], "profile")
        expected = invoke(stdio, echo, "assemble")
        for index, raw in enumerate((original, mutate_compiler(original))):
            source = profile_source(raw, "selfhost_exec")
            short, identity = compact(source)
            for version in (source, short):
                check = json.loads(invoke(stdio, version, "check-assembly"))
                require(check["status"] == "verified" and not check["machine_code_published"], "check")
            first = invoke(stdio, source, "assemble")
            require(first == invoke(stdio, short, "assemble"), "v2 frontend changed compiler")
            invoke(stdio, short.replace(b"hia-asm.v2 ", b"hia-asm.v0 ", 1), "assemble", reject=True)
            current, images = first, []
            for generation in range(3):
                compiler = place(f"compiler-{index}-{generation}", current)
                images.append(digest(current))
                if generation < 2:
                    current = invoke(compiler, source)
            require(images[1] == images[2] and (images[0] != images[1]) == bool(index), "fixed point")
            invoke(compiler, source.replace(b"hia-asm.v1 ", b"hia-asm.v0 ", 1), reject=True)
            program = invoke(compiler, echo)
            executable = place(f"echo-{index}", program)
            if index == 0:
                require(program == expected, "different compiler output on echo")
            for value in range(256):
                one = bytes([value])
                require(invoke(executable, one) == one, "echo byte mismatch")
            records.append({"modified": bool(index), "source": identity,
                            "images": images, "fixed_size": len(current),
                            "v1_identical_to_v2_entry": True, "bad_headers_refused": 2,
                            "echo_sha256": digest(program), "echo_runs": 256})
        require(records[0]["images"][-1] != records[1]["images"][-1], "fixed points must differ")
    require(not git("status", "--porcelain") and binary == (installation / "hia-native").read_bytes(),
            "source or compiler changed")
    return {"hepta": PIN, "compiler_sha256": COMPILER, "executable": build["executable"],
            "cold_sha256": build["cold_report_sha256"], "driver_sha256": digest(Path(__file__).read_bytes()),
            "agent_entry_inputs": ["v1", "v2"], "successor_input": "v1", "generations": records,
            "host_build_and_harness": True, "child_path": "", "production_activated": False}


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("installation", type=Path)
    args = cli.parse_args()
    print(json.dumps(study(args.root.resolve(), args.installation.resolve()), sort_keys=True))
