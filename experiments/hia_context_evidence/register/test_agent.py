"""Independent subprocess tests of the restricted context and candidate API."""
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
tool = [sys.executable, "-I", "-B", str(here/"agent_tool.py")]
if not __debug__:
    raise ValueError("enable assertions")
ctx = json.loads(subprocess.check_output(tool+["describe"]))
assert ctx["status"] == "context" and not ctx["native_execution"]
raw = ctx["example"].encode()


def test(plan, status, why=None):
    p = subprocess.run(tool+["check",sys.argv[1]], input=plan, capture_output=True,timeout=55)
    assert p.returncode == (0 if status=="plan_equivalent" else 2), p.stderr
    x = json.loads(p.stdout)
    assert not x["native_execution"] and x["status"] == status, x
    if why:
        assert x["reason"] == why, x
    return x


def swap(src, dst):
    assert raw.count(src)==1
    return raw.replace(src,dst)


original = test(raw, "plan_equivalent")
assert original["is_example"] and not original["install_authority"]
assert original["text_sha256"] == json.loads((here/"plan.json").read_bytes())["text_sha256"]
other = test(swap(b"mov rcx 1\nmov r8 2",b"mov r8 2\nmov rcx 1"), "plan_equivalent")
assert not other["is_example"] and other["text_sha256"] != original["text_sha256"]
cases = [(b"x"*4096+b"\n", "framing"), (raw[:-1],"framing"),
         (swap(b"sysv", b"other"),"identity"), (swap(b"core f", b"core 0"),"identity"),
         (swap(b"mov rax 0",b"mov rbp 0"),"register"), (swap(b"mov rax 0",b"mov rax [rdi]"),"register"),
         (swap(b"mov rax 0",b"mov rax r10"),"uninitialized input"),
         (swap(b"cmp r10 rdi\n",b""),"missing comparison"),
         (swap(b"mov rcx 1",b"call rcx 1"),"operand"), (raw+b"ret\n","syntax"),
         (swap(b"cmovbe rax rcx",b"cmovb rax rcx"),"unproved plan: sat"),
         (swap(b"mov r8 2",b"mov r8 1"),"unproved plan: sat"),
         (swap(b"cmove rcx rax\n",b""),"unproved plan: sat")]
for plan, why in cases:
    test(plan,"refused",why)
print(json.dumps(dict(discovery=True, accepted=[original,other], refused=len(cases),
                      semantic_refusals=sum(w.endswith("sat") for _,w in cases)),indent=2))
