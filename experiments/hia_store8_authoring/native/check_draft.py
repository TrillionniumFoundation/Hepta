"""Check a store8 draft with the pinned native HIA expander, parser and verifier."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qualify_native as q


def check(seed, data, work):
    def issue(image, pin, raw):
        return q.n.call(work, image, pin, raw)
    expand, parse, admit = q.bootstrap(seed, issue, work)
    # Nothing is published until both implementations have approved the Core.
    try:
        expanded = issue(expand, q.EXPANDER, data)
    except ValueError:
        q.store8._expand(data)  # recover a more precise source diagnostic if available
        raise
    reference, canonical, audit = q.store8.check(data)
    q.need(expanded == reference, "native and reference expansions differ")
    wire = issue(parse, q.FRONT, expanded)
    q.need(issue(admit, q.ADMIT, wire) == b"", "unexpected Core admission output")
    core = q.assemble_program(canonical)
    q.need(q.n.compact(json.loads(wire)) == q.n.compact(core.as_dict()), "native and reference Core differ")
    audit.update(native_wire_sha256=q.digest(wire), expander_sha256=q.EXPANDER,
                 parser_sha256=q.FRONT, admission_sha256=q.ADMIT, executable_emitted=False)
    return dict(report=q.n.compact(audit)+b"\n", v2=expanded, v1=canonical)


def main():
    q.need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, "run with -I -B")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--emit", choices=("report", "v2", "v1"), default="report")
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read(1048577)
        q.need(len(data) <= 1048576, "source exceeds byte budget")
        with args.seed.open("rb") as f:
            seed = f.read(1048577)
        with tempfile.TemporaryDirectory() as work:
            result = check(seed, data, Path(work))
        sys.stdout.buffer.write(result[args.emit])
        return 0
    except (ValueError, OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
