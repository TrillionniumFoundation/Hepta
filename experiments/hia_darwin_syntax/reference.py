# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Create a closed reference trace using the original pinned Linux kit and limits."""
import importlib.util
import json
import lzma
from pathlib import Path
import platform
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from agent import Syntax, TARGETS, MAC, WIN, need, compact, parse, digest, pin, helper

IMAGES = {
    "frontend": "f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078",
    "wcheck": "2ae65ab66cea1f21f3256be362231fba8ee70684745fd9edc4e39e35b77948ae",
    "hia-cross": "0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60",
    "mobile-reg": "032c33e75a4003130545c1768367eb5874cfaa223446fc5d581435ccd2bc3e62",
    "limits.py": "f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26"
}
CHOICES = "c91a0ff9782f8827c1597dfc993947913b31ef41160bdb87e1b69c8b20d93b89"
REPORT = "e1ee4c66a9573089057c3d2e848833010e59bb57611bc57e30aaa696bbc3e87f"


class Reference(Syntax):
    def __init__(self, root):
        need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux host")
        for name, expected in IMAGES.items():
            pin(root, name, expected)
        self.root = root
        spec = importlib.util.spec_from_file_location("limits", root/"limits.py")
        limits = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(limits)
        self.limited = limits.limited
        self.mobile = helper(root)
        self.catalog = set(self.query("help")["opcodes"])
        need(len(self.catalog) == 54, "guide")
        self.trace = []

    def invoke(self, name, raw):
        proc = self.limited(self.root/name, raw, build=True, mib=128)
        need(proc.returncode == 0 and not proc.stderr and 0 < len(proc.stdout) <= 262144, name)
        return proc.stdout

    def record(self, name, **args):
        value = self.call(name, args)
        self.trace.append([name, args, value])
        return value

    def guide(self):
        for q in ("help", "demo", "targets", "find buffer.load", "near int.add.warp"):
            self.record("hia_lookup", query=q)
        for opcode in sorted(self.catalog):
            rule = self.record("hia_lookup", query="spec "+opcode)
            need(rule["result"]["name"] == opcode, "opcode")
        return self.trace[0][2]["result"]

    def fixed(self, root):
        names = []
        for group, count in [("flow", 4), ("buffer", 9), ("mutable", 11)]:
            source_dir = root / "experiments" / ("hia_portable_"+group)
            files = sorted(source_dir.glob("*.hepta"))
            need(len(files) == count, group)
            for path in files:
                source = path.read_text(encoding="utf-8")
                data = self.record("hia_core", source=source)
                need(not data["unknown_opcodes"], path.name)
                names.append((group, path.name, data["source_sha256"]))
                for mode in ([group, "rollback"] if group == "mutable" else [group]):
                    for target in TARGETS:
                        self.record("hia_emit", profile=mode, target=target, source=source)
        return digest(compact(names))

    def typed(self):
        for arity in range(1, 7):
            ins = ",".join(f"x{i}:u32" for i in range(1, arity+1))
            name = f"sum{arity}"
            body = ["  r1:u32 = const 0", "  r2:u32 = int.add.wrap(x1,r1)"]
            moves = ["mov r0 r1"]
            for i in range(2, arity+1):
                body.append(f"  r{i+1}:u32 = int.add.wrap(r{i},x{i})")
                moves.append(f"add r0 r{i}")
            v2 = "\n".join(["hia-asm.v2 hepta.hia.program.v9 args", f"exports({name})",
                            f"fn {name}({ins}) -> (u32) effects() entry(start)", "block start(*)",
                            *body, f"  ret(r{arity+1})", "end", ""])
            v1 = v2.replace(".v2 ", ".v1 ").replace("start(*)", f"start({ins})")
            v1 = v1.replace("const 0", 'const() {"value":0}')
            plan = "\n".join([f"HIAREG01 {arity} {name}", *moves, "ret", ""])
            first = self.record("hia_core", source=v1)
            second = self.record("hia_core", source=v2)
            need(first["raw_sha256"] == second["raw_sha256"], "v1/v2 Core")
            for target in TARGETS:
                a = self.record("hia_pair", target=target, source=v1, plan=plan)
                b = self.record("hia_pair", target=target, source=v2, plan=plan)
                for key in ("baseline", "candidate", "receipt_sha256"):
                    need(a[key] == b[key], ("v1/v2", key))

    def choice(self, live):
        spec = parse(pin(live, "choices.json", CHOICES).read_bytes())
        rows = parse(pin(live, "choices_report.json", REPORT).read_bytes())
        for target in TARGETS:
            row, = [r for r in rows if r["target"] == target]
            for i, plan in enumerate(spec["plans"]):
                result = self.record("hia_pair", target=target, source=spec["source"], plan=plan)
                alt = row["attempts"][i]
                need(result["baseline"]["sha256"] == row["baseline_sha256"] and
                     result["candidate"]["sha256"] == alt["candidate_sha256"] and
                     result["plan_sha256"] == alt["plan_sha256"], "pinned candidate")
                need(result["proof"] == result["selection"] == "none" and
                     not result["execution"], "no automatic approval")
        return spec


