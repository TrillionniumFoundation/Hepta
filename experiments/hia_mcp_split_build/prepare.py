"""Materialize private MCP observers for the d458514 source and original physical owners."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


HEAD = "d458514b6da89bdd1bdbee4576d32af46f5fbaae"
TREE = "89467288f63c76737a90e4159d03f72b65ef97f3"
ORIGINAL = "f94386a753e5812a18f73afab68d749010ac271d"
ORIGINAL_TREE = "a7768d39cef0dbec630f9234afd56763db4b0ad9"
BUILDER = "93f6f52a462e635e7deb0fbc21cb5c2ad0c89fa7170a9451b33b0d2c38d2bcae"
READMIT = "bd3159240cb6a55ba7d6f7734716e750424a6521091fe62612effbdbcbdb3e60"
DISCOVERY = "3d9162e75fc17214749c5c6df6ebe20c6ad23e9d74c661aa9f0d5d10d5da8c24"
ADMISSION = "bc4ce2574a3ffd38cf70c7e7082f54b9a0e10ee50cd68443c7e3ebf2546f2d45"

# Only the role scheduling block changes. The original build program still
# performs package admission and checks all source owners and 35 packer calls.
TOKEN = """            jobs = {pool.submit(build_role, root, context, work, name, paths[name]): name
                    for name in sorted(paths, key=lambda k: -(root / k).stat().st_size)}"""
REPLACEMENT = """            prior = Path({prev!r})
            check(pin(prior / 'build.json') == {pin!r}, 'prior receipt digest')
            before = json.loads((prior / 'build.json').read_bytes())
            check(before['head']==args.expected_head and before['tree']==tree
                  and before['driver_sha256']=='93f6f52a462e635e7deb0fbc21cb5c2ad0c89fa7170a9451b33b0d2c38d2bcae'
                  and before['services_executed']==0 and before['status']=='HOLD', 'wrong predecessor')
            check(len(before['receipts'])=={complete} and len(before['failures'])=={remaining}
                  and set(before['receipts']) | set(before['failures']) == set(paths), 'role domain')
            for name, row in before['receipts'].items():
                stem = Path(name).stem
                receipt = prior / (stem + '.receipt.json')
                check(row == json.loads(receipt.read_bytes()), 'previous receipt file')
                image = prior / stem
                classic = prior / (stem + '-bridge')
                image_pin, c = identity(image, 'report.json', 'CURRENT_G3_WORD64_COMPLETE_CONSUMER_COMPILED_UNEXECUTED', 10)
                bridge_pin, b = identity(classic, 'bridge.json', 'CURRENT_G3_WORD64_HIA_BRIDGED_CONSUMER_UNEXECUTED', 25)
                check(paths[name] == row['source_sha256'] == c['source_sha256']
                      and row['consumer_report_sha256']==image_pin and row['bridge_report_sha256']==bridge_pin
                      and row['consumer_folder']==str(image) and row['bridge_folder']==str(classic)
                      and b['image_sha256']==pin(classic/'consumer.classic.bin'), 'prior role custody')
                rows[name] = row
                write(work / (stem + '.receipt.json'), row)
            folders = tuple(Path(x) for x in {folders!r})
            missing = sorted(before['failures'],key=lambda k: -(root/k).stat().st_size)
            jobs = {{pool.submit(build_role, root, context, folders[i%2], name, paths[name]):name
                     for i, name in enumerate(missing)}}"""


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read(path, expected):
    need(path.resolve(strict=True) == path and path.is_file(), "original absolute file required")
    raw = path.read_bytes()
    need(digest(raw) == expected, "file digest differs")
    return raw


def revise(body, pairs):
    for old, new in pairs:
        need(body.count(old.encode()) == 1, "unexpected observer shape")
        body = body.replace(old.encode(), new.encode())
    compile(body, "<private observer>", "exec")
    return body


def separated(folders):
    for i, path in enumerate(folders):
        need(path.is_absolute() and path.resolve() == path, "absolute canonical directory required")
        for other in folders[:i]:
            need(not (path.is_relative_to(other) or other.is_relative_to(path)), "directories overlap")


def source(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root, text=True).strip()
    need(git("rev-parse", "HEAD") == HEAD and git("rev-parse", "HEAD^{tree}") == TREE
         and not git("status", "--porcelain"), "clean d458514 source required")
    return root / "experiments/hia_mcp_native_rebuild"


def generate(root, previous, expected, volumes, fresh=True):
    prior = json.loads(read(previous / "build.json", expected))
    need(prior["status"] == "HOLD" and prior["services_executed"] == 0 and prior["driver_sha256"] == BUILDER
         and prior["head"] == HEAD and prior["tree"] == TREE, "wrong incomplete original")
    paths = set(json.loads((root / "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json").read_bytes())
                ["author_closure"]["roles"].values())
    good, missing = set(prior["receipts"]), set(prior["failures"])
    need(len(paths) == 62 and good and missing and not good.intersection(missing)
         and good | missing == paths, "incomplete or overlapping source domain")
    for p in volumes:
        info = p.stat()
        need(p.is_dir() and info.st_uid == os.getuid() and info.st_mode & 0o777 == 0o700
             and (not fresh or not any(p.iterdir())), "private empty working directory required")
    replacement = REPLACEMENT.format(prev=str(previous), pin=expected, folders=list(map(str, volumes)),
                                     complete=len(good), remaining=len(missing))
    base = source(root)
    script = revise(read(base / "build.py", BUILDER), [(TOKEN, replacement)])
    observer = revise(read(base / "readmit.py", READMIT),
                      [(ORIGINAL, HEAD), (ORIGINAL_TREE, TREE), (BUILDER, digest(script))])
    return {"split-builder.py": script, "current-readmit.py": observer}


def discovery(root, admission, expected, builder, builder_pin):
    base = source(root)
    read(builder, builder_pin)
    report = json.loads(read(admission, expected))
    prior = json.loads((root / "docs/evidence/hia-native-f94386a/package.json").read_bytes())
    need(report["source_commit"] == HEAD and report["source_tree"] == TREE
         and report["builder_sha256"] == builder_pin and report["families"] == prior["families"]
         and report["admission"]["all_62_complete_sources_admitted"] is True
         and (report["consumer_native_calls"], report["bridge_native_calls"],
              report["packaging_native_calls"]) == (620, 1550, 35), "re-admission differs")
    fields = ("roles", "source_sha256", "compiler_image_sha256", "classic_sha256", "classic_bytes")
    need(len(report["sources"]) == 62 and set(report["sources"]) == set(prior["sources"])
         and all(row[key] == prior["sources"][path][key] for path, row in report["sources"].items()
                 for key in fields), "source or output drift")
    return {"current-discovery.py": revise(read(base / "discovery.py", DISCOVERY), [(ADMISSION, expected)])}


def main():
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, "use python3 -IB")
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    modes = cli.add_subparsers(dest="stage", required=True)
    split = modes.add_parser("split")
    split.add_argument("--previous", type=Path, required=True)
    split.add_argument("--previous-sha256", required=True)
    split.add_argument("--volumes", nargs=2, type=Path, required=True)
    show = modes.add_parser("discovery")
    show.add_argument("--builder", type=Path, required=True)
    show.add_argument("--builder-sha256", required=True)
    show.add_argument("--admission", type=Path, required=True)
    show.add_argument("--admission-sha256", required=True)
    args = cli.parse_args()
    if args.stage == "split":
        separated([args.root, args.previous, *args.volumes, args.output])
        observers = generate(args.root, args.previous, args.previous_sha256, args.volumes)
    else:
        separated([args.root, args.admission.parent, args.output])
        observers = discovery(args.root, args.admission, args.admission_sha256, args.builder, args.builder_sha256)
    source(args.root)
    args.output.mkdir(mode=0o700)
    for name, data in observers.items():
        path = args.output / name
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(0o400)
        need(path.read_bytes() == data, "written observer changed")
        print(name, digest(data))


if __name__ == "__main__":
    main()
