"""One consenting fixture participant. Only stdin/stdout and private local SQLite."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
UPGRADE = HERE.parent/"device-upgrade"
REPLAY = "e62292640652f0582638f235add3c7f0055f0ca0767cc96ad7290a03d62eaf5a"
EVIDENCE = "1aeac0caf2c25a3d3866f80857dd8a6d00791322e5dcae72bf8144ff5e46246e"
PUBLIC = "f9fca41dd5452c4f955d2958d665378b2dbb33fe8dec6fde907b13fb4195e6f0"

if not sys.flags.isolated or not sys.dont_write_bytecode or not __debug__:
    raise RuntimeError("use python3 -I -B")
sys.pycache_prefix = os.devnull
if sha256((UPGRADE/"replay.py").read_bytes()).hexdigest() != REPLAY:
    raise RuntimeError("changed upgrade policy")
sys.path.insert(0,str(UPGRADE))
import replay as u
d = u.d

ANDROID, IOS = u.TARGETS
# Names are fixed test slots, not host identities. Load values are simulated.
SLOTS = {"android-a":(ANDROID,6,8), "android-b":(ANDROID,2,8), "android-full":(ANDROID,4,4),
         "ios":(IOS,0,4), "declined":(IOS,0,4), "old-tool":(ANDROID,0,8)}
PROFILES = dict(zip(u.TARGETS,u.DEVICES))
TOOLS = dict(hepta=u.OWNER, checker=u.CHECKER, proof_inventory=EVIDENCE,
             protocol="offline-weighted-review.v1", z3="4.15.4", cvc5="1.3.1")
ACTIONS = ["activate","rollback"]
TTL = 20


def no_network(event, args):
    if event.startswith("socket.") or event in ("os.exec","os.system","os.posix_spawn"):
        raise RuntimeError("IPC only")


def evidence(pin):
    trust = d.Trust((HERE/"public-root.json").read_bytes(),pin)
    raw = (UPGRADE/"observed.json").read_bytes()
    d.require(d.sha(raw) == EVIDENCE, "proof_inventory")
    doc = json.loads(raw)
    proof = doc["proofs"]
    d.require(doc["root_sha256"] == pin and doc["public_sha256"] == PUBLIC and
              proof["hepta"] == u.OWNER and proof["checker_sha256"] == u.CHECKER and
              proof["z3"] == TOOLS["z3"] and proof["cvc5"] == TOOLS["cvc5"]
              and proof["payload_executed"] is False, "proof_owner")
    return trust,proof["results"]


def profile(slot,epoch,start):
    target,busy,capacity = SLOTS[slot]
    versions = dict(TOOLS)
    if slot == "old-tool":
        versions["hepta"] = "0"*40
    return dict(kind="offer",slot=slot,epoch=epoch,issued=start,expires=start+TTL,
                target=target,device=PROFILES[target],tools=versions,actions=ACTIONS,
                busy=busy,capacity=capacity)


def check_offer(offer,slot,epoch,now):
    d.keys(offer,"kind","slot","epoch","issued","expires","target","device","tools",
           "actions","busy","capacity","state")
    d.require(offer["kind"]=="offer" and offer["slot"]==slot and d.number(offer["epoch"])==epoch,
              "session")
    d.require(offer["actions"]==ACTIONS and offer["tools"]==TOOLS,"tools")
    d.require(d.choose(offer["device"])==offer["target"]==SLOTS[slot][0],"platform")
    d.require(d.number(offer["issued"])<=now<d.number(offer["expires"])==offer["issued"]+TTL,
              "lease")
    d.require(d.number(offer["busy"])<=d.number(offer["capacity"])<=16 and offer["capacity"]>0,"load")


class Ledger:
    """The parent and peers trust a local directory. No packet can choose a filename."""
    def __init__(self,slot,epoch,now,pin):
        self.target = SLOTS[slot][0]
        self.trust,self.proofs = evidence(pin)
        self.trust.valid(now)
        cwd = Path.cwd()
        d.require(cwd.parent == HERE and cwd.name.startswith(".fixture-"),"directory")
        file = cwd/(slot+".sqlite")
        self.identity = d.wire(dict(slot=slot,root=pin,device=PROFILES[self.target],tools=TOOLS))
        if epoch==1:
            d.require(not file.exists(),"already_provisioned")
        self.db = sqlite3.connect(file.as_uri()+("?mode=rwc" if epoch==1 else "?mode=rw"),uri=True)
        self.db.execute("PRAGMA synchronous=FULL")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if epoch==1:
                self.db.execute("CREATE TABLE meta (binding BLOB, generation INTEGER, seen INTEGER, seq INTEGER)")
                self.db.execute("INSERT INTO meta VALUES (?,0,?,0)",(self.identity,now))
                self.db.execute("CREATE TABLE events (seq INTEGER PRIMARY KEY, stamp INTEGER, "
                                "action TEXT, version INTEGER, packet BLOB, permit BLOB, selection BLOB)")
            binding,generation,seen,count = self.db.execute("SELECT * FROM meta").fetchone()
            d.require(binding==self.identity and generation+1==epoch and seen<=now,"reconnect")
            state = d.State()
            d.require(0<=count<=d.LIMIT,"history")
            for seq,stamp,action,v,packet,permit,record in self.db.execute("SELECT * FROM events ORDER BY seq LIMIT 17"):
                state = self.transition(state,state.cursor(),action,v,d.parse(packet),d.parse(permit),stamp)
                d.require(state.sequence==seq and state.record==record,"history")
            d.require(count==state.sequence and state.last_time<=seen,"history")
            if count:
                item,_ = u.authenticate(self.trust,self.target,v,d.parse(packet),now)
                d.require(item==state.current,"history")
            self.db.execute("UPDATE meta SET generation=?,seen=?",(epoch,now))
        self.state,self.epoch,self.seen = state,epoch,now
        self.expired = False

    def transition(self,old,cursor,action,v,packet,permit,now):
        d.require(action in ACTIONS,"action")
        d.require(d.number(v) in (1,2,3),"version")
        return u.select(self.trust,self.target,old,cursor,action,v,packet,
                        self.proofs[self.target][str(v)],permit,now)

    def review(self,request,offer):
        d.keys(request,"kind","slot","epoch","now","tools","target","device","action","units",
               "cursor","version","packet","permit")
        d.require(request["kind"]=="review" and request["slot"]==offer["slot"]
                  and d.number(request["epoch"])==self.epoch,"session")
        now = d.number(request["now"])
        d.require(now>=self.seen,"clock")
        self.expired |= now>=offer["expires"]
        d.require(not self.expired,"lease")
        d.require(request["tools"]==TOOLS==offer["tools"],"tools")
        d.require(request["target"]==self.target and request["device"]==offer["device"],"platform")
        d.require(1<=d.number(request["units"])<=offer["capacity"]-offer["busy"],"load")
        d.require(type(request["cursor"]) is list,"stale")
        old = self.state
        action,v,packet,permit = (request[k] for k in ("action","version","packet","permit"))
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            expected = (self.identity,self.epoch,self.seen,old.sequence)
            d.require(self.db.execute("SELECT * FROM meta").fetchall()==[expected],"superseded")
            self.db.execute("UPDATE meta SET seen=?",(now,))
            try:
                new = self.transition(old,tuple(request["cursor"]),action,v,packet,permit,now)
            except d.Refused as e:
                refusal = e
            else:
                refusal = None
                self.db.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                                (new.sequence,now,action,v,d.wire(packet),d.wire(permit),new.record))
                self.db.execute("UPDATE meta SET seq=?",(new.sequence,))
        self.seen = now
        if refusal is not None:
            raise refusal
        self.state = new
        return dict(kind="reviewed",state=new.summary(),executed=False)


def send(msg):
    raw = d.wire(msg)
    d.require(len(raw)<=d.MAX_PACKET,"response_size")
    sys.stdout.buffer.write(raw+b"\n")
    sys.stdout.buffer.flush()


def serve(args):
    if not args.volunteer:
        send(dict(kind="declined"))
        return
    offer = profile(args.slot,args.epoch,args.clock)
    ledger = Ledger(args.slot,args.epoch,args.clock,args.root_sha256)
    # A local fixture trace, never caller-selected load values.
    samples = iter([0,6] if args.slot=="android-a" else [])
    send(dict(**offer,state=ledger.state.summary()))
    while True:
        raw = sys.stdin.buffer.readline(d.MAX_PACKET+2)
        if not raw:
            break
        if len(raw)>d.MAX_PACKET+1 or not raw.endswith(b"\n"):
            send(dict(kind="refused",reason="framing"))
            break
        try:
            request = d.parse(raw[:-1])
            if request=={"kind":"withdraw"}:
                send(dict(kind="withdrawn"))
                break
            if request=={"kind":"poll_load"}:
                value = next(samples,None)
                d.require(value is not None and not ledger.expired,"load_unavailable")
                offer["busy"] = value
                send(dict(**offer,state=ledger.state.summary()))
                continue
            answer = ledger.review(request,offer)
            if args.drop_ack and ledger.state.sequence==2:
                os._exit(72)  # after SQLite commit, before any acknowledgement
            send(answer)
        except d.Refused as exc:
            send(dict(kind="refused",reason=str(exc)))
        except (ValueError,TypeError,KeyError):
            send(dict(kind="refused",reason="malformed"))
    ledger.db.close()


if __name__=="__main__":
    sys.addaudithook(no_network)
    parser = argparse.ArgumentParser()
    parser.add_argument("--volunteer",action="store_true")
    parser.add_argument("--slot",required=True,choices=SLOTS)
    parser.add_argument("--epoch",type=int,required=True)
    parser.add_argument("--clock",type=int,required=True)
    parser.add_argument("--root-sha256",required=True)
    parser.add_argument("--drop-ack",action="store_true")
    serve(parser.parse_args())
