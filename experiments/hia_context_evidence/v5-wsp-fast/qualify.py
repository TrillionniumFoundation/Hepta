"""Emit and certify only the four source/plan pairs shipped here. No target loading."""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from shared import old  # noqa:E402
from leaf import need, Reject, qualify  # noqa:E402

HEPTA = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"


def check_listing(obj, text, report):
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        (Path(d) / "leaf.o").write_bytes(obj)
        dis = subprocess.check_output(
            ["objdump", "-dw", "-Mintel", "-j", ".text", "leaf.o"],
            cwd=d,
            env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
        ).decode()
    listing = []
    for row in dis.splitlines():
        m = re.fullmatch(r"\s*([a-f0-9]+):\t([a-f0-9 ]+)\t(.+)", row)
        if m:
            p = int(m[1], 16)
            b = bytes.fromhex(m[2])
            need(
                text[p : p + len(b)] == b
                and not re.search(r"\b(?:bad|call|push|pop|jmp)\b|\[", m[3]),
                "disassembly",
            )
            listing.append([p, p + len(b), " ".join(m[3].split())])
    need(
        [v[:2] for v in listing] == [v[:2] for v in report["decoded"]["sites"]],
        "objdump boundaries",
    )
    for (_, _, asm), (_, _, op) in zip(listing, report["decoded"]["sites"]):
        expected = (
            "mov"
            if op == "mov32"
            else "movabs"
            if op == "mov64"
            else op.replace(".", "")
        )
        need(asm.removeprefix("rex ").split()[0] == expected, "objdump opcode")
    return listing


def main():
    need(
        __debug__
        and sys.flags.isolated
        and sys.flags.no_site
        and sys.dont_write_bytecode,
        "-I -S -B",
    )
    need(
        len(sys.argv) in (4, 5) and sys.argv[4:] in ([], ["--emit"]),
        "Z3DIR CVC5DIR HEPTA [--emit]",
    )
    need(
        not any(k.startswith(("HIA_", "HEPTA_")) and v for k, v in os.environ.items()),
        "selectors",
    )
    root = Path(sys.argv[3]).resolve()
    sys.pycache_prefix = os.devnull

    def check():
        def git(*args):
            return subprocess.check_output(
                ["git", "-C", str(root), *args],
                env={
                    "PATH": "/usr/bin:/bin",
                    "LC_ALL": "C",
                    "GIT_NO_LAZY_FETCH": "1",
                    "GIT_OPTIONAL_LOCKS": "0",
                    "GIT_ALLOW_PROTOCOL": "",
                    "GIT_NO_REPLACE_OBJECTS": "1",
                },
            )

        need(
            git("rev-parse", "HEAD").decode().strip() == HEPTA
            and not git("status", "--porcelain", "--untracked-files=all"),
            "checkout",
        )

    check()
    sys.path.insert(0, str(root))
    import recertify as previous
    from checked import machine, query, z, cvc5, object_code

    rows = old.unpack()
    reports = {}
    objects = {}
    logs = {}
    for name in [*old.RULES, "merge_bits"]:
        source = (
            rows[name]["assembly"].encode()
            if name in rows
            else (HERE / "plans/holdout.hepta").read_bytes()
        )
        plan = (HERE / f"plans/{name}.plan").read_bytes()
        obj, report = qualify(source, plan)
        text = object_code(obj, name, report["alignment"])
        report["objdump"] = check_listing(obj, text, report)
        if name in rows:
            need(
                report["core_sha256"] == old.OLD[name]["outputs"]["baseline"]["core"],
                "WSP Core",
            )
            (fn,) = rows[name]["core"]["functions"]
            args = [z.BitVec(f"arg_{i}", 64) for i in range(len(fn["params"]))]
            result, _ = machine(text, args)
            rule = previous.spec(name, args)
            report["rule"] = query(result != rule, "unsat")
            report["zero"] = query(result == 0, "sat")
            report["nonzero"] = query(result != 0, "sat")
            records = rows[name]["workload"]["cases"]
            for r in records:
                value = z.simplify(
                    z.substitute(
                        result,
                        *zip(args, map(previous.bv, r["arguments"]), strict=True),
                    )
                )
                need([value.as_long()] == r["expected"]["values"], "official case")
            report["evaluated"] = len(records)
        reports[name] = report
        objects[name] = obj

    def reject(label, expected, fn):
        try:
            fn()
        except Reject as e:
            need(str(e) == expected, "different rejection " + label + " " + str(e))
            logs[label] = str(e)
        else:
            raise ValueError("accepted " + label)

    c = "wsp_clock_select"
    src = rows[c]["assembly"].encode()
    base = (HERE / f"plans/{c}.plan").read_bytes()
    for label, a, b, expected in [
        ("binding", b"core 8", b"core 9", "binding"),
        ("wrong_abi", b"sysv-amd64", b"other-abi", "binding"),
        ("bad_order", b"parent_word rdi", b"parent_word rax", "binding"),
        ("callee_saved", b"mov rax", b"mov rbx", "destination"),
        ("stack", b"mov rax", b"mov rsp", "destination"),
        ("memory", b"mov rax rdi", b"mov rax [rdi]", "source"),
        ("branch", b"mov rax rdi", b"jmp rax rsi", "unknown instruction"),
        ("raw", b"mov rax rdi", b"bytes rax 192", "unknown instruction"),
        (
            "unbound",
            b"mov rax rdi",
            b"mov rax r11",
            "uninitialized or forbidden register",
        ),
        ("flags", b"cmp rdx rcx", b"mov rdx rdx", "undefined flags"),
        ("constant", b"@last_tick", b"@other", "Core constant"),
        ("alignment", b"align 32", b"align 8", "alignment"),
        ("miscompare", b"@last_tick", b"7", "not proven"),
        ("wrong_condition", b"cmov.e", b"cmov.ne", "not proven"),
        ("omitted_return", b"ret\n", b"mov rax rdi\n", "terminal ret"),
        ("trailing", b"ret\n", b"ret\nret\n", "operand count"),
    ]:
        need(a in base, "mutation")
        reject(label, expected, lambda: qualify(src, base.replace(a, b)))
    extra = (HERE / "plans/holdout.hepta").read_bytes()
    reject(
        "non_scalar",
        "scalar u64 ABI",
        lambda: qualify(extra.replace(b"u64", b"u32"), base),
    )
    reject(
        "outside_ops",
        "Core vocabulary",
        lambda: qualify(extra.replace(b"bit.and", b"bit.xor"), base),
    )
    code = object_code(objects[c], c, 32)
    params = [z.BitVec(f"arg_{i}", 64) for i in range(4)]
    for label, blob, why in [
        ("lost_ret", code[:-1], "missing return"),
        ("extra_ret", code + code[-1:], "early return"),
        (
            "corrupt_mode",
            code[:2] + bytes([code[2] & 63]) + code[3:],
            "memory addressing",
        ),
    ]:
        reject(label, why, lambda: machine(blob, params))
    check()
    for name, obj in objects.items():
        path = HERE / f"objects/{name}.o"
        if len(sys.argv) == 5:
            with path.open("xb") as f:
                f.write(obj)
        else:
            need(path.read_bytes() == obj, "object replay")
    print(
        old.dump(
            {
                "hepta": HEPTA,
                "solvers": [z.get_version_string(), cvc5.__version__],
                "objects": reports,
                "rejections": logs,
                "target_execution": False,
            }
        ),
        end="",
    )


if __name__ == "__main__":
    main()
