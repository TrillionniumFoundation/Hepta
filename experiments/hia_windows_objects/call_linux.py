# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Execute only the specified synthetic Linux arithmetic harness with identical PE text."""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_win import Verifier, checked, shell
from math_win import arithmetic


def main(typed, darwin, hia, writer, out):
    checked(typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    sys.path[:0] = [str(typed), str(darwin)]
    import a64
    import proofs
    checked(hia, "5ce7df1ee6fa3586d3857f80e777c75cb3aa5e6c47a3738d886338c08f037bcf")
    checked(writer, "c0fe0c813664677b9196d4708e46d2b7028b8e0eccacd5b1c4404009be5d6480")
    out.mkdir(mode=0o700)
    os.chdir(out)
    os.environ["TMPDIR"] = str(out)
    tools = ["clang-21", "llvm-readobj-21", "llvm-objdump-21", "ld.lld-21"]
    verifier = Verifier(a64, tools, out, ["qemu-aarch64", writer])
    arithmetic(verifier, lambda src, _: shell(["qemu-aarch64", hia], src), proofs.MATH, "linux-qemu")


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
