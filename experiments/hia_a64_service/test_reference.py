"""Exercise slice rejection, semantic controls and corruption of reconstructed physical transcripts."""
from pathlib import Path
from struct import pack_into
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_evidence import reject
from verify_service import need, pin, canonical, retained


def main(root):
    sys.path.insert(0, str(root))
    from service_plan import Replay, r, layout, semantics, c, v
    _,first,_ = retained()
    replay = Replay(root, r.reference(r.inputs(root)[0])[0][0])
    need(pin(canonical(replay.report)) == pin(canonical(first["plan"])), "retained service plan")
    calls = {case.name:case for _,case,_ in replay.runs}
    a,b = (calls[k].expected for k in ("alpha","beta"))
    reject(semantics.check_payload, a, "beta")
    reject(semantics.check_payload, b, "alpha")
    for needle, changed in ((b"1"*64,b"2"*64), (b"accepted\\",b"complete\\"),
                            (b'"id":15', b'"id":14'), (b'"usage_stats"', b'"usage_wrong"')):
        need(needle in a, "expected JSON marker")
        at = a.rindex(needle)
        reject(semantics.check_payload, a[:at]+changed+a[at+len(needle):], "alpha")
    for offset,value in ((64, 497), (72,len(a)-1), (256,30), (256+64*5+32,0)):
        changed = bytearray(a)
        pack_into("<Q",changed,offset,value)
        reject(semantics.check_payload,bytes(changed),"alpha")
    for args in ((0,1,0,1,1,2), (c.MEM,1,0,0,0,0), (1,3,5,1,5,1), (0,0,0,1,c.MEM-1,2)):
        reject(v.ranges,args)
    valid = {i:bytes(4) for i in (0,*c.ROLES)}
    reject(layout.product, dict(valid, extra=bytes(4)))
    reject(layout.product, {**valid, 0:b"\0"})
    reject(layout.product, {**valid, 0:bytes(786436)})
    stream = bytearray(replay.reconstruct(first["measured"]))
    replay.check(stream)
    cursor, tested = 0,0
    for program,case,n in replay.runs:
        code = replay.programs[program][1]
        offsets = [cursor, cursor+len(code), cursor+n-1]
        if case.expected:
            offsets.append(cursor+len(code)+24)
        for at in offsets:
            stream[at] ^= 1
            try:
                reject(replay.check, stream)
                tested += 1
            finally:
                stream[at] ^= 1
        cursor += n
    need(cursor == len(stream) and pin(stream) == first["suite"]["stream_sha256"], "restored transcript")
    print("PASS",tested,"single-byte corruptions and 17 independent semantic, range and layout controls")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    main(parser.parse_args().root.resolve(strict=True))
