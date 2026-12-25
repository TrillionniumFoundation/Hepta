"""Show an optional v2 view. Always compare admitted Core bytes before output."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

WORD = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
FUNCTION = re.compile(r"fn \w+\(([^()]*)\) -> .* entry\((\w+)\)(?: return_loans\(.*\))?")
CONST = re.compile(r'  ([^=]+) = const\(\) \{"value":(-?[0-9]+|true|false|null)\}')
CALL = re.compile(r'  ([^=]+) = call\(([^()]*)\) \{"function":"(\w+)"\}')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def shorten(canonical):
    """Only transform recognized lines produced by the canonical v1 renderer."""
    lines = canonical.removesuffix("\n").split("\n")
    require(lines[0].startswith("hia-asm.v1 "), "expected normalized v1")
    lines[0] = "hia-asm.v2 " + lines[0].split(" ", 1)[1]
    target = None
    counts = Counter()
    for index, line in enumerate(lines):
        if m := FUNCTION.fullmatch(line):
            params, entry = m.groups()
            target = f"block {entry}({params})" if params else None
        elif line == target:
            lines[index] = f"block {entry}(*)"
            counts["entry"] += 1
        elif m := CONST.fullmatch(line):
            lines[index] = f"  {m[1]} = const {m[2]}"
            counts["constant"] += 1
        elif m := CALL.fullmatch(line):
            lines[index] = f"  {m[1]} = call {m[3]}({m[2]})"
            counts["call"] += 1
        elif line == "end":
            target = None
    return ("\n".join(lines) + "\n").encode("utf-8"), counts


def compact(source):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    original = assemble_program(source)
    canonical = render_assembly(original)
    short, counts = shorten(canonical)
    checked = assemble_program(short)
    require(original.canonical_bytes == checked.canonical_bytes, "v2 changed Core")
    require(len(short) <= len(canonical.encode()), "longer than normalized v1")
    return short, {"original": len(source), "canonical_v1": len(canonical.encode()),
                   "short_v2": len(short), "core": original.sha256,
                   "source_sha256": sha256(source).hexdigest(), "v2_sha256": sha256(short).hexdigest(),
                   "substitutions": dict(counts)}


def audit(root):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args])
    require(git("rev-parse", "HEAD").decode().strip() == WORD, "wrong census revision")
    require(not git("status", "--porcelain"), "census needs a clean checkout")
    rows = {}
    totals, changes = Counter(), Counter()
    for path in sorted(git("ls-files", "-z", "*.hepta").decode().strip("\0").split("\0")):
        source = (root / path).read_bytes()
        if source.lstrip().startswith((b"{", b"[")):
            continue
        _, row = compact(source)
        rows[path] = row
        totals.update({k: row[k] for k in ("original", "canonical_v1", "short_v2")})
        changes.update(row["substitutions"])
    require(len(rows) == 338, "unexpected assembly count")
    require(not git("status", "--porcelain"), "source drift")
    return {"hepta": WORD, "driver": sha256(Path(__file__).read_bytes()).hexdigest(),
            "files": len(rows), "strictly_shorter_than_canonical": sum(
                row["short_v2"] < row["canonical_v1"] for row in rows.values()),
            "totals": dict(totals), "substitutions": dict(changes), "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Hepta source checkout")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--census", action="store_true")
    group.add_argument("--view", type=Path, help="one .hepta assembly input, print v2 to stdout")
    args = parser.parse_args()
    sys.path.insert(0, str(args.root.resolve()))
    if args.census:
        print(json.dumps(audit(args.root.resolve()), indent=2, sort_keys=True))
    else:
        sys.stdout.buffer.write(compact(args.view.read_bytes())[0])
