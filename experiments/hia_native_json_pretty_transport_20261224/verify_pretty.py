"""Exact independent Python reference and actual bounded native pretty transport."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
from contextlib import ExitStack
import os,json,random,ctypes
from native_pretty import ExplicitPrettyJson,MAX_OUTPUT_BYTES,WORKSPACE_BYTES,IMAGE_SHA256
base=Path(os.environ['HIA_PRETTY_BASE']);build=base/'build';report=Path(os.environ['HIA_PRETTY_REPORT'])
def sha(raw):return sha256(raw).hexdigest()
def req(x,m):
    if not x:raise AssertionError(m)
manifest=build/'manifest.json';canon=build/'canonical/manifest.json'
selected=ExplicitPrettyJson(str(manifest),str(build/'json-pretty.hepta'),sha(manifest.read_bytes()),
                            str(canon),sha(canon.read_bytes()))
def forbid(*a,**kw):raise AssertionError('host JSON parse/format entered selected native byte route')
def selected_only():
    scope=ExitStack()
    scope.enter_context(patch('json.loads',side_effect=forbid))
    scope.enter_context(patch('json.dumps',side_effect=forbid))
    scope.enter_context(patch('json.JSONDecoder.decode',side_effect=forbid))
    scope.enter_context(patch('json.JSONEncoder.encode',side_effect=forbid))
    return scope
prior=Path('/tmp/hia-wave10-mapped-replay/source-owner/observations/report.json')
req(sha(prior.read_bytes())=='242c7701c0950fa4a853c95be8da8ac1f79e3eccf62b37f042c0668a72befbb2','exact wave10 current prior observed CLI report')
previous=json.loads(prior.read_bytes())
rows=[];calls=Counter()
# Actual exact prior CLI stdout bytes are the independent expected outputs.
for item in previous['rows']:
    text=item['reference'][1]
    if text.startswith('hia-asm.'):
        continue
    wire=text.encode('utf-8')
    value=json.loads(text)
    req(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n'==text,'observed output matches independent Python reference')
    with selected_only():
        out=selected.canonical_pretty(wire);calls['canonical_pretty']+=1
        canonical=selected.canonical.canonicalize(wire,max_nodes=1<<20,max_depth=128);calls['direct_canonical']+=1
        out2=selected.pretty_canonical(canonical);calls['pretty_canonical']+=1
    req(out+b'\n'==wire and out2==out,('actual prior case',item['action'],item['input']))
    rows.append({'domain':'actual-prior-cli','profile':item['profile'],'action':item['action'],'input':item['input'],'expected_sha256':sha(wire[:-1]),'canonical_sha256':sha(canonical),'actual_sha256':sha(out),'output_bytes':len(out)})
req(len(rows)==24,'exact 24 prior JSON rows')
# Independent expected Python values/JSON bytes only, never selected path.
def nested(n,v):
    for _ in range(n):v=[v]
    return v
values=[None,False,True,0,-1,2**64-1,-(2**127),{},[],{'x':[],'y':{},'z':[{},[],0]},
        {'\u0000key':'\u0000\u001f\b\f\n\r\t','quotes':'"\\/[]{}:,','emoji':'😀🚀','中':'漢字',
         '\u2028':'\u2029','\uffff':'\ufeff','𐀀':'a','é':'e\u0301'},
        {'\ue000':1,'𐀀':2,'A':3,'é':4},['\\','\"','\\\"','\\u1234','/','\u2028','\u2029','\u007f'],
        ''.join(chr(i) for i in range(32)),nested(128,0),nested(128,[]),nested(0,{})]
rng=random.Random(1953)
alphabet=["abc","中","😀","\n","\u0001","\u2028","\\","\"","[]{}:,",""]
def sample(d):
    if d<=0 or rng.randrange(4)==0:
        choice=rng.randrange(5)
        if choice==0:return None
        if choice==1:return bool(rng.randrange(2))
        if choice==2:return rng.randrange(-(1<<63),1<<63)
        if choice==3:return ''.join(rng.choice(alphabet) for _ in range(rng.randrange(7)))
        return []
    if rng.randrange(2):return [sample(d-1) for _ in range(rng.randrange(5))]
    return {str(i)+rng.choice(alphabet):sample(d-1) for i in range(rng.randrange(5))}
for _ in range(96):values.append(sample(5))
for i,value in enumerate(values):
    compact=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    expected=json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False).encode()
    unsorted=json.dumps(value,ensure_ascii=True,sort_keys=False).encode()
    with selected_only():
        result=selected.pretty_canonical(compact);calls['pretty_canonical']+=1
        normalized=selected.canonical_pretty(unsorted);calls['canonical_pretty']+=1
    req(result==expected and normalized==expected,('bounded generated case',i))
    rows.append({'domain':'generated','index':i,'canonical_sha256':sha(compact),'expected_sha256':sha(expected),'actual_sha256':sha(result),'output_bytes':len(result)})
# Direct native ABI canaries. This raw transport is deliberately not the
# general JSON grammar authority; original canonicalizer is independently
# mandatory in the public explicit selected wrapper.
controls=[]
image=selected.native
def raw_call(wire,capacity,work_size,expected_status,expected=None):
    source=ctypes.create_string_buffer(wire)
    before_source=source.raw
    out=ctypes.create_string_buffer(bytes([0xa5])*(max(capacity,1)+16))
    before=out.raw
    work=ctypes.create_string_buffer(bytes([0x5a])*(max(work_size,1)+16))
    w_before=work.raw
    status=image._entry(source,len(wire),out,capacity,work,work_size);calls['raw_entry']+=1
    req(status==expected_status,('raw status',status,expected_status,len(wire),capacity))
    req(source.raw==before_source,'raw source mutated')
    req(work.raw[max(work_size,1):]==w_before[max(work_size,1):],'workspace tail canary')
    if expected is None:
        req(out.raw==before,'transactional negative output mutated')
    else:
        req(out.raw[:len(expected)]==expected and out.raw[len(expected):]==before[len(expected):],'exact success extent and tail')
for value in values[:17]:
    wire=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    expected=json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2).encode()
    raw_call(wire,len(expected),WORKSPACE_BYTES,len(expected),expected)
    raw_call(wire,len(expected)-1,WORKSPACE_BYTES,0xfffffffe)
    controls.append({'kind':'exact-and-one-short-canary','wire_sha256':sha(wire),'output_bytes':len(expected)})
for wire in (b'',b'[]]',b'[}',b'[1,2',b'"abc'+bytes([92]),b'"bad'+bytes([1])+b'"',b'[ 1]',b'{"x":}',b'":',b'"'+bytes([92])+b'u00xx"'):
    # The raw renderer checks structural transport only. Some malformed but
    # structurally balanced forms must be caught by the upstream canonicalizer.
    if wire==b'{"x":}':continue
    raw_call(wire,64,WORKSPACE_BYTES,0xffffffff)
    controls.append({'kind':'structural-negative','wire_sha256':sha(wire)})
raw_call(b'{}',2,WORKSPACE_BYTES-1,0xfffffffd)
controls.append({'kind':'short-workspace'})
raw_call(b'['*130+b']'*130,1000,WORKSPACE_BYTES,0xfffffffe)
controls.append({'kind':'raw-depth-overflow'})
for bad in (b'{"duplicate":0,"duplicate":1}',b'{"x":}',b'[1,]',b'NaN',b'1.25',b'truefalse',b'"\xff"',b'"\\ud800"',b'1 2',b'\xef\xbb\xbfnull',json.dumps(nested(129,0)).encode()):
    with selected_only():
        try:selected.canonical_pretty(bad)
        except (ValueError,OverflowError):pass
        else:raise AssertionError(('canonical invalid input',bad[:64]))
    controls.append({'kind':'original-canonical-admission-negative','wire_sha256':sha(bad)})
for noncanonical in (b'{ "a":1}',b'{"z":1,"a":true}',b'"\\u0061"',b'-0',b'[]\n'):
    with selected_only():
        try:selected.pretty_canonical(noncanonical)
        except ValueError:pass
        else:raise AssertionError(('not canonical',noncanonical))
    controls.append({'kind':'exact-canonical-negative','wire_sha256':sha(noncanonical)})
# Near cap: compact admitted array remains small, expansion is >8 MiB.
large=nested(127,[0]*33000)
wire=json.dumps(large,separators=(',',':')).encode()
expected=json.dumps(large,indent=2).encode()
req(len(expected)>MAX_OUTPUT_BYTES,'actual expanded output beyond cap')
with selected_only():
    canonical=selected.canonical.canonicalize(wire,max_nodes=1<<20,max_depth=128)
req(canonical==wire,'large input native canonical admission')
raw_call(wire,MAX_OUTPUT_BYTES,WORKSPACE_BYTES,0xfffffffe)
controls.append({'kind':'native-output-cap-no-write','canonical_bytes':len(wire),'expanded_reference_bytes':len(expected)})
# Verify every owned mapped image's exact bytes and RX permission.
for image in (selected.native,selected.canonical):
    addr=image._image_address;size=image._image_size
    req(sha(ctypes.string_at(addr,size))==image.image_sha256,'exact live image bytes')
    found=[]
    for row in Path('/proc/self/maps').read_text().splitlines():
        start,end=row.split()[0].split('-')
        if int(start,16)<=addr and addr+size<=int(end,16):found.append(row.split()[1])
    req(len(found)==1 and found[0].startswith('r-x'),'live RX')
selected.check()
report.write_text(json.dumps({'scope':'native compact-admitted integer JSON pretty bytes, no whole object graph serialization','rows':rows,'controls':controls,'calls':dict(calls),'source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','prior_cli_report_sha256':sha(prior.read_bytes()),'candidate_cold_admitted':False,'default_changed':False,'actual_live_RX':True,'selected_host_json_parse_or_format_forbidden':True},sort_keys=True,indent=2)+'\n')
print('exact rows',len(rows),'actual prior',sum(x['domain']=='actual-prior-cli' for x in rows),'controls',len(controls),'calls',dict(calls))
