# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Instantiate a private offline copy of the previous stdio adapter for these exact tools."""
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from layout import need,digest

FORMER = {
    "frontend": "9e5eba6db66fe18f8dc8b3d53216a1cf66271aec8d043dce56bc7905d405dbea",
    "wcheck": "fae09580bb24e3df9185749580d0512166dd4c38aff5135727ca49f4983b0530",
    "hia-cross": "27bc98c961112f070e19310fad46e0e2a70dda2fba9a7447224cfadda600224a",
    "mobile-reg": "11f3cf39269eac3dd30c2b8bc6288cdaea34fc52ff6925a75103f6c61cb4cca5",
}
EXPECTED = {
    "frontend": "a1bd68d050ecb5b4ffd0116f900866c07d88716e44eff2ec1366088051d4138e",
    "wcheck": "68162205221ec99d37c30339019de5803b8b6fb261276e3d5639d2335850f321",
    "hia-cross": "0c4f9dab5777283fb5bc483af15809f20cbaa6a7446035956319eaa634950861",
    "mobile-reg": "9c23613f9549c7868bea9b624c9eac1a2b0d71185e0e6b08ab3c8825b118d76e",
}


def checked(path, pin):
    data = path.read_bytes()
    need(digest(data) == pin, path.name)
    return data


def source(path):
    code = checked(path,"6cfeba222227ac8995c2b102efc025d71a18c0fecb83180f6f2de61762393c70")
    for name, old in FORMER.items():
        need(code.count(old.encode()) == 1, name)
        code = code.replace(old.encode(),EXPECTED[name].encode())
    return code


def install(out, syntax, mobile):
    for name, key in EXPECTED.items():
        checked(out/name,key)
        subprocess.run(["/usr/bin/codesign","--verify","--strict",out/name],check=True,timeout=30)
    helper = checked(mobile/"mobile_check.py","addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a")
    for name,raw in (("agent.py",source(syntax/"agent.py")), ("mobile_check.py",helper)):
        with (out/name).open("xb") as fd:
            fd.write(raw)


def test(out, syntax, transport, corpus):
    import importlib.util
    expected = json.loads(checked(syntax/"result.json",
        "c281da4ef5fc959ebd6592e3ba760ada2a174656341c36b81b42e47771a42a32"))["mcp"]
    need(source(syntax/"agent.py") == (out/"agent.py").read_bytes(),"local adapter")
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
    receipt = fixture.exercise(out,transport,corpus)
    need(receipt == expected,"raw exchanges and JSON")
    return dict(adapter=digest((out/"agent.py").read_bytes()),tools=EXPECTED,
                requests=receipt["requests"],protocol=receipt["protocol"],raw=receipt["raw"],
                transcript=receipt["transcript"],counts=receipt["counts"],
                pairs=receipt["paired"],candidate_executions=0)


if __name__ == "__main__":
    print(json.dumps(test(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),indent=2,sort_keys=True))
