"""Offline agent adapter. Describe the context or check bounded ASCII on stdin."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
    raise ValueError("run Python with -I -B and assertions enabled")
sys.path.insert(0, str(HERE))
import assemble as a


def describe():
    raw = (HERE/"choose.plan").read_bytes()
    source = (HERE.parent/"compact/choose_short.hepta").read_bytes()
    a.check(a.pin(source) == a.SOURCE, "wrong source")
    a.check(a.pin(raw) == "b162a39f2d3553736d7c1afc2fe65cb3f02c0377975124ee055ce2419688ecb5",
            "wrong example")
    return dict(status="context", schema=a.HEADER, core=a.CORE, source=source.decode(),
                source_sha256=a.SOURCE, checkout=a.PRIMARY, target="x86_64-linux-sysv",
                arguments=a.PARAM, result="rax", registers=sorted(a.REG), bits=64,
                operators=sorted(a.BINARY)+sorted(a.CMOV), mov_literals=[-1,0,1,2],
                maximum_operations_including_ret=64, maximum_bytes=4096,
                syntax="ASCII, one space, destination first, cmp left right, LF after ret",
                conditions="unsigned, cmp only, invalidated by add and sub",
                allowed_actions=["describe","check"], example=raw.decode(),
                canonical_example_sha256=a.pin(raw), native_execution=False)


def assess(root, raw):
    a.parse(raw, a.CORE)
    def clean():
        def git(*args):
            return subprocess.check_output(["git","--no-replace-objects","-C",root,*args],
                                           text=True, timeout=10).strip()
        a.check(git("rev-parse","HEAD") == a.PRIMARY and not git("status","--porcelain"),
                "administrator checkout mismatch")
    clean()
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    ctx = describe()
    program = assemble_program(ctx["source"].encode("ascii"))
    text, n = a.verify_candidate(raw, program)
    clean()
    reviewed = a.pin(raw) == ctx["canonical_example_sha256"]
    return dict(status="plan_equivalent", core=a.CORE, candidate_sha256=a.pin(raw),
                text_sha256=a.pin(text), text_bytes=len(text), instructions=n,
                is_example=reviewed, byte_review="separate", native_execution=False,
                install_authority=False, adoption_authority=False)


def main(argv):
    if argv == ["describe"]:
        return describe()
    a.check(len(argv) == 2 and argv[0] == "check", "usage: describe | check ADMIN_HEPTA_ROOT")
    # Root is set by the operator. The agent controls only the bounded stdin record.
    return assess(Path(argv[1]).resolve(), sys.stdin.buffer.read(4097))


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:]),sort_keys=True))
    except ValueError as exc:
        print(json.dumps(dict(status="refused",reason=str(exc)[:160],native_execution=False)))
        sys.exit(2)
