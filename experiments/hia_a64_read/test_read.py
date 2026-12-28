"""Reject changed service evidence, including forged transitions with recomputed outer hashes."""
from pathlib import Path
from copy import deepcopy
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_read as checks
from verify_read import need, pin, stream


def refuse(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance by "+fn.__name__)


def edit(rows,pos,offset=None,substitution=None):
    items = deepcopy(rows)
    r = items[pos]
    raw = bytearray(stream.decode(r["compressed"],r["bytes"]))
    if substitution:
        before,after,times = substitution
        need(len(before)==len(after) and raw[32768:].count(before)==times,"specific public fields")
        raw[32768:] = raw[32768:].replace(before,after)
    else:
        raw[offset] ^= 1
    r.update(compressed=stream.rpc.header(raw),result_sha256=pin(raw),payload_sha256=pin(raw[32768:]))
    refuse(checks.histories,items,{"text_sha256":r["loaded_sha256"]},"syncs" not in r)


def run():
    old,a,b,linux = checks.retained()
    count = 0
    zero = "0"*64
    for rows in (a["measured"]["sessions"],b["measured"]["sessions"],linux["sessions"]):
        for i,row in enumerate(rows):
            for field in ("input_sha256","payload_sha256","files_sha256","result_sha256"):
                changed = deepcopy(rows)
                changed[i][field] = zero
                refuse(stream.restore,changed,None,"syncs" not in row)
                count += 1
            for offset in (136,256):
                edit(rows,i,offset)
                count += 1
            edit(rows,i,-1)
            for k in range(2):
                changed = deepcopy(rows)
                changed[i]["asset_hashes"][k] = zero
                refuse(stream.restore,changed,None,"syncs" not in row)
            count += 3
            if i<4:
                # Change both copies of a reply in lockstep. The independent
                # file digest and request ID must still detect the mutation.
                if i==2:
                    edit(rows,i,substitution=(b"E_HIA_ARTIFACT_CORRUPT",b"E_HIA_ARTIFACT_CORRUPX",2))
                else:
                    edit(rows,i,substitution=(b"hia-asm.v1",b"hia-asm.v2",2))
                rid = checks.cases.rid(checks.cases.READS[row["name"]]).encode()
                edit(rows,i,substitution=(rid,b"r-"+b"0"*64,2))
                count += 2
                for offset in (168,176,16000+33*8,16000+57*8,20096+64,20096+128,20096+200,20096+224):
                    edit(rows,i,offset)
                    count += 1
                for offset in (24000+33*8,28096,28096+64,28096+200,28096+208):
                    edit(rows,i,offset)
                    count += 1
            if i>=4:
                for offset in (24000+34*8,24000+(64+64)*8):
                    edit(rows,i,offset)
                    count += 1
        edit(rows,2,256+24*64+8)
        edit(rows,3,256+34*64+8)
        # Identical request bytes before and after corruption do not
        # authorize substituting a previous response for the rejection.
        swapped = deepcopy(rows)
        for k in ("bytes","compressed","payload_sha256","result_sha256"):
            swapped[2][k] = rows[0][k]
        refuse(stream.restore,swapped,None,"syncs" not in rows[0])
        refuse(stream.restore,rows[:-1],None,"syncs" not in rows[0])
        count += 4
    for i,row in enumerate(a["plan"]["programs"]):
        doc = deepcopy(a)
        doc["plan"]["programs"][i]["text_sha256"] = zero
        refuse(checks.verify,doc,old)
        doc = deepcopy(linux)
        doc["products"][i]["source"] = zero
        refuse(checks.check_linux,doc,a)
        count += 2
    for field in ("cleanup_confirmed","pin_rechecked"):
        doc = deepcopy(a)
        doc["device"][field] = False
        refuse(checks.verify,doc,old)
        count += 1
    refuse(checks.compare,a,a,linux)
    refuse(checks.fresh,a,a)
    print("PASS",count+2,"negative read and audit checks")


if __name__=="__main__":
    run()
