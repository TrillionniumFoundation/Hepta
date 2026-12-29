"""Private cold consumers for the frozen f0 program and its managed lease."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

CLEAN = dict(os.environ)
SELF = Path(__file__).resolve()


def require(value,reason):
    if not value:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def write(path,raw):
    with path.open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def initialize(root):
    global ROOT, wire, installation_manifest
    ROOT = root
    sys.path.insert(0,str(root))
    from tools.qualify_hia_agent_buffer_lifecycle import wire, installation_manifest
    require(not any(x.startswith('HEPTA_HIA_') for x in CLEAN),'ambient selectors')


def selection(stage):
    from hepta.hia_native_helpers import native_helpers_scope
    profile = load(stage/'prepared/runtime-config.json')['hia_worker']
    require(profile['working_directory']==str(ROOT) and profile['state_root']==str(stage/'state'),
            'same original private service')
    return native_helpers_scope(profile['native_helpers_manifest'],profile['native_helpers_sha256'])


def command_for(output,name):
    return [sys.executable,'-IB',str(SELF),str(ROOT),str(output.parent),name]


def wait_file(path,limit=45):
    until = time.monotonic()+limit
    while not path.is_file():
        require(time.monotonic()<until,'consumer synchronization timed out')
        time.sleep(.025)


class ColdConsumer:
    """Reopen the same authority database in a fresh process for every call."""
    def __init__(self, output, state, source_root):
        self.output, self.state, self.source_root = output, state, source_root
        self.identities = installation_manifest()
        self.worker_sha256 = digest((ROOT/"tools/qualify_hia_agent_buffer_lifecycle.py").read_bytes())
        self.sequence = 0

    def call(self, action, *, expected_status="completed", **arguments):
        self.sequence += 1
        request = {"state_root": str(self.state), "source_root": str(self.source_root),
            "installation": self.identities, "worker_sha256": self.worker_sha256,
            "action": action, "arguments": arguments}
        raw = wire(request)
        prefix = self.output / ("consumer-worker-" + str(self.sequence).zfill(4))
        prefix.with_suffix(".request.json").write_bytes(raw + b"\n")
        command = command_for(self.output, "legacy")
        started = time.monotonic_ns()
        try:
            completed = subprocess.run(command, cwd=ROOT, env=CLEAN, input=raw, capture_output=True, timeout=90)
        except subprocess.TimeoutExpired as exc:
            prefix.with_suffix(".stdout.json").write_bytes(exc.stdout or b"")
            prefix.with_suffix(".stderr.log").write_bytes(exc.stderr or b"")
            prefix.with_suffix(".process.json").write_bytes(wire({"command": command, "timed_out": True,
                "wall_ns": time.monotonic_ns() - started, "request_sha256": sha256(raw).hexdigest()}) + b"\n")
            raise
        prefix.with_suffix(".stdout.json").write_bytes(completed.stdout)
        prefix.with_suffix(".stderr.log").write_bytes(completed.stderr)
        prefix.with_suffix(".process.json").write_bytes(wire({"command": command, "timed_out": False,
            "returncode": completed.returncode, "wall_ns": time.monotonic_ns() - started,
            "request_sha256": sha256(raw).hexdigest()}) + b"\n")
        require(completed.returncode == 0, "cold consumer process failed: " + completed.stderr.decode(errors="replace")[:4096])
        response = json.loads(completed.stdout)
        require(response.get("request_sha256") == sha256(raw).hexdigest()
                and response.get("action") == action and response.get("installation") == self.identities
                and response.get("worker_sha256") == self.worker_sha256,
                "cold consumer response does not bind the exact request and source")
        require(response.get("status") == expected_status, "cold consumer operation returned an unexpected status")
        return response["result"]



def run_child(stage,name):
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_slot_ledger_native import NativeSlotLedger
    from hepta.hia_owned_lease_transition_native import NativeOwnedLeaseTransition
    from tools.qualify_hia_agent_buffer_lifecycle import AgentRejected, consumer_worker
    with selection(stage):
        if name=='legacy':
            return consumer_worker()
        d = stage/'trial/managed'
        r = load(d/'binding.json')
        require(installation_manifest()==r['installation'],'original selected implementation')
        service = HIAAgentService(stage/'state',artifact_roots=(stage/'inputs',))
        events = []
        marker = {'acquire-a':'acquire', 'acquire-b':'acquire',
                  'release-a':'release','release-b':'release'}
        def profile(frame,event,value):
            if event=='return' and frame.f_code is NativeOwnedLeaseTransition.decide.__code__:
                events.append(['owner',value])
            if event=='return' and frame.f_code is NativeSlotLedger.transition.__code__ and value is not None:
                events.append(['ledger',value.action])
            if event=='call' and frame.f_code is HIAAgentService._invoke_lease_body.__code__:
                events.append(['invoke',1])
                if name=='invoke':
                    write(d/'pending',b'')
                    wait_file(d/'continue')
        result = None
        try:
            require(type(service._slot_ledger.image) is NativeSlotLedger,'native ledger absent')
            sys.setprofile(profile)
            session = service.owned_slot_leases('f0-session',r)
            require(type(session._transition) is NativeOwnedLeaseTransition,'native transition absent')
            if name in marker:
                write(d/(name+'.ready'),b'')
                wait_file(d/(marker[name]+'.go'))
            if name in ('acquire-a','acquire-b'):
                result = session.acquire('hold',r['slot'],expected_generation='1',expected_artifact=r['artifact'])
            elif name in ('invoke','replay','pending-replay','closed-invoke'):
                result = session.invoke('hold','second' if name=='closed-invoke' else 'call1','f0',r['arguments'])
            elif name in ('release-a','release-b','pending-release'):
                result = session.release('hold')
            elif name in ('lookup','pending-lookup','final-lookup'):
                result = session.lookup('hold')
            elif name=='ordinary-release':
                result = service.release_slot(session.lookup('hold')['lease'])
            elif name=='close':
                result = session.close(expected_acquisitions={'hold':dict(target_slot=r['slot'],
                                       expected_generation='1',expected_artifact=r['artifact'])})
            else:
                raise ValueError('unknown managed action')
            status='completed'
        except AgentRejected as exc:
            status,result='rejected',dict(code=exc.code)
        finally:
            sys.setprofile(None)
            service.close()
        require(installation_manifest()==r['installation'],'consumer drift')
        response = dict(name=name,status=status,result=result,events=events,pid=os.getpid(),
                        binding_sha256=digest(wire(r)),consumer_sha256=digest(SELF.read_bytes()))
        sys.stdout.buffer.write(wire(response)+b'\n')


class Managed:
    def __init__(self,output,slot,artifact,arguments,receipt):
        self.output = output
        self.d = output/'managed'
        self.d.mkdir(mode=0o700)
        self.binding = dict(slot=slot,artifact=artifact,arguments=arguments,installation=installation_manifest(),
                            evaluation=receipt,config_sha256=digest((output.parent/'prepared/runtime-config.json').read_bytes()))
        self.binding_sha256 = digest(wire(self.binding))
        write(self.d/'binding.json',wire(self.binding))

    def child(self,name,denial=None):
        proc=subprocess.run(command_for(self.output,name),cwd=ROOT,env=CLEAN,capture_output=True,timeout=90)
        write(self.d/(name+'.stderr'),proc.stderr)
        write(self.d/(name+'.json'),proc.stdout)
        require(proc.returncode==0 and not proc.stderr,'managed child '+name)
        row=json.loads(proc.stdout)
        require(row['name']==name and row['binding_sha256']==self.binding_sha256
                and row['consumer_sha256']==digest(SELF.read_bytes()),'managed child identity')
        if denial:
            require(row['status']=='rejected' and row['result']==dict(code=denial),'expected denial '+name)
        else:
            require(row['status']=='completed','unexpected refusal '+name)
        return row['result']

    def pair(self,action):
        with ThreadPoolExecutor(max_workers=2) as pool:
            names=[action+'-'+suffix for suffix in ('a','b')]
            flights=[pool.submit(self.child,x) for x in names]
            try:
                for name in names:
                    wait_file(self.d/(name+'.ready'))
            finally:
                write(self.d/(action+'.go'),b'')
            a,b=[x.result() for x in flights]
        require(a==b,'same-key concurrent operation')
        return a

    def acquire(self):
        self.lease = self.pair('acquire')
        require(self.lease['generation']=='1' and self.lease['artifact']==self.binding['artifact'],
                'held generation')
        self.child('ordinary-release','E_HIA_OWNED_LEASE_REQUIRED')
        require(self.child('lookup')['lease']==self.lease,'retained original acquisition')

    def invoke(self):
        with ThreadPoolExecutor(max_workers=1) as pool:
            flight=pool.submit(self.child,'invoke')
            try:
                wait_file(self.d/'pending')
                pending=self.child('pending-lookup')
                require(pending['pending_invocations']==['call1'] and pending['lease']==self.lease,
                        'pending invocation retained')
                for name in ('pending-release','pending-replay'):
                    self.child(name,'E_HIA_OWNED_INVOCATION_UNKNOWN')
            finally:
                write(self.d/'continue',b'')
            result=flight.result()
        require(result==self.child('replay') and result['generation']=='1' and result['values']==[361]
                and result['termination_confirmed'] and result['artifact']==self.binding['artifact'],
                'managed invocation and stable restart result')
        return result

    def release(self):
        released=self.pair('release')
        require(released['released'] and released['generation']=='1','release')
        self.child('closed-invoke','E_HIA_OWNED_LEASE_CLOSED')
        close=self.child('close')
        last=self.child('final-lookup')
        require(close['closed'] and close['state']=='closed' and not close['active'] and not close['blocked']
                and last['owner_state']=='closed' and last['state']=='released'
                and last['release_result']==released and not last['pending_invocations'],'closed owner')


if __name__=='__main__':
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    initialize(Path(sys.argv[1]))
    run_child(Path(sys.argv[2]),sys.argv[3])
