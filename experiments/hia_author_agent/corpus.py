# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Pin the whole a3b05d1 .hepta tree. Recheck source versions, maps and comments offline."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import ctypes
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys
from time import monotonic_ns

BASE = "a3b05d17d91020620cb13b0b07c62a414d56752e"
TREE = "bb5b434cd1817d7d25714a6a6258b008261e67be"
LIST = "2e680f4aff2bfbe3bcc8be08c98d7744e2b524d19e035e640b4bc38778b3e3ed"
BRIDGE = "9a1f25d5aea3a03a706aad5a71545b3ca13cc48999c85903d833b2489070a673"
ORACLE = "fbd6bc42c3b777f6c796c73f2f912cf8b3ac599110b6bedb44fea4e32f13c841"
SOURCE = "3bd19827abb6f19aca866bb62698c934f7aee701c527b9b7b1d682702a86cd53"
IMAGE = "7bf10b26bb886f811ecf57d8475df1b5df8649dbb336da5cffc374d35d981524"
V1, V2 = "hia-asm.v1", "hia-asm.v2"
COUNTS = {V1: 478, V2: 49, "json": 56}
TRIPLE = struct.Struct("<3Q")
HERE = Path(__file__).resolve().parent


def need(ok, name):
    if not ok:
        raise ValueError(name)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, allow_nan=False,
                      ensure_ascii=False, separators=(",", ":")).encode()


def git(root, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", root, *args],
                                   env=dict(PATH=os.defpath, GIT_NO_LAZY_FETCH="1"), timeout=120)


NEW_REV = "7f2349d5231c8ee3e1aea0dea461ccb1aba461c9"
NEW_TREE = "f09d415ee69186681dc68998a26f8f9b3dc722c8"
NEW_LIST = "a6ea83650ec7157ccc3d1d37384f7a3e6968a5fcc65586302db746198c7bea11"
NEW_COUNTS = {V1: 478, V2: 57, "json": 56}
NEW_BYTES = 66935561


def inventory(root, expanded=False):
    if expanded:
        need(git(root, "write-tree").strip().decode()==NEW_TREE and
             not git(root, "diff", "--name-only") and not git(root, "ls-files", "--others"),
             "source tree and working files")
    else:
        need(git(root, "rev-parse", "HEAD").strip().decode() == BASE, "checkout commit")
        need(git(root, "rev-parse", "HEAD^{tree}").strip().decode() == TREE, "checkout tree")
        need(not git(root, "status", "--porcelain", "--untracked-files=no"), "tracked source changed")
    rows = git(root, "ls-tree", "-rzl", "--full-tree", NEW_TREE if expanded else "HEAD").split(b"\0")[:-1]
    entries = {}
    for row in rows:
        meta, path = row.split(b"\t", 1)
        if path.endswith(b".hepta"):
            mode, kind, oid, size = meta.split()
            need((mode, kind) == (b"100644", b"blob"), "unexpected file type")
            entries[path] = (oid, int(size))
    files = git(root, "ls-files", "-z", "--", "*.hepta").split(b"\0")[:-1]
    need(sorted(entries) == files and len(files) == sum((NEW_COUNTS if expanded else COUNTS).values()), "tracked path set")
    index = sha256()
    tasks = []
    for path in files:
        oid, size = entries[path]
        index.update(path+b"\0"+oid+b"\0"+str(size).encode()+b"\n")
        tasks.append((path.decode("utf-8"), oid.decode("ascii"), size))
    need(index.hexdigest() == (NEW_LIST if expanded else LIST) and
         sum(t[2] for t in tasks) == (NEW_BYTES if expanded else 66470999), "file inventory pin")
    return tasks


def read(task):
    name, oid, size = task
    path = ROOT / name
    need(path.is_file() and not path.is_symlink(), "missing source")
    raw = path.read_bytes()
    need(len(raw) == size and sha1(b"blob "+str(size).encode()+b"\0"+raw).hexdigest() == oid,
         "tracked content differs")
    return raw


def setup(root, g3):
    global ROOT, app, oracle, image, bridge
    ROOT = root
    path = HERE / "bridge.py"
    need(not path.is_symlink() and digest(path.read_bytes()) == BRIDGE, "bridge identity")
    bridge = runpy.run_path(str(path))
    app = bridge["Bridge"](root, g3)
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    reference = root / "experiments/hia_agent_audit/authoring.py"
    bridge["pinned"](reference, ORACLE)
    oracle = runpy.run_path(str(reference))["authoring"]
    raw = bridge["pinned"](HERE / "positions.hepta", SOURCE)
    obj = subprocess.run([g3 / "flat", "assemble"], input=raw,
                         capture_output=True, check=True, timeout=30, env={})
    need(not obj.stderr and digest(obj.stdout) == IMAGE and len(obj.stdout) == 4254,
         "position image identity")
    image = NativeHiaJsonImage(obj.stdout, IMAGE)


