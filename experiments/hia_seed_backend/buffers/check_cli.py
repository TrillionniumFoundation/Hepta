"""Independent comparison using the separately qualified stdin compiler."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys


def check(test):
    if not test:
        raise ValueError("independent standalone compilation or process evidence failed")


def main():
    parser = argparse.ArgumentParser()
    for name in ("root", "compiler", "source", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    src = args.source.read_bytes()
    check(sha256(src).hexdigest() == "03509aadbe4c3599f3ec2b5206b9b255648735fe3bd82df74da1b1c352a4b7e3")
    check(sha256(args.compiler.read_bytes()).hexdigest() == "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60")
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    from tools.qualify_hia_selfhost_cli import execute, inspect_executable

    info = inspect_executable(args.compiler.read_bytes())
    out = args.output.resolve()
    out.mkdir(mode=0o700)
    result = {"schema": "hia.stdin-compiler-comparison.v1", "compiler": info, "observations": []}
    for name, data, expected in (("select", src, 0),
        ("malformed", src.replace(b"select(v6,v7,v8)", b"select(v7,v7,v8)"), 2)):
        receipt, raw = execute(out, name, args.compiler, data, empty_path=True)
        check(receipt["cleanup"]["observed_echild"] and receipt["cleanup"]["complete"]
              and receipt["returncode"] == expected and receipt["stderr_hex"] == ""
              and receipt["status"] == ("QUALIFICATION_FAILED" if expected else "OWNED_PROCESS_COMPLETED")
              and bool(raw) == (expected == 0))
        result["observations"].append({"case": name, "input_sha256": sha256(data).hexdigest(),
                                       "exit_code": expected, "output_bytes": len(raw),
                                       "output_sha256": sha256(raw).hexdigest(),
                                       "owner_sha256": sha256((out / name / "owner.json").read_bytes()).hexdigest()})
    with (out / "summary.json").open("x") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
