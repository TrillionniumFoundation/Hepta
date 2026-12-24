#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Exact transport bounds, actual session ceiling, independent wrong-source proof."""
import argparse,base64,hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
D=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
canonical=lambda x:json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode('ascii')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('source-root','solver-root','scratch-root','transcript','output'):
        p.add_argument('--'+k,required=True,type=Path)
    a=p.parse_args();assert sys.flags.isolated and sys.dont_write_bytecode
    path=D/'mcp_stdio_adapter.py';spec=importlib.util.spec_from_file_location('dedicated_mcp',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    # Test the exact real response writer, including JSON-RPC overhead/newline.
    envelope={'jsonrpc':'2.0','id':0,'result':{'text':''}}
    length=len(canonical(envelope))+1
    envelope['result']['text']='x'*(m.MAX_RESPONSE-length)
    assert len(m.encode_reply(envelope))==65536
    envelope['result']['text']+='x'
    try:m.encode_reply(envelope);raise AssertionError('over-bound response accepted')
    except m.Fault as f:assert f.code==-32603
    args=[sys.executable,'-I','-B',str(path),'--profile',m.PROFILE,'--worker',str(D/'worker.py'),'--catalog',str(D/'catalog.json'),
        '--source-root',str(a.source_root),'--solver-root',str(a.solver_root),'--scratch-root',str(a.scratch_root),
        '--expected-adapter-sha256',sha(path.read_bytes()),'--expected-worker-sha256',m.WORKER_SHA,
        '--expected-catalog-sha256',m.CATALOG_SHA,'--expected-backend-sha256',m.BACKEND_SHA]
    proc=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    def invoke(msg,notify=False,padding=0):
        raw=canonical(msg)+b' '*padding+b'\n';proc.stdin.write(raw);proc.stdin.flush()
        if notify:return None
        out=proc.stdout.readline();assert len(out)<=65536
        return json.loads(out),len(raw),sha(raw),sha(out)
    def req(i,method,params={}):return {'jsonrpc':'2.0','id':i,'method':method,'params':params}
    assert invoke(req(0,'initialize',{'protocolVersion':m.VERSION,'clientInfo':{'name':'boundary','version':'1'},'capabilities':{}}))[0]['result']['protocolVersion']==m.VERSION
    invoke({'jsonrpc':'2.0','method':'notifications/initialized'},notify=True)
    # Exactly max input bytes (new line counted), with legal trailing JSON
    # whitespace. The server must not truncate or split the frame.
    ping=req(1,'ping');resp,size,_,_=invoke(ping,padding=m.MAX_LINE-len(canonical(ping))-1)
    assert resp['result']=={} and size==1048576
    transcript=json.loads(a.transcript.read_bytes());fixtures=json.loads((D/'fixtures.json').read_bytes())['rows']
    obj=None
    for row in transcript:
        r=json.loads(base64.b64decode(row['response_base64']));s=r.get('result',{}).get('structuredContent',{}).get('result')
        if s and s.get('artifact_sha256')==fixtures[0]['artifact_sha256'] and s.get('object_base64'):obj=s['object_base64'];break
    assert obj
    bad={'catalog_sha256':m.CATALOG_SHA,'target':'x86_64-linux-gnu','core_asm':fixtures[1]['core_asm'],
         'plan_schema':fixtures[1]['wire']['schema'],'object_base64':obj}
    verify=req(2,'tools/call',{'name':'hia_constant_plan_verify','arguments':bad})
    # Actual valid-shape wrong-Core supplied object through local stdio MCP;
    # original independent solver returns a counterexample.
    r,_,inp,out=invoke(verify);envelope=r['result']['structuredContent'];proof=envelope['result']
    assert r['result']['isError'] is True and envelope['status']=='rejected' and proof['ok'] is False
    assert proof['obligations'][-1]['result']=='sat' and proof['obligations'][-1]['counterexample']=='2'
    assert proof['object_base64'] is None and not proof['publication_performed']
    counter={'input_sha256':inp,'output_sha256':out,'proof_sha256':proof['proof_sha256'],'counterexample':'2'}
    for ident in range(3,256):
        assert invoke(req(ident,'ping'))[0]['result']=={}
    assert invoke(req(256,'ping'))[0]['error']['code']==-32600
    proc.stdin.close();assert proc.wait(timeout=45)==0 and not proc.stdout.read() and not proc.stderr.read()
    # Exact transport refuses incomplete frames at EOF and startup ambient
    # owner or nonselected profile. No caller configurable network route.
    bad=subprocess.run(args,input=b'{"jsonrpc":"2.0","id":1,"method":"ping"}',capture_output=True,timeout=45)
    assert bad.returncode==2 and json.loads(bad.stdout)['error']['code']==-32700 and not bad.stderr
    env={**os.environ,'HEPTA_HIA_NATIVE_OWNER_MANIFEST':''}
    bad=subprocess.run(args,input=b'',capture_output=True,timeout=45,env=env)
    assert bad.returncode==2 and not bad.stdout
    altered=list(args);altered[altered.index('--profile')+1]='ordinary-or-default'
    bad=subprocess.run(altered,input=b'',capture_output=True,timeout=45)
    assert bad.returncode==2 and not bad.stdout
    assert not list(a.scratch_root.iterdir())
    result={'response_bound_exact_bytes':65536,'response_bound_plus_one_refused':True,'actual_max_frame_bytes':size,
      'actual_unique_request_limit':256,'actual_request_257_refused':True,'unterminated_frame_refused':True,
      'ambient_empty_native_owner_refused':True,'unselected_profile_refused':True,'counterexample':counter,
      'scratch_empty':True,'adapter_sha256':sha(path.read_bytes()),'original_transcript_sha256':sha(a.transcript.read_bytes())}
    a.output.write_bytes(canonical(result));print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
