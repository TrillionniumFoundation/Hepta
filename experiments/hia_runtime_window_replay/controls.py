# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check edge descriptors and the two complete slices without executing test output."""
import json
from pathlib import Path
from struct import pack
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from observe import BUILDER, MAX, OUTPUT, STATE, WINDOWS, describe, digest, need, reference, split


def main():
    root,seed,scratch = [Path(a).resolve(strict=True) for a in sys.argv[1:]]
    sys.path[:0] = [str(root/"experiments"/s) for s in ("hia_complete_entries","hia_x64_allocator")]
    import replay_entries as entry
    from limits import limited
    src = (here/"windows.hepta.inc").read_bytes()
    image = entry.build(seed,src)
    need(digest(image) == BUILDER,"tool")
    path = entry.private(scratch/"test-emitter",image)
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

    def q(*fields):
        return pack("<"+"Q"*len(fields),*fields)

    cases = [b"",bytes(15),bytes(17),bytes(37137),q(0,2),q(MAX+1,0),q(0,0,0,0),
             q(MAX,1,1,1),q(0,1,STATE,1),q(0,1,0,MAX+1),q(0,0,STATE-1,2),
             q(0,0,8,2,9,2),q(0,0,16,1,2,1),q(0,0,2**64-1,1),q(0,1,12,2**64-4)]
    for i,data in enumerate(cases):
        result = limited(path,data,build=True,mib=128)
        need(result.returncode == 2 and not result.stdout and not result.stderr,("reject",i))
    print(json.dumps(dict(accepted=2*len(trials),rejected=len(cases),
                          builder=BUILDER,source=digest(src)),sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