def positions(raw, triples, *, tail=b""):
    length = 8 + len(raw)
    packet = bytearray(length + TRIPLE.size*len(triples) + len(tail))
    struct.pack_into("<Q", packet, 0, len(raw))
    packet[8:length] = raw
    for point in triples:
        TRIPLE.pack_into(packet, length, *point)
        length += TRIPLE.size
    packet[length:] = tail
    content = (ctypes.c_char*len(packet)).from_buffer(packet)
    before = digest(packet)
    dst = ctypes.create_string_buffer(32)
    work = ctypes.create_string_buffer(32)
    count = image._checked_default_entry(content, len(packet), dst, len(dst), work, len(work))
    need(before == digest(packet) and dst.raw == work.raw == bytes(32), "unexpected buffer write")
    return count


def comment_spans(raw):
    # Detect comments with the checked v2 quote and escape rules. The native
    # range operation must return the exact original UTF-8, never a search hit.
    offset = 0
    for number, part in enumerate(raw.split(b"\n"), 1):
        line = part.removesuffix(b"\r").decode()
        prefix = app.asm._without_comment(line)
        if prefix != line:
            column = line.index("#", len(prefix))
            start = offset + len(line[:column].encode())
            end = offset + len(line.encode())
            view = app.span(raw, start, end)
            need((view["line"], view["column"], view["text"]) ==
                 (number, column+1, line[column:]), "comment readback")
            yield view
        offset += len(part)+1


def inspect(raw, version):
    from hepta.hia_source_map import _normalization_node_inventory, _normalization_parser_index
    core, mapping = app.asm.assemble_program_with_map(raw)
    need(app.asm.declared_assembly_header(raw) == version, "assembly header")
    # The exact admission owner checks completeness and path identity.
    # positions.hepta then checks both endpoints of every row in one scan.
    expected = _normalization_node_inventory(core.as_dict())
    parsed = _normalization_parser_index(raw, mapping, core.sha256, *expected, authoring=version == V2)
    need(len(parsed) == len(mapping["nodes"]), "parser map")
    points = []
    for row in mapping["nodes"]:
        points.append((row["byte_start"], row["line"], row["column"]))
        points.append((row["byte_end"], row["end_line"], row["end_column"]))
    comments = list(comment_spans(raw)) if version == V2 else []
    for view in comments:
        points.append((view["start_byte"], view["line"], view["column"]))
        points.append((view["end_byte"], view["end_line"], view["end_column"]))
    points.append((len(raw), raw.count(b"\n")+1, len(raw.rsplit(b"\n", 1)[-1].decode())+1))
    points.sort()
    need(positions(raw, points) == len(points), "native coordinate mismatch")
    return core, dict(parser_nodes=len(parsed), endpoints=len(points)-1, comments=len(comments),
                      comment_bytes=sum(v["end_byte"]-v["start_byte"] for v in comments),
                      spans_sha256=digest(wire([mapping, comments])))


def inverse(raw, rendered, version, target, core_sha):
    # Independent derivation from common Unicode prefix and suffix. Passing
    # these bytes to Bridge.restore forces fresh reconstruction with convert.
    old, new = raw.decode(), rendered.decode()
    first = len(os.path.commonprefix((old, new)))
    last = len(os.path.commonprefix((old[first:][::-1], new[first:][::-1])))
    return dict(schema="hepta.experimental.hia.inverse.v1", start_byte=len(new[:first].encode()),
                end_byte=len(new[:len(new)-last].encode()), replacement=old[first:len(old)-last],
                original_sha256=digest(raw), rendered_sha256=digest(rendered),
                original_version=version, rendered_version=target, core_sha256=core_sha)


