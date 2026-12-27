"""Offline opt-in scheduling experiment over anonymous child pipes. No sockets."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import select
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import worker as w
from worker import d,u


class Peer:
    def __init__(self,folder,slot,epoch,now,pin,volunteer,drop):
        command = [sys.executable,"-I","-B",str(HERE/"worker.py"),"--slot",slot,
                   "--epoch",str(epoch),"--clock",str(now),"--root-sha256",pin]
        if volunteer:
            command.append("--volunteer")
        if drop:
            command.append("--drop-ack")
        self.proc = subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,cwd=folder)

    def read(self):
        if not select.select([self.proc.stdout],[],[],15)[0]:
            raise RuntimeError("no local reply")
        raw = self.proc.stdout.readline(d.MAX_PACKET+2)
        if raw==b"":
            return None
        d.require(raw.endswith(b"\n") and len(raw)<=d.MAX_PACKET+1,"response")
        return d.parse(raw[:-1])

    def call(self,msg):
        raw = d.wire(msg)
        d.require(len(raw)<=d.MAX_PACKET,"message")
        self.proc.stdin.write(raw+b"\n")
        self.proc.stdin.flush()
        return self.read()

    def close(self):
        self.proc.stdin.close()
        try:
            return self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
            raise
        finally:
            self.proc.stdout.close()


class Dispatcher:
    def __init__(self,folder,pin):
        self.folder,self.pin = folder,pin
        self.trust,self.proofs = w.evidence(pin)
        raw = (w.UPGRADE/"public.json").read_bytes()
        d.require(d.sha(raw)==w.PUBLIC,"public")
        self.records = d.parse(raw)["records"]
        self.peers,self.pending,self.states,self.epochs = {},{},{},{}
        self.events,self.refusals = [],{}
        self.clock = u.NOW

    def register(self,slot,*,consent=True,drop=False):
        d.require(slot not in self.peers,"already_active")
        epoch = self.epochs.get(slot,0)+1
        peer = Peer(self.folder,slot,epoch,self.clock,self.pin,consent,drop)
        try:
            offer = peer.read()
            if offer==dict(kind="declined"):
                raise d.Refused("declined")
            w.check_offer(offer,slot,epoch,self.clock)
            last = self.states.get(slot,d.State())
            if slot in self.pending and offer["state"]==self.pending[slot].summary():
                last = self.pending[slot]
                outcome = "recovered_committed"
            else:
                outcome = "resumed" if last.sequence else "cold_start"
            d.require(d.wire(offer["state"])==d.wire(last.summary()),"unexpected_state")
        except BaseException:
            peer.close()
            raise
        self.states[slot] = last
        self.epochs[slot] = epoch
        self.pending.pop(slot,None)
        peer.offer = offer
        self.peers[slot] = peer
        self.events.append(dict(event=outcome,slot=slot,epoch=epoch,sequence=last.sequence,
                                version=last.summary()["current_version"],lease_seconds=w.TTL,
                                current=last.cursor()[1]))
        return last

    def refresh(self,slot):
        peer = self.peers[slot]
        response = peer.call(dict(kind="poll_load"))
        w.check_offer(response,slot,self.epochs[slot],self.clock)
        expected = dict(peer.offer,busy=response["busy"],state=self.states[slot].summary())
        d.require(d.wire(response)==d.wire(expected),"changed_registration")
        peer.offer = response

    def withdraw(self,slot):
        peer = self.peers.pop(slot)
        try:
            assert peer.call(dict(kind="withdraw"))==dict(kind="withdrawn")
        finally:
            assert peer.close()==0
        self.events.append(dict(event="withdrawn",slot=slot))

    def pick(self,device,tools,cursor,units):
        target = d.choose(device)
        d.require(tools==w.TOOLS,"tools")
        d.require(1<=d.number(units)<=16,"load")
        candidates = []
        excluded = {}
        for slot,peer in self.peers.items():
            offer = peer.offer
            if self.clock>=offer["expires"]:
                excluded[slot] = "expired"
            elif offer["target"]!=target or offer["device"]!=device or offer["tools"]!=tools:
                excluded[slot] = "platform_or_tool"
            elif offer["busy"]+units>offer["capacity"]:
                excluded[slot] = "full"
            elif d.wire(self.states[slot].cursor())!=d.wire(cursor):
                excluded[slot] = "cursor"
            else:
                candidates.append((Fraction(offer["busy"]+units,offer["capacity"]),slot))
        d.require(candidates,"no_eligible_worker")
        slot = min(candidates)[1]
        return slot,dict(projected_load={s:str(fraction) for fraction,s in candidates},excluded=excluded)

    def request(self,slot,v,action="activate",units=1):
        offer = self.peers[slot].offer
        target = offer["target"]
        row = self.records[target]
        return dict(kind="review",slot=slot,epoch=offer["epoch"],now=self.clock,tools=w.TOOLS,
                    target=target,device=offer["device"],units=units,cursor=self.states[slot].cursor(),
                    version=v,action=action,packet=row["packets"][str(v)],
                    permit=row["permit"] if action=="rollback" else None)

    def publish(self,target,old,v,action="activate",units=1):
        slot,decision = self.pick(w.PROFILES[target],w.TOOLS,old.cursor(),units)
        peer = self.peers[slot]
        job = self.request(slot,v,action,units)
        # Verify before transport. The recipient separately validates the received bytes.
        expected = u.select(self.trust,target,old,old.cursor(),action,v,job["packet"],
                            self.proofs[target][str(v)],job["permit"],self.clock)
        reply = peer.call(job)
        event = dict(slot=slot,target=target,action=action,version=v,units=units,**decision)
        if reply is None:
            assert self.peers.pop(slot).close()==72
            self.pending[slot] = expected
            self.events.append(dict(event="ack_lost",last_confirmed=old.sequence,**event))
            return None
        d.require(d.wire(reply)==d.wire(dict(kind="reviewed",state=expected.summary(),executed=False)),
                  "receipt")
        self.states[slot] = expected
        self.events.append(dict(event="confirmed",state=expected.summary(),**event))
        return expected

    def reject(self,label,code,fn,*args,**kwargs):
        try:
            fn(*args,**kwargs)
        except d.Refused as exc:
            assert str(exc)==code,(label,str(exc),code)
            self.refusals[label] = code
        else:
            raise AssertionError(label)

    def probe(self,label,code,slot,job):
        # Receiver controls bypass the broker's send gate only in this fixed local test.
        assert self.peers[slot].call(job)==dict(kind="refused",reason=code),label
        self.refusals[label] = code

    def run(self):
        android,ios = w.ANDROID,w.IOS
        empty = d.State()
        self.reject("no volunteer","no_eligible_worker",self.pick,w.PROFILES[ios],w.TOOLS,empty.cursor(),1)
        self.reject("invitation declined","declined",self.register,"declined",consent=False)
        assert not (self.folder/"declined.sqlite").exists()
        self.reject("old worker","tools",self.register,"old-tool")
        for slot in ("android-a","android-b","android-full","ios"):
            self.register(slot,drop=slot=="android-b")
        self.reject("duplicate active registration","already_active",self.register,"ios")
        self.reject("unsupported ABI","platform",self.pick,dict(w.PROFILES[android],abi="apple-arm64"),
                    w.TOOLS,empty.cursor(),1)
        self.reject("wrong checker version","tools",self.pick,w.PROFILES[ios],
                    dict(w.TOOLS,checker="0"*64),empty.cursor(),1)
        self.reject("all candidates overloaded","no_eligible_worker",self.pick,w.PROFILES[android],
                    w.TOOLS,empty.cursor(),7)
        for expected in ("android-a","android-b"):
            self.refresh("android-a")
            winner,eligibility = self.pick(w.PROFILES[android],w.TOOLS,empty.cursor(),2)
            assert winner==expected
            self.events.append(dict(event="load_refresh",winner=winner,**eligibility))
        self.clock += 1
        first = self.request("android-b",1)
        for label,code,changes in [
                ("different local OS","platform",dict(target=ios)),
                ("different ABI","platform",dict(device=dict(first["device"],abi="apple-arm64"))),
                ("different signed target","target_or_version",dict(packet=self.records[ios]["packets"]["1"])),
                ("different owner version","tools",dict(tools=dict(w.TOOLS,hepta="0"*40))),
                ("different release version","target_or_version",dict(version=2)),
                ("unsupported release version","version",dict(version=4)),
                ("oversubscribed worker","load",dict(units=7)),
                ("execution request","action",dict(action="execute")),
                ("untrusted proof input","fields",dict(proof="accept"))]:
            self.probe(label,code,"android-b",dict(first,**changes))
        packet = first["packet"]
        forged = dict(packet,signed=dict(packet["signed"],signature="0"*128))
        self.probe("forged release signature","signature","android-b",dict(first,packet=forged))
        other = self.records[android]["packets"]["2"]
        self.probe("substituted package","package_digest","android-b",
                   dict(first,packet=dict(packet,package=other["package"])))
        a1 = self.publish(android,empty,1,units=2)
        assert self.states["android-b"]==a1 and self.states["android-a"]==empty
        i1 = self.publish(ios,empty,1)
        self.clock += 1
        old = self.request("android-b",2)
        assert self.publish(android,a1,2) is None
        self.reject("no blind retry on other worker","no_eligible_worker",self.publish,android,a1,2)
        i2 = self.publish(ios,i1,2)
        self.clock += 1
        a2 = self.register("android-b")
        assert a2.sequence==2 and a2.previous==a1.current and a2.current.version==2
        self.probe("old lease replay","session","android-b",dict(old,now=self.clock))
        self.probe("stale current","stale","android-b",dict(old,epoch=2,now=self.clock))
        for slot,target,step in [("android-b",android,a2),("ios",ios,i2)]:
            self.reject(target+" rejected before send","baseline_equivalence",self.publish,target,step,3)
            self.probe(target+" signed wrong computation","baseline_equivalence",slot,self.request(slot,3))
            self.probe(target+" silent downgrade","version_floor",slot,self.request(slot,1))
            grant = self.request(slot,1,"rollback")
            self.probe(target+" missing permit","permit_required",slot,dict(grant,permit=None))
            other = ios if target==android else android
            self.probe(target+" wrong permit","permit_binding",slot,dict(grant,permit=self.records[other]["permit"]))
        self.clock += 1
        a3 = self.publish(android,a2,1,"rollback")
        assert a3.current==a1.current and a3.highest==2
        self.clock = u.NOW+w.TTL
        self.reject("expired registration","no_eligible_worker",self.publish,ios,i2,1,"rollback")
        self.probe("expired peer refuses","lease","ios",self.request("ios",1,"rollback"))
        self.probe("backdated expired lease","lease","ios",
                   dict(self.request("ios",1,"rollback"),now=self.clock-1))
        self.withdraw("ios")
        assert self.register("ios")==i2
        self.clock += 1
        i3 = self.publish(ios,i2,1,"rollback")
        assert i3.current==i1.current and i3.highest==2
        self.withdraw("ios")
        self.reject("withdrawn participant","no_eligible_worker",self.publish,ios,i3,2)
        self.withdraw("android-b")
        assert self.register("android-b")==a3
        self.probe("floor survives restart","version_floor","android-b",self.request("android-b",2))
        self.withdraw("android-b")
        assert not self.pending
        return dict(schema="hia-weighted-local-ipc.v1",events=self.events,negative=self.refusals,
                    negative_count=len(self.refusals),root_sha256=self.pin,proof_sha256=w.EVIDENCE,
                    public_sha256=w.PUBLIC,clock_origin=u.NOW,tools=w.TOOLS,
                    channel="anonymous-parent-child-pipes",network=False,workload="simulated_slots",
                    native_execution=False,physical_device=False,installed=False,fresh_proof_run=False,
                    private_key_generation=False)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root-sha256",required=True)
    args = parser.parse_args()
    sys.addaudithook(w.no_network)
    with tempfile.TemporaryDirectory(dir=HERE,prefix=".fixture-") as work:
        demo = Dispatcher(Path(work),args.root_sha256)
        try:
            print(json.dumps(demo.run(),indent=2,sort_keys=True))
        finally:
            for peer in demo.peers.values():
                peer.close()
