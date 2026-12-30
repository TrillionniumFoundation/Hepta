# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read back compiler companions without signing or executing any returned byte stream."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold import SIGNED,digest,read,split,need,invoke
from compare import checked


def verify(exe,path):
    checked(exe,SIGNED)
    parts = split(read(path/"maker.stream","e6406e83629a6302402968ba1edead77ff4345d7636876112c85bb6ac723e30b"))
    prefix = b"arm64-apple-macos13.cli\n"
    requests = {
        "cross":read(path/"cross.bundle","8811ab5bf0c85d50a481885db7f6229defdf44612040db0bb3386b06049f75d8"),
        "frontend":prefix+parts[6],
        "mobile-reg":prefix+read(path/"mobile.inc","a484941d2c099c50a2859aa8654babefdb288e623c0bdb3bcd891dd7a4647b7b"),
        "wcheck":prefix+read(path/"check.inc","2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3")}
    report = "".join(digest(invoke(exe,req))+"  "+name+"\n" for name,req in requests.items())
    need(report == (HERE/"tools.sha256").read_text(),"companion bytes")
    return report


if __name__ == "__main__":
    print(verify(*(Path(s).resolve(strict=True) for s in sys.argv[1:])),end="")
