"""Fault harness for a private stdio controller and its own SSH observation child."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import select
import signal
import subprocess
import time

from hia_agent_native_transport import MCPTransportFailure,QualificationFailure
from replay_private import digest,encode,report_for,rpc


def require(ok,why):
    if not ok:
        raise ValueError(why)


def inventory(home):
    return {f.name:digest(f.read_bytes()) for f in (home/'controller/jobs').glob('*.json')}


def own_ssh(process):
    """Observe only direct children of this live Popen, never enumerate unrelated sessions."""
    require(process.poll() is None and process.pid==os.getpgid(process.pid)==os.getsid(process.pid)
            and process.pid!=os.getpgrp(),'isolated private controller session')
    observed = subprocess.run(['/usr/bin/pgrep','-P',str(process.pid),'-x','ssh'],
                              timeout=3,capture_output=True)
    require(observed.returncode in (0,1) and not observed.stderr,'private child observation')
    result = []
    for text in observed.stdout.splitlines():
        child = int(text)
        try:
            if os.getpgid(child)==process.pid and os.getsid(child)==process.pid:
                result.append(child)
        except ProcessLookupError:
            continue
    return result


class Interrupted:
    def __init__(self,client,home,profile_sha):
        self.client = client
        self.home = home
        self.profile_sha = profile_sha
        self.path = home/'recovery.jsonl'
        self.current = None
        self.cut = set()
        self.pids = set()

    def log(self,event,**kwargs):
        with self.path.open('ab') as out:
            out.write(encode(dict(event=event,at=time.monotonic_ns(),**kwargs))+b'\n')
            out.flush()
            os.fsync(out.fileno())

    def __enter__(self):
        with self.path.open('xb'):
            pass
        self.current = self.client()
        self.pids.add(self.process.pid)
        return self

    def __exit__(self,*args):
        self.current.close()
        if args[0] is None:
            require(self.cut=={'hia_adopt','hia_rollback'} and len(self.pids)==5,'two failure windows per mutation')

    @property
    def process(self):
        return self.current.process

    def list_tools(self):
        self.catalog = self.current.list_tools()
        return self.catalog

    def restart(self,tool,where):
        self.current.close()
        self.current = self.client()
        require(self.process.pid not in self.pids and self.current.list_tools()==self.catalog,'fresh Rust controller')
        self.pids.add(self.process.pid)
        self.log('restart',tool=tool,where=where,pid=self.process.pid)

    def drop(self,tool,args):
        p = self.process
        require(not own_ssh(p),'no previous SSH query')
        self.current.counter += 1
        row = dict(jsonrpc='2.0',id=self.current.counter,method='tools/call',
                   params=dict(name=tool,arguments=args))
        deadline = time.monotonic()+10
        self.log('observe-intent',request=row,pid=p.pid)
        self.current._write_message(row,deadline)
        while time.monotonic()<deadline:
            children = own_ssh(p)
            if children:
                require(len(children)==1 and p.poll() is None and p.pid==os.getpgid(p.pid)==os.getsid(p.pid)
                        and p.pid==os.getpgid(children[0])==os.getsid(children[0])
                        and not self.current.pending_bytes and not select.select([p.stdout],[],[],0)[0],
                        'original observation still in flight')
                # MCPStdio created a new session. The separate trusted coordinator
                # belongs to the parent process group and is outside this signal.
                os.killpg(p.pid,signal.SIGKILL)
                require(p.wait(timeout=8)==-signal.SIGKILL,'private controller exit')
                try:
                    self.current._read_message(time.monotonic()+5)
                except MCPTransportFailure:
                    self.log('observation-lost',pid=p.pid,child=children[0],tool=tool,
                             exit=p.returncode,direct_ssh=True,reply_received=False)
                    return
                raise ValueError('in-flight reply already delivered')
            require(not select.select([p.stdout],[],[],0)[0],'observation already returned')
        raise TimeoutError('no live private SSH observation')

    def conflict(self,tool,args):
        changed = deepcopy(args)
        old = changed['expected_current']['epoch']
        changed['expected_current']['epoch'] = str(int(old)+1)
        try:
            self.current.rpc('tools/call',dict(name=tool,arguments=changed))
        except QualificationFailure:
            raw = self.current.protocol_records[-1]
            error = raw['response']['error']
            key = 'hia-agent-'+digest(encode(dict(tool=tool,key=args['request_key'])))
            require(error['code']==-32603 and error['data']==dict(code='HIA_OWNER_UNAVAILABLE',
                    tool=tool,request_key=args['request_key'],retry_action='observe_original')
                    and ('idempotency key `'+key+'` is already bound to a different request') in error['message'],
                    'original key conflict only')
            self.log('conflict',tool=tool,record=raw)
        else:
            raise ValueError('changed mutation under the same owner')

    def call(self,tool,args):
        if tool not in ('hia_adopt','hia_rollback') or tool in self.cut:
            return self.current.call(tool,args)
        self.cut.add(tool)
        before = inventory(self.home)
        sig = digest(encode(dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=args,
                                 catalog_sha256=args['catalog_sha256'],profile_sha256=self.profile_sha)))
        params = dict(name=tool,arguments=args)
        self.log('begin',pid=self.process.pid,tool=tool,args=args,request_sha256=sig,before=before)
        result = self.current.rpc('tools/call',params)
        initial = self.current._domain_result(result)
        op = initial['operation']
        require(initial['status']=='accepted' and op['request_sha256']==sig
                and initial['request_id']=='hia_'+sig and op['host']=='development'
                and op['report_artifact'] is None,'new accepted operation')
        identity = dict(host=op['host'],job_id=op['job_id'])
        stable = inventory(self.home)
        added = set(stable)-set(before)
        require(added=={op['job_id']+'.json'} and all(stable[k]==v for k,v in before.items()),
                'exactly one new job')
        self.log('accepted',tool=tool,record=self.current.protocol_records[-1],inventory=stable)
        self.drop(tool,args)
        require(inventory(self.home)==stable,'no new job during disconnect')
        self.restart(tool,'ssh')
        first = rpc(self.current,'process_status',identity)
        require(first['job_id']==op['job_id'] and inventory(self.home)==stable,'restart owner')
        self.log('status',tool=tool,first=first)
        self.conflict(tool,args)
        require(inventory(self.home)==stable,'conflict did not alter owner')
        # Explicitly check all pending responses against the handle from the
        # pre-disconnect process. Never issue a different key to recover.
        deadline = time.monotonic()+160
        while True:
            require(time.monotonic()<deadline,'original operation still unresolved')
            answer = self.current._domain_result(self.current.rpc('tools/call',params))
            if answer['status']=='completed':
                break
            require(answer['status'] in ('accepted','unknown') and answer['operation']==op
                    and answer['request_id']==initial['request_id'],'different owner on recovery')
            if answer['status']=='unknown':
                require(answer['error']['retry_action']=='observe_original','unexpected retry policy')
            self.log('pending',tool=tool,record=self.current.protocol_records[-1])
            time.sleep(.12)
        require(inventory(self.home)==stable and 'operation' not in answer,'terminal receipt')
        withheld = digest(encode(answer))
        self.log('undelivered',tool=tool,answer_sha256=withheld,pid=self.process.pid)
        # Withhold the terminal answer from the coordinator. A second restart
        # must obtain it independently before the lifecycle can advance.
        del answer
        self.process.kill()
        require(self.process.wait(timeout=8)==-signal.SIGKILL,'second restart')
        self.restart(tool,'delivery')
        recovered = self.current.call(tool,args)
        require(recovered['status']=='completed' and digest(encode(recovered))==withheld
                and inventory(self.home)==stable,'lost terminal delivery')
        original = report_for(self.current,identity)
        receipt = json.loads(original)
        require(receipt['complete'] is True and receipt['response']==recovered and receipt['tool']==tool
                and receipt['profile_sha256']==self.profile_sha and receipt['request_sha256']==sig
                and inventory(self.home)==stable,'original complete receipt and inventory')
        self.log('recovered',tool=tool,response=recovered,inventory=stable,report_sha256=digest(original),
                 pid=self.process.pid)
        return recovered
