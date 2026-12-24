#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Dedicated opt-in bounded local MCP stdio transport for the #1446 Worker.

Separate operator-selected transport; ordinary Runtime and f8db are untouched.
Only immutable structured tool results; no network, persistence, or execution.
"""
from __future__ import annotations
import argparse, hashlib, importlib.metadata, json, os, re, selectors, signal, stat, subprocess, sys, time
from pathlib import Path
import jsonschema

PROFILE='hepta.hia.experimental.agent.constant-divide-mcp-stdio.v1'
WORKER_PROFILE='hepta.hia.experimental.agent.x86_64-constant-divide-object.v1'
REQUEST_SCHEMA='hepta.hia.experimental.agent.constant-divide-tool-request.v1'
RESULT_SCHEMA='hepta.hia.experimental.agent.constant-divide-tool-result.v1'
VERSION='2025-11-25'
WORKER_SHA='5a55af8e91a0ff7736303dd7822b509e1cffae38356f9486ad5c3257aac01dd3'
CATALOG_SHA='6f405d833a52f97d80b5ac75f58051b71e5d38bd15c9e8e5979596bbafe97a3d'
BACKEND_SHA='ea98b2ac2bf2c7219a479a38a4dc8dced07de688a833fc9aa7f2e8abfb25565b'
TOOLS=('hia_constant_plan_describe','hia_constant_plan_emit','hia_constant_plan_verify')
MAX_LINE=1048576
MAX_RESPONSE=65536
MAX_WORKER_RESPONSE=1048576
MAX_STDERR=8192
MAX_REQUESTS=256
CHILD_TIMEOUT=40.0
HASH=re.compile(r'[0-9a-f]{64}',re.ASCII)

class Fault(Exception):
    def __init__(self,code,message):self.code=code;self.message=message

def require(ok,code,message):
    if not ok:raise Fault(code,message)

def canonical(x):return json.dumps(x,ensure_ascii=True,allow_nan=False,separators=(',',':'),sort_keys=True).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(seq):
    out={}
    for k,v in seq:
        require(k not in out,-32700,'Duplicate JSON member')
        out[k]=v
    return out

def no_number(_):raise Fault(-32700,'Noninteger or nonfinite JSON number refused')
def exact_json(raw):
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_float=no_number,parse_constant=no_number)
    except (UnicodeError,ValueError,RecursionError):raise Fault(-32700,'Invalid bounded JSON') from None

def object_fields(value,required,optional=()):
    return type(value) is dict and set(required)<=set(value)<=set(required)|set(optional)

def ordinary_file(p):
    require(p.is_absolute() and p.resolve(strict=True)==p and stat.S_ISREG(p.stat().st_mode),
            -32603,'Explicit ordinary local file required')
    return p

def bounded_child(cmd,raw):
    """Concurrent bounded pipe reads/writes; deadline/overflow kill owned child."""
    require(len(raw)<=MAX_LINE,-32602,'Worker request exceeds local transport bound')
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    q=selectors.DefaultSelector();buffers={'out':bytearray(),'err':bytearray()};pos=0
    deadline=time.monotonic()+CHILD_TIMEOUT
    try:
        for stream,key in ((p.stdout,'out'),(p.stderr,'err')):
            os.set_blocking(stream.fileno(),False);q.register(stream,selectors.EVENT_READ,key)
        if raw:
            os.set_blocking(p.stdin.fileno(),False);q.register(p.stdin,selectors.EVENT_WRITE,'in')
        else:p.stdin.close()
        while q.get_map():
            remaining=deadline-time.monotonic()
            require(remaining>0,-32603,'Selected Worker timed out')
            for event,_ in q.select(remaining):
                stream,key=event.fileobj,event.data
                if key=='in':
                    try:n=os.write(stream.fileno(),raw[pos:pos+65536])
                    except BrokenPipeError:n=0;pos=len(raw)
                    pos+=n
                    if pos==len(raw):q.unregister(stream);stream.close()
                else:
                    part=os.read(stream.fileno(),65536)
                    if not part:q.unregister(stream);stream.close();continue
                    buffers[key].extend(part)
                    require(len(buffers[key])<=(MAX_WORKER_RESPONSE+1 if key=='out' else MAX_STDERR),
                            -32603,'Selected Worker response exceeds local bound')
        remain=deadline-time.monotonic()
        require(remain>0,-32603,'Selected Worker timed out')
        require(p.wait(timeout=remain)==0 and not buffers['err'],-32603,'Selected Worker refused or failed')
        out=bytes(buffers['out'])
        require(out.endswith(b'\n') and out.count(b'\n')==1,-32603,'Selected Worker did not return one result')
        result=exact_json(out[:-1])
        require(canonical(result)==out[:-1],-32603,'Selected Worker result not canonical')
        return result
    except (OSError,subprocess.SubprocessError) as exc:raise Fault(-32603,'Selected Worker transport failed') from None
    finally:
        q.close()
        if p.poll() is None:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait()
        for stream in (p.stdin,p.stdout,p.stderr):stream.close()

class Selected:
    def __init__(self,args):
        self.args=args;self.worker=ordinary_file(args.worker)
        self.catalog_path=ordinary_file(args.catalog)
        require(sha(Path(__file__).read_bytes())==args.expected_adapter_sha256 and
                sha(self.worker.read_bytes())==WORKER_SHA and sha(self.catalog_path.read_bytes())==CATALOG_SHA and
                args.expected_worker_sha256==WORKER_SHA and args.expected_catalog_sha256==CATALOG_SHA and
                args.expected_backend_sha256==BACKEND_SHA,-32603,'Explicit adapter, Worker, catalog or backend identity differs')
        self.catalog_raw=self.catalog_path.read_bytes();self.catalog=exact_json(self.catalog_raw)
        require(canonical(self.catalog)==self.catalog_raw and self.catalog['profile']==WORKER_PROFILE and
                tuple(x['name'] for x in self.catalog['tools'])==TOOLS,-32603,'Exact auxiliary catalog differs')
        self.tools={x['name']:x for x in self.catalog['tools']}
        self.base=[sys.executable,'-I','-B',str(self.worker),'--profile',WORKER_PROFILE,'--source-root',str(args.source_root),
                   '--solver-root',str(args.solver_root),'--scratch-root',str(args.scratch_root)]
        # Real Worker startup verifies clean exact source and pinned solver origin.
        manifest=bounded_child(self.base+['--installation-manifest'],b'')
        require(manifest['catalog']==self.catalog and self.matches(manifest),-32603,'Live Worker manifest identity differs')
        self.authority=manifest['authority']
        require(all(x is False for x in self.authority.values()),-32603,'Unexpected Worker authority')
        self.command=self.base+['--request-json-stdin','--expected-worker-sha256',WORKER_SHA,
                   '--expected-catalog-sha256',CATALOG_SHA,'--expected-backend-sha256',BACKEND_SHA]
        self.validators={}
        for tool in self.tools.values():
            for name in ('inputSchema','outputSchema'):jsonschema.Draft202012Validator.check_schema(tool[name])
            self.validators[tool['name']]=jsonschema.Draft202012Validator(tool['outputSchema'])
    def matches(self,x):
        return type(x) is dict and (x.get('profile'),x.get('worker_sha256'),x.get('catalog_sha256'),x.get('backend_sha256'))==(WORKER_PROFILE,WORKER_SHA,CATALOG_SHA,BACKEND_SHA)
    def call(self,name,args):
        require(sha(self.worker.read_bytes())==WORKER_SHA and self.catalog_path.read_bytes()==self.catalog_raw,
                -32603,'Selected source identity changed')
        req=canonical({'schema':REQUEST_SCHEMA,'tool':name,'arguments':args})
        result=bounded_child(self.command,req)
        require(self.matches(result) and result.get('schema')==RESULT_SCHEMA and result.get('tool')==name and
                result.get('authority')==self.authority,-32603,'Selected Worker result identity differs')
        require(self.validators[name].is_valid(result),-32603,'Selected Worker result schema differs')
        bad=result['status']=='rejected'
        # Exact structuredContent is authoritative; a brief text compatibility
        # notice deliberately does not replicate the entire proof/byte response.
        return {'content':[{'type':'text','text':'Selected local result; exact proof and bytes are in structuredContent.'}],
                'isError':bad,'structuredContent':result}

class Session:
    def __init__(self,owner):
        self.owner=owner;self.state='new';self.ids=set()
    def handle(self,value):
        require(object_fields(value,('jsonrpc','method'),('id','params')) and value['jsonrpc']=='2.0' and
                type(value['method']) is str,-32600,'Invalid JSON-RPC request')
        method=value['method'];params=value.get('params',{});notification='id' not in value
        if notification:
            if method=='notifications/initialized' and self.state=='negotiated' and params=={}:self.state='ready'
            # Other notifications have no effect and no response.
            return None
        ident=value['id']
        require((type(ident) is int and -(1<<53)+1<=ident<=(1<<53)-1) or
                (type(ident) is str and 0<len(ident)<=128 and ident.isascii()),-32600,'Invalid bounded request id')
        require(ident not in self.ids and len(self.ids)<MAX_REQUESTS,-32600,'Duplicate id or local session request limit')
        self.ids.add(ident)
        if method=='initialize':
            require(self.state=='new' and object_fields(params,('protocolVersion','capabilities','clientInfo'),('_meta',)) and
                    params['protocolVersion']==VERSION and type(params['capabilities']) is dict and
                    object_fields(params['clientInfo'],('name','version'),('title','websiteUrl','icons','description')) and
                    all(type(params['clientInfo'][k]) is str and len(params['clientInfo'][k])<=256 for k in ('name','version')),
                    -32602,'Only one explicit supported MCP initialization accepted')
            self.state='negotiated'
            return {'protocolVersion':VERSION,'capabilities':{'tools':{'listChanged':False}},
                    'serverInfo':{'name':PROFILE,'version':'1.0.0'},
                    'instructions':'Separate object-only local producer; exact structuredContent required. No installed/default Runtime, execution, adoption, or persistent artifact service.'}
        require(self.state=='ready',-32600,'MCP initialization handshake required')
        if method=='ping':
            require(params=={},-32602,'Invalid ping parameters');return {}
        if method=='tools/list':
            require(params=={},-32602,'Auxiliary catalog has exactly one page')
            return {'tools':list(self.owner.tools.values())}
        if method=='tools/call':
            require(object_fields(params,('name','arguments')) and type(params['name']) is str and
                    params['name'] in self.owner.tools and type(params['arguments']) is dict,-32602,'Unknown tool or closed call parameters refused')
            return self.owner.call(params['name'],params['arguments'])
        raise Fault(-32601,'Method not available in dedicated object-only profile')

def encode_reply(value):
    raw=canonical(value)
    require(len(raw)+1<=MAX_RESPONSE,-32603,'Selected JSON-RPC response exceeds 64 KiB wire bound')
    return raw+b'\n'

def run(session,stdin,stdout):
    def send(message):
        stdout.write(encode_reply(message));stdout.flush()
    while True:
        raw=stdin.readline(MAX_LINE+1)
        if not raw:return 0
        if len(raw)>MAX_LINE or not raw.endswith(b'\n'):
            send({'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Oversized or unterminated local frame'}})
            return 2 # Never reinterpret excess bytes as a second request.
        ident=None;notification=False
        try:
            value=exact_json(raw)
            if type(value) is dict:
                ident=value.get('id')
                if not ((type(ident) is int and -(1<<53)+1<=ident<=(1<<53)-1) or (type(ident) is str and 0<len(ident)<=128 and ident.isascii())):ident=None
                notification='id' not in value and object_fields(value,('jsonrpc','method'),('params',)) and value['jsonrpc']=='2.0' and type(value['method']) is str
            result=session.handle(value)
            if not notification:send({'jsonrpc':'2.0','id':ident,'result':result})
        except Fault as err:
            if not notification:send({'jsonrpc':'2.0','id':ident,'error':{'code':err.code,'message':err.message}})
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError):
            if not notification:send({'jsonrpc':'2.0','id':ident,'error':{'code':-32603,'message':'Selected local transport refused'}})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile',required=True,choices=(PROFILE,))
    for name in ('worker','catalog','source-root','solver-root','scratch-root'):
        p.add_argument('--'+name,required=True,type=Path)
    for name in ('adapter','worker','catalog','backend'):p.add_argument('--expected-'+name+'-sha256',required=True)
    a=p.parse_args()
    try:
        require(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and
            importlib.metadata.version('jsonschema')=='4.26.0' and
            not any(k.startswith(('HEPTA_HIA_','HIA_')) for k in os.environ),
            -32603,'Explicit isolated local owner/dependency selection required')
        return run(Session(Selected(a)),sys.stdin.buffer,sys.stdout.buffer)
    except (Fault,ValueError,KeyError,OSError,subprocess.SubprocessError):
        print('Selected auxiliary MCP startup refused',file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
