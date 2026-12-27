"""Check external records against both VM ledgers. Never load, launch or select a native program."""
from pathlib import Path
import sys
import json
import lzma
from hashlib import sha256
from struct import unpack_from
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pin,replay
from pin import PAGE,HERE,sha,need

CAPTURE={"general":"c6b484e43c795bae23489cc7f7e52ddacbe69a78c28043fa596129debb5ea7c9",
         "control":"aad10058b1c893ae015e79c8b8adcf64bc46beea418b4cd913c27212c8ca2177"}

def readback(response,row):
    need(type(response) is bytes and len(response)==8+4*PAGE,"response extent")
    status,=unpack_from("<Q",response)
    need(status==row[1] and status<=3,"status")
    state,a,b,n=replay.unpack(status,response[8:])
    need(sha(state)==row[7],"checkpoint")
    need(sha(response[8:8+n])==row[8],"published bytes")
    need(response[8+n:]==b"\xa5"*(4*PAGE-n),"unwritten tail")
    return status,state,a,b

def challenge(response,row):
    def refuse(data,why):
        try:
            readback(data,row)
        except ValueError as exc:
            need(str(exc)==why,"precise refusal")
        else:
            raise ValueError("unexpected readback")
    def flip(pos):
        buf=bytearray(response)
        buf[pos]^=1
        return bytes(buf)
    refuse(response[:-1],"response extent")
    refuse(flip(4),"status")
    refuse(flip(8+20),"checkpoint")
    refuse(flip(-1),"unwritten tail")
    if row[1] in (2,3):
        refuse(flip(8+262400),"published bytes")
        return 5
    return 4

def run(e,ctrl,kind,mode):
    import relay
    frozen=json.loads(pin.checked((HERE/(kind+".json")).read_bytes(),CAPTURE[kind],"ledger"))
    raw,previous=replay.material(e,kind)
    need(frozen["source"]==previous["source"]==sha(raw) and frozen["core"]==pin.CORE and
         frozen["terminal"]==previous["terminal"] and frozen["services"]==previous["service"],"evidence binding")
    session=relay.start(relay.ZERO,previous["job"])
    h=sha256()
    denied=0
    rows=frozen["ledger"]
    for ordinal,(row,old) in enumerate(zip(rows,previous["ledger"],strict=True),1):
        frame=replay.request(raw,session)
        need(row[0]==old[0]==ordinal and row[1]==old[2] and row[7]==old[7] and sha(frame)==row[6],"expected request")
        if mode=="exchange":
            sys.stdout.buffer.write(frame)
            sys.stdout.buffer.flush()
            response=sys.stdin.buffer.read(8+4*PAGE)
        elif mode=="readback":
            response=sys.stdin.buffer.read(8+4*PAGE)
        else:
            need(mode=="vm","mode")
            response=replay.transact(ctrl,frame,full=True)
            if ordinal==1 or row[1] in (2,3):
                denied+=challenge(response,row)
        code,state,a,b=readback(response,row)
        h.update(frame)
        h.update(response)
        if ordinal==3:
            known=lzma.decompress((pin.folder(e,"resume")/(kind+".checkpoint.xz")).read_bytes(),memlimit=32<<20)
            need(known==state,"earlier durable snapshot")
            state=known
        session=relay.install(session,code,state,a,b,raw)
        if code in (2,3):
            proof,=[item for item in previous["service"] if item["ordinal"]==ordinal]
            need([sha(a),sha(b)]==proof["payloads"] and sha(session["reply"][3])==proof["reply"],"service proof")
        need((ordinal==len(rows))==(code==0),"terminal only once")
    if mode=="readback":
        need(not sys.stdin.buffer.read(1),"trailing response")
    need(sha(session["prev"])==previous["terminal"],"terminal digest")
    return dict(kind=kind,mode=mode,pairs=len(rows),checkpoints=len(rows),transcript=h.hexdigest(),
                terminal=previous["terminal"],response_refusals=denied,native_origin_verified=False)

if __name__=="__main__":
    p=pin.parser()
    p.add_argument("kind",choices=sorted(CAPTURE))
    p.add_argument("--mode",choices=["vm","readback","exchange"],default="vm")
    args=p.parse_args()
    e,_,ctrl,_=pin.setup(args)
    result=run(e,ctrl,args.kind,args.mode)
    pin.verify()
    print(json.dumps(result,indent=2,sort_keys=True),file=sys.stderr if args.mode=="exchange" else sys.stdout)