def audit(task):
    from hepta.hia_program import verify_program
    name, oid, size = task
    raw = read(task)
    first = raw.lstrip()
    kind = "json" if first.startswith(b"{") else first.split(maxsplit=1)[0].decode("ascii")
    need(kind in COUNTS, "unexpected surface form")
    result = dict(path=name, kind=kind, bytes=size, source_sha256=digest(raw))
    stage = "admission"
    try:
        if kind == "json":
            checked = verify_program(raw)
            return dict(result, core_sha256=checked.sha256, core_schema=checked.as_dict()["schema"])
        core, before = inspect(raw, kind)
        identity = core.sha256
        result.update(core_sha256=identity, core_schema=core.as_dict()["schema"], original=before)
        stage = "reference"
        text, short, counts = oracle(core, app.asm)
        explicit, compact = text.encode(), short.encode()
        stage = "native_v2"
        need(app.native(b"V", explicit) == compact, "different v2 text")
        other, rendered = (V2, compact) if kind == V1 else (V1, explicit)
        stage = "target_positions"
        counterpart, after = inspect(rendered, other)
        need(core.canonical_bytes == counterpart.canonical_bytes, "different Core bytes")
        need(before["parser_nodes"] == after["parser_nodes"], "path count differs")
        stage = "restore"
        record = inverse(raw, rendered, kind, other, identity)
        recovered = app.restore(rendered, digest(raw), record)
        need(recovered["source"].encode() == raw and recovered["version"] == kind and
             recovered["core_sha256"] == identity, "different restored source")
        # The recovered bytes carry exactly the same original comments,
        # whitespace, line endings and parser offsets. Count them only here.
        return dict(result, target=after, v1_sha256=digest(explicit), v2_sha256=digest(compact),
                    v1_bytes=len(explicit), v2_bytes=len(compact), forms=dict(counts),
                    inverse_sha256=digest(wire(record)), restored_sha256=recovered["source_sha256"])
    except ValueError as error:
        return dict(result, failure=dict(stage=stage, code=getattr(error, "code", "E_AUDIT"),
                                         reason=str(error).splitlines()[0][:240]))


def controls():
    from hepta.hia_opcodes import opcode_catalog
    raw = "x\u4e2d\r\na\n".encode()
    good = [(0, 1, 1), (1, 1, 2), (4, 1, 3), (6, 2, 1), (8, 3, 1)]
    need(positions(raw, good) == 5, "UTF-8 positive control")
    invalid = [
        [(2, 1, 3), (8, 3, 1)],  # Mid-scalar
        [(7, 2, 2), (6, 2, 1), (8, 3, 1)],  # Reversed
        [(8, 3, 2)], [(8, 2, 1)], [(9, 3, 1)], [(0, 1, 1)], [],
    ]
    for rows in invalid:
        need(positions(raw, rows) == 0, "bad positions admitted")
    need(positions(raw, good, tail=b"x") == 0, "partial row accepted")
    matrix = {}
    for v in range(6, 10):
        schema = "hepta.hia.program.v" + str(v)
        example = opcode_catalog(schema)["authoring"]["example_assembly"].encode()
        left = app.convert(example, V2)
        right = app.convert(left["source"].encode(), V1)
        need(left["core_schema"] == right["core_schema"] == schema and
             left["core_sha256"] == right["core_sha256"] and right["source"].encode() == example,
             "implicit version change")
        for source, record in ((example, left), (left["source"].encode(), right)):
            restored = app.restore(record["source"].encode(), digest(source), record["inverse"])
            need(restored["source"].encode() == source, "catalog restore")
        downgrade = left["source"].replace(V2, V1, 1)
        unknown = left["source"].replace(V2, "hia-asm.v3", 1)
        newer = left["source"].replace(schema, "hepta.hia.program.v10", 1)
        refusals = []
        for invalid_source in (downgrade, unknown, newer):
            issue = app.asm.diagnose_assembly(invalid_source)
            need(not issue["accepted"], "unexpected language admission")
            refusals.append(issue["diagnostic"]["code"])
        matrix[schema] = dict(v1_to_v2=True, v2_to_v1=True, exact_restores=2,
                              core_sha256=left["core_sha256"], refusal_codes=refusals)
    quoted = b'  a:u8 = x() {"key":"#not a comment"} # retained\r\n'
    need([v["text"] for v in comment_spans(quoted)] == ["# retained"], "quoted comment marker")
    # This trusted derivative exercises CRLF and two comments even when
    # installed repository sources happen to contain no comments.
    decorated = ("# \u4e2d\u6587\n" + left["source"].replace("ret(answer)", "ret(answer) # return"))
    decorated = decorated.replace("\n", "\r\n").rstrip().encode()
    _, view = inspect(decorated, V2)
    moved = app.convert(decorated, V1)
    restored = app.restore(moved["source"].encode(), digest(decorated), moved["inverse"])
    need(view["comments"] == 2 and restored["source"].encode() == decorated, "decorated round trip")
    return dict(catalog=matrix, native_position_refusals=len(invalid)+1,
                synthetic_comments_recovered=2, quoted_hash_preserved=True)


