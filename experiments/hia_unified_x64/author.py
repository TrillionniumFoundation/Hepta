"""Compose three isolated wide HIA emitter extensions over a pinned checkout."""
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent


def generate(root):
    sys.path.insert(0, str(root))
    from tools import generate_hia_selfhost as g
    from tools.hia_selfhost_cli import _bytes
    wide = runpy.run_path(str(root/'experiments/hia_wide_direct/generate.py'))
    emitter = runpy.run_path(str(root/'experiments/hia_partition_next/backend.py'))['emit']
    edge = runpy.run_path(str(HERE.parent/'hia_a64_x86_replay/compiler.py'))
    borrowed = runpy.run_path(str(HERE.parent/'hia_native_byte_exports/generate.py'))
    once = borrowed['once']
    base = wide['widen'](wide['entry'](g.source_program(), _bytes))
    original = once(emitter(g,base),b' selfhost\n',b' selfhost_exec\n')
    assert original == (root/'experiments/hia_wide_direct/wide.hepta').read_bytes()
    source = wide['bounded'](edge['extend'](base))
    # HBE1 and HBR1 are mutually exclusive. Let the frame parser choose
    # which input cursor to advance before reading any source bytes.
    cursor = """        if get(w, 1032) == 1:
            state_put32(w, 0, 4)
"""
    source = once(source, cursor, "")
    source = borrowed['capture'](borrowed['frame'](source))
    source = once(source, """        else:
            next_token(s, w)
        expect(s, w, 300)""", """        else:
            if get(w, 1032) == 1:
                state_put32(w, 0, 4)
            next_token(s, w)
        expect(s, w, 300)""")
    return once(emitter(g,source),b' selfhost\n',b' selfhost_exec\n')


if __name__ == '__main__':
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
