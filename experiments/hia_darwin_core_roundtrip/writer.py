# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional regeneration of the HIA Mach-O writer's changed startup and layout."""
import difflib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def render(root, prior, controller, previous, inputs):
    sys.path[:0] = [str(previous),str(root/"experiments/hia_arm64_runtime_owned")]
    import importlib.util
    spec = importlib.util.spec_from_file_location("cross_author", previous/"author.py")
    author = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(author)
    import layout
    import object_writer
    original = object_writer.PROGRAM
    authored = author.generate(root,prior,controller,(inputs/"stream").read_bytes())
    layout.need(authored == (previous/"writer.patch").read_bytes(),"previous program")
    import author_writer

    def startup():
        code = author_writer.program(original)
        return code[code.index("def pack("):]

    before = startup()
    host = layout.layout(prior,0x3c0000,172 << 20)
    author_writer.HERE = HERE
    author_writer.layout = host.layout
    author_writer.DATA, author_writer.STUBS = host.DATA,host.STUBS
    after = startup()
    layout.need(object_writer.PROGRAM.count(before) == 1,"core packing boundary")
    object_writer.PROGRAM = object_writer.PROGRAM.replace(before,after)
    old = layout.split((inputs/"maker.stream").read_bytes())[8]
    new = object_writer.source(root)
    return b"".join(difflib.diff_bytes(difflib.unified_diff,old.splitlines(True),
                    new.splitlines(True),b"a/writer",b"b/writer",n=0))


if __name__ == "__main__":
    sys.stdout.buffer.write(render(*(Path(s).resolve(strict=True) for s in sys.argv[1:])))
