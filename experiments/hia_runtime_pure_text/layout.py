# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Positive layout cases adapted from hia_runtime_window_replay/controls.py."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observe import BUILDER, MAX, OUTPUT, STATE, WINDOWS, describe, digest, need, reference, split


def main():
    root, compiler, scratch = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    sys.path[:0] = [str(root/'experiments'/name) for name in ('hia_complete_entries', 'hia_x64_allocator')]
    import replay_entries as entry
    src = (HERE/'windows.hepta.inc').read_bytes()
    image = entry.build(compiler, src)
    need(digest(image) == BUILDER, 'HIA builder')
    path = entry.private(scratch/'test-emitter', image)
    need(WINDOWS[0][0] == 0 and sum(WINDOWS[0]) == WINDOWS[1][0] and sum(WINDOWS[1]) == STATE
         and all(n+OUTPUT+4 <= MAX for _,n in WINDOWS),"coverage")
    state = bytearray(STATE)
    for p in (0,4095,4096,WINDOWS[1][0]-1,WINDOWS[1][0],STATE-1):
        state[p] = 17
    _,spans = split(b"sample",state)
    need(len(spans) == 3 and spans[0] == [0,8192] and sum(spans[-1]) == STATE,"sparse")
    trials = [(0,[]),(MAX,[]),(6,spans),(10,[[STATE-1,1]]),(0,[[0,MAX]]),
              (0,[[i,1] for i in range(2320)])]
    for n,ranges in trials:
        for j in (0,1):
            got = entry.build(path,describe(n,j,ranges))
            need(got == reference(n,j,ranges),"valid descriptor")
    print('matched emitter',BUILDER,2*len(trials))


if __name__ == '__main__':
    main()
