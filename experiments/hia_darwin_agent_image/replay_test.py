# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay the original operator-provided transport and reference session against the unified tool."""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from adapter import checked,source,HELPER,HOST,NAME


def replay(out,syntax,transport,trace):
    import importlib.util
    checked(out/NAME,HOST)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",out/NAME],check=True,timeout=30)
    checked(out/"mobile_check.py",HELPER)
    expected = json.loads(checked(syntax/"result.json",
        "c281da4ef5fc959ebd6592e3ba760ada2a174656341c36b81b42e47771a42a32"))["mcp"]
    original = source(syntax)
    if original != (out/"agent.py").read_bytes():
        raise ValueError("adapter")
    checked(syntax/"wire.py","82cbd66edcd6ffbebcc4ee996f0f16de53fc0b0284e50f9b007bf8a86b0a8afa")
    old = syntax/"replay.py"
    checked(old,"a8d8bacaee5b4710bbb295b64a264e5752a46d8263e78fb3718c71d509fbcf9e")
    spec = importlib.util.spec_from_file_location("agent",out/"agent.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["agent"] = module
    spec.loader.exec_module(module)
    spec = importlib.util.spec_from_file_location("fixture",old)
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    fixture.HERE = out
    receipt = fixture.exercise(out,transport,trace)
    if receipt != expected:
        raise ValueError("reference mismatch")
    return dict(native=HOST,adapter=sha256(original).hexdigest(),requests=receipt["requests"],
                protocol=receipt["protocol"],raw=receipt["raw"],transcript=receipt["transcript"],
                counts=receipt["counts"],pairs=receipt["paired"],candidate_executions=0)


if __name__ == "__main__":
    print(json.dumps(replay(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),indent=2,sort_keys=True))