def collate(results, progress):
    seen, success, schemas = Counter(), Counter(), {}
    totals = {k: Counter() for k in COUNTS}
    forms = Counter()
    failures = {}
    trace = sha256()
    ordered = sha256()
    for index, row in enumerate(results, 1):
        kind = row["kind"]
        seen[kind] += 1
        trace.update(wire(row)+b"\n")
        stats = totals[kind]
        stats["bytes"] += row["bytes"]
        if "failure" in row:
            failures[row["path"]] = row["failure"]
        else:
            success[kind] += 1
            schemas.setdefault(kind, Counter())[row["core_schema"]] += 1
            ordered.update(row["path"].encode()+b"\0"+bytes.fromhex(row["core_sha256"]))
            if kind in (V1, V2):
                ordered.update(bytes.fromhex(row["v1_sha256"])+bytes.fromhex(row["v2_sha256"]))
                need(row["restored_sha256"] == row["source_sha256"], "restored digest differs")
                forms.update(row["forms"])
                original, target = row["original"], row["target"]
                stats.update(restorations=1, restored_bytes=row["bytes"], v1_bytes=row["v1_bytes"],
                             v2_bytes=row["v2_bytes"], source_nodes=original["parser_nodes"],
                             target_nodes=target["parser_nodes"],
                             exact_endpoints=original["endpoints"]+target["endpoints"],
                             restored_comments=original["comments"], comment_bytes=original["comment_bytes"])
        if progress and (index == 1 or index % 10 == 0 or index == progress or "failure" in row):
            print("checked", index, "of", progress, "failures", len(failures), file=sys.stderr, flush=True)
    return dict(seen=seen, successful=success, core_schemas=schemas, totals=totals, authoring_forms=forms,
                failed=failures, trace_sha256=trace.hexdigest(), ordered_sha256=ordered.hexdigest())


def main():
    global NEW_REV, NEW_TREE, NEW_LIST, NEW_COUNTS, NEW_BYTES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("g3", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--probe", action="store_true", help="only the smallest specimen of each kind")
    parser.add_argument("--progress", action="store_true", help="counts on stderr")
    snapshots = parser.add_mutually_exclusive_group()
    snapshots.add_argument("--index-7f2349d", dest="expanded", action="store_true")
    snapshots.add_argument("--index-e26c470", dest="current", action="store_true")
    snapshots.add_argument("--index-586d7e1", dest="live", action="store_true")
    args = parser.parse_args()
    if args.current:
        args.expanded = True
        NEW_REV = "e26c470be7857d846cbe9c12ecc453e1ac1d868f"
        NEW_TREE = "8eac5fad1b666b1076e0fffc6f68eafde8945ca4"
        NEW_LIST = "fe8e29abcdcd97355572f89569738777a4c8982e7a1b37597d81cc1b2f23d916"
        NEW_COUNTS = {V1: 478, V2: 65, "json": 56}
        NEW_BYTES = 67056356
    if args.live:
        args.expanded = True
        NEW_REV = "586d7e1678220e7e73c0de4fb0be21a01cb29757"
        NEW_TREE = "23b69e6a46105c3ea88e4c7c2d635ca41656e84c"
        NEW_LIST = "5653ee8702e89ceb6c1cb6179af582cd704fde7c342719fe44aafa3542257ecc"
        NEW_COUNTS = {V1: 483, V2: 72, "json": 56}
        NEW_BYTES = 67322122
    counts = NEW_COUNTS if args.expanded else COUNTS
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "run Python -IB")
    root, g3 = args.root.resolve(), args.g3.resolve()
    start = monotonic_ns()
    complete = inventory(root,args.expanded)
    setup(root, g3)
    tests = controls()
    tasks = complete
    if args.probe:
        picked = {}
        for task in sorted(complete, key=lambda item: item[2]):
            data = read(task).lstrip()
            kind = "json" if data.startswith(b"{") else data.split(maxsplit=1)[0].decode("ascii")
            picked.setdefault(kind, task)
            if len(picked) == len(counts):
                break
        need(set(picked) == set(COUNTS), "probe groups")
        tasks = sorted(picked.values())
    progress = len(tasks) if args.progress else 0
    if args.jobs > 1:
        with ProcessPoolExecutor(max_workers=args.jobs, initializer=setup, initargs=(root, g3)) as pool:
            report = collate(pool.map(audit, tasks), progress)
    else:
        report = collate(map(audit, tasks), progress)
    need(complete == inventory(root,args.expanded), "changed checkout")
    expected = dict.fromkeys(counts, 1) if args.probe else counts
    passed = report["seen"] == report["successful"] == expected and not report["failed"]
    report.update(schema="hepta.experimental.hia.author-corpus.v1", base=NEW_REV if args.expanded else BASE,
                  tree=NEW_TREE if args.expanded else TREE,
                  inventory_sha256=NEW_LIST if args.expanded else LIST, bridge_sha256=BRIDGE, reference_sha256=ORACLE,
                  g3_sha256=bridge["G3"], author_image_sha256=bridge["IMAGE"],
                  position_source_sha256=SOURCE, position_image_sha256=IMAGE,
                  jobs=args.jobs, mode="probe" if args.probe else "tracked",
                  complete=passed and not args.probe, passed=passed, controls=tests,
                  wall_ns=monotonic_ns()-start)
    print(wire(report).decode())
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
