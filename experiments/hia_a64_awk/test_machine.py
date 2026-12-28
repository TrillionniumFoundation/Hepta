"""Local arithmetic, memory, lowering and exact HIA output tests. Never launch the produced ELF."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_awk as r
from run_awk import pin, need

B = 1 << 32
U = 1 << 64


def pairs(v):
    return f"{v%B},{v//B}"


def check(v):
    return f"if (lo!={v%B} || hi!={v//B}) stop()"


def vectors():
    numbers = (0, 1, 2, (1 << 16)-1, B-1, B, B+1, 1 << 63, U-1, 0xabc93cdfdc653f73)
    rows = ["function F0() {"]
    n = 0
    for a in numbers:
        for b in numbers:
            rows.extend([f"product({pairs(a)},{pairs(b)})", check(a*b%U),
                         f"if (both({a%B},{b%B})!={(a&b)%B}) stop()"])
            n += 2
        for amount in (0, 1, 7, 8, 16, 31, 32, 33, 56, 63):
            rows.extend([f"left64({pairs(a)},{amount},0)", check((a << amount)%U),
                         f"right64({pairs(a)},{amount},0)", check(a >> amount)])
            n += 2
        for pos in range(16, 24):
            rows.extend(["fillbytes(3,0,0,48,0,165)", f"writeword(3,{pos},0,{pairs(a)})",
                         f"readword(3,{pos},0)", check(a),
                         f"if (readbyte(3,{pos-1},0)!=165 || readbyte(3,{pos+8},0)!=165) stop()"])
            n += 1
    rows.extend(["writebyte(2,0,0,65)", "hi = 0", "lo = 1", "}"])
    return ("\n".join(rows)+"\n").encode(), n


def trial():
    env = dict(os.environ, LC_ALL="C")
    files = r.sources()

    def run(args, expected=0):
        sub = subprocess.run(["awk", *args], cwd=work, check=False, env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=180)
        need(sub.returncode == expected and not sub.stderr, "awk exit "+str(sub.returncode))
        return sub.stdout

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in r.BASE:
            (work/name).write_bytes(files[name])
        unit = run(["-f", "lower.awk", "cold.hepta"])
        need(pin(unit) == "8635c9939c0e406167c6268f7cec7b05f95de61a5acd4c74ed7578cbdd7a42a1", "translation")
        (work/"translated.awk").write_bytes(unit)
        sample = files["cold.hepta"]
        for orig, replacement in ((b"v3:usize", b"v2240:usize"), (b"block b0(", b"block b256("),
                                  (b"buffer.len(", b"unsupported("), (b"1048576", b"18446744073709551616"),
                                  (b"fn f1(", b"fn f4("), (b"program.v9", b"program.v7")):
            changed = sample.replace(orig, replacement, 1)
            need(changed != sample, "distinct malformed input")
            (work/"bad").write_bytes(changed)
            run(["-f", "lower.awk", "bad"], 61)
        machine = ["-f", "machine.awk", "-f"]
        call = machine+["translated.awk", "cold.hepta"]
        need(not run(["-v", "budget=1", *call], 62) and not run(["-v", "mode=4", *call], 63), "guard modes")
        modes = {3:0, 0:1, 1:2, 2:3}
        observed = json.loads((r.COLD/"generations.json").read_bytes())[0]["rows"]
        for index, mode in modes.items():
            result = run(["-v", "mode="+str(mode), *call])
            held = observed[index]
            need(len(result) == held["output_bytes"] and pin(result) == held["output_sha256"], "mode "+str(mode))
        code, count = vectors()
        (work/"vector.awk").write_bytes(code)
        (work/"tiny").write_bytes(b"A\n")
        need(run(machine+["vector.awk", "tiny"]) == b"A", "arithmetic and memory")
        guards = ["left64(1,0,64,0)", "right64(1,0,0,1)", "writeword(3,1048569,0,0,0)",
                  "writebyte(1,0,0,0)", "fillbytes(2,1048575,0,2,0,0)", "readword(2,0,1)",
                  "readbyte(2,1048576,0)"]
        for body in guards:
            (work/"trap.awk").write_text("function F0() { "+body+" }\n")
            need(not run(machine+["trap.awk", "tiny"], 62), "arithmetic or memory guard")
        print("PASS four exact outputs,", count, "arithmetic and memory checks, 15 negative cases")


if __name__ == "__main__":
    trial()
