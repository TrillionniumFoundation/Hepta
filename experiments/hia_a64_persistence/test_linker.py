"""Exercise the same HIA linker with changed inputs under the checked reference interpreter."""
import argparse
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_persist import need, retained


def main(root):
    sys.path.insert(0,str(root))
    from persist_plan import r, router, layout
    import service_reference as v
    _,one,_ = retained()
    sources = router.programs(root,r)
    raw = layout.source()
    engine = v.unit(raw)["fn0"]

    def run(blob,expected=None):
        out = bytearray(b"\xa5"*(1<<20))
        rc = engine(blob,out,bytearray(1<<20))
        if expected is None:
            need(rc == 0xffffffff and out.count(165) == len(out), "rejected before output")
        else:
            need(rc == 8216 and out[:rc] == expected, "full prefix comparison")

    bodies = {k:r.reference(src)[0][2] for k,src in sources.items()}
    dims,elf = layout.expected(bodies)
    need(layout.pin(elf) == one["plan"]["service_sha256"], "physical image")
    pins, table = layout.descriptors(bodies)
    run(pins+table,dims)
    count = 0
    for i in range(layout.COUNT):
        for value in (0,3,786436,2**64-4):
            offset = i*40
            run(pins+table[:offset]+pack("<Q",value)+table[offset+8:])
            count += 1
        for j in (0,15,31):
            bad = bytearray(table)
            bad[i*40+8+j] ^= 1
            run(pins+bad)
            count += 1
    for blob in (b"",pins+table[:-1],pins+table+b"!",pins+table[40:]+table[:40]):
        run(blob)
        count += 1
    # Deliberately vary the component sizes in the model. No artificial
    # image produced by these layout-only cases is ever executed.
    for key in (0,1,16,20):
        changed = {**bodies,key:bodies[key]+bytes(65536)}
        expected,_ = layout.expected(changed)
        need(expected != dims, "dynamic table changed")
        run(b"".join(layout.descriptors(changed)),expected)
    print("PASS",count,"bad inputs and five layouts with one HIA linker source")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    main(parser.parse_args().root.resolve(strict=True))