def main(root, kit, live, path):
    r = Reference(kit)
    guide = r.guide()
    src = guide["example"]
    demo = r.record("hia_core", source=src)
    need(demo["sorted_json_sha256"] == guide["example_core"], "demo Core")
    typo = src.replace("int.add.wrap", "int.add.warp")
    bad = r.record("hia_core", source=typo)
    need(bad["unknown_opcodes"][0]["near"] == ["int.add.wrap"], "suggestion")
    corpus = r.fixed(root)
    r.typed()
    choices = r.choice(live)
    source, plan = choices["source"], choices["plans"][1]
    failures = [
        ["hia_lookup", dict(query="spec int.add.warp")],
        ["hia_lookup", dict(query="spec")],
        ["hia_lookup", dict(query="spec int.add.wrap\n")],
        ["hia_lookup", dict(query="help", path=".")],
        ["hia_core", dict(source="")],
        ["hia_core", dict(source="hia-asm.v2\n")],
        ["hia_core", dict(source="x"*65537)],
        ["hia_emit", dict(source=src, profile="flow")],
        ["hia_emit", dict(source=src, target=MAC, profile="unknown")],
        ["hia_emit", dict(source=src, target="arm64-apple-ios16.0-simulator", profile="flow")],
        ["hia_pair", dict(source=source, target=WIN, plan=plan.replace("01 2", "01 1"))],
        ["hia_pair", dict(source=source, target=MAC, plan=plan[:-1])],
        ["hia_pair", dict(source=source, target=MAC, plan=plan.replace("r2", "r9"))],
        ["hia_pair", dict(source=source.replace("add.wrap", "add.warp"), target=MAC, plan=plan)],
        ["hia_pair", dict(source=source, target=MAC, plan=plan, execute=True)]
    ]
    for name, args in failures:
        try:
            r.call(name, args)
        except ValueError:
            r.trace.append([name, args, None])
        else:
            raise AssertionError(name)
    payload = compact(dict(corpus=corpus, linux=IMAGES, trace=r.trace))
    print(len(r.trace), len(payload), digest(payload))
    from wire import replay
    book = parse(pin(kit, "book.json",
                     "625d218810ba852fd3f85c40a84252253ca7c5dbbe574333f1004452fe92eaf3").read_bytes())
    plans = [c["plan"] for c in book["cases"]]
    need(len(plans) == 33, "book")
    actual = replay(r, r.trace, plans, TARGETS[0])
    wire = compact(dict(plans=plans, expected=actual))
    print(len(wire), digest(wire), actual)
    with path.with_suffix(".wire.xz").open("xb") as out:
        out.write(lzma.compress(wire))
    with path.open("xb") as out:
        out.write(lzma.compress(payload))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
