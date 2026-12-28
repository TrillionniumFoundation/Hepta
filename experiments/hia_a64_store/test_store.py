"""Mutate individual traces, identities, release boundaries, receipts and platform proofs."""
from pathlib import Path
from copy import deepcopy
from struct import unpack_from
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_store as checks
from verify_store import pin,need,stream


def refuse(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return 1
    raise AssertionError("expected refusal in "+fn.__name__)


def tamper(row,records,offset):
    header = bytearray(stream.rpc.decode(row["header"],32768))
    header[offset] ^= 1
    label = row["name"]
    body = bytes(header)+stream.replies(label,records)
    changed = dict(row,header=stream.rpc.header(header),result_sha256=pin(body),payload_sha256=pin(body[32768:]))
    return refuse(stream.validate,changed,records.copy())


def suite(rows,android):
    zero = "0"*64
    count = 0
    records = []
    for i,row in enumerate(rows):
        for key in ("input_sha256","result_sha256","payload_sha256"):
            count += refuse(stream.validate,dict(row,**{key:zero}),records.copy())
        for off in (136,256):
            count += tamper(row,records,off)
        if row["name"] in stream.WRITES:
            for off in (168,176,184,16000+33*8,16000+57*8,20096+64,20096+128,20096+200,20096+224):
                count += tamper(row,records,off)
            if i:
                for off in (24000+33*8,28096,28096+64,28096+200,28096+208):
                    count += tamper(row,records,off)
            else:
                count += tamper(row,records,24000)
            # The request shape, cursor digest and file transfer must all
            # be observed even if the public error happens to be right.
            header = stream.rpc.decode(row["header"],32768)
            steps = unpack_from("<Q",header,64)[0]
            touched = set()
            for k in range(steps):
                off = 256+k*64
                role,code,_,phase = unpack_from("<4Q",header,off)
                if role in (10,11,12,13,14) and (role,phase) not in touched:
                    count += tamper(row,records,off+8)
                    touched.add((role,phase))
        else:
            for off in (24000+34*8,24000+(64+64)*8):
                count += tamper(row,records,off)
        stream.validate(row,records)
    for key in ("assets_sha256","files_sha256"):
        for i in (0,1,2,3,4,6,10,14,15,20):
            changed = rows.copy()
            changed[i] = dict(rows[i],**{key:zero})
            count += refuse(stream.restore,changed,None,android)
    swapped = rows.copy()
    swapped[1] = dict(rows[3],name=rows[1]["name"])
    count += refuse(stream.restore,swapped,None,android)
    count += refuse(stream.restore,rows[:-1],None,android)
    return count


def run():
    old,a,b,linux = checks.retained()
    second = checks.second_cpu(a,b,linux)
    count = 0
    for doc in (a,b):
        count += suite(doc["measured"]["sessions"],True)
    for doc in (linux,second):
        count += suite(doc["sessions"],False)
    for i in range(len(a["plan"]["programs"])):
        changed = deepcopy(a)
        changed["plan"]["programs"][i]["text_sha256"] = "0"*64
        count += refuse(checks.verify,changed,old)
        changed = deepcopy(linux)
        changed["products"][i]["source"] = "0"*64
        count += refuse(checks.check_linux,changed,a)
    for key in ("cleanup_confirmed","pin_rechecked"):
        changed = deepcopy(b)
        changed["device"][key] = False
        count += refuse(checks.verify,changed,old)
    count += refuse(checks.fresh,a,a)
    count += refuse(checks.compare,a,a,linux)
    print("PASS",count,"negative cursor and custody checks")


if __name__=="__main__":
    run()
