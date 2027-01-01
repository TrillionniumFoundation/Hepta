from pathlib import Path
import ast, base64, hashlib, json
P=Path(__file__).parent
B=Path('/tmp/hia-v4-final-three-normal-donors-a79e-r1')
def wire(v):return (json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def val(t):return t['structuredContent'] if t.get('structuredContent') is not None else json.loads(''.join(x['text'] for x in t['content'] if x['type']=='text'))
originals=json.loads((B/'EXPORT.TERMINAL_ORIGINALS.json').read_bytes())
read=val(originals['read']); final=bytes.fromhex(read['stdout']['bytes_hex'])
assert read['stdout']['eof'] and read['stdout']['size']==len(final)==445 and read['stderr']['size']==0
(P/'EXPORT.FINAL.json').write_bytes(final)
manifest=json.loads((B/'EXPORT.MANIFEST.json').read_bytes())
files=manifest['files'].copy()
files.update({'EXPORT.json':{'path':'/home/qq/HeptaRuntimeTasks/hia-final-c7-r4-v4-export-a79e-r1/EXPORT.json',**pin((B/'EXPORT.MANIFEST.json').read_bytes())},'REPORT.json':{'path':'/home/qq/HeptaRuntimeTasks/hia-final-c7-r4-v4-export-a79e-r1/metadata/REPORT.json',**pin((B/'EXPORT.REPORT.json').read_bytes())},'FINAL.json':{'path':'/home/qq/HeptaRuntimeTasks/hia-final-c7-r4-v4-export-a79e-r1/FINAL.json',**pin(final)}})
assert len(files)==18
(P/'FILES.json').write_bytes(wire(files))
constants="\nEXPECTED = "+repr({k:{n:v[n] for n in ('bytes','sha256')} for k,v in files.items()})+"\nALLOWED_NAMES = frozenset(EXPECTED)\nPYTHON_PREFIX = Path('/home/alex/HeptaRuntimeTasks/hia-python31410-official-private-transport-a79e-r1/python')\nINBOX = Path('/home/alex/HeptaRuntimeTasks/hia-final-c7-r4-v4-incoming-a79e-r1/incoming')\nINBOX_REPORT = INBOX.parent/'metadata/REPORT.json'\nINBOX_REPORT_PIN = {'bytes':29898,'sha256':'e5c5a02780114b92716fae54cd811cc4bca8c22f03c3402e367aebd85779b67a'}\n"
body=(P/'RECEIVER_BODY.py').read_text()
receiver=body.replace("FIELDS = ",constants+"\nFIELDS = ",1).encode()
ast.parse(receiver);(P/'RECEIVE.py').write_bytes(receiver)
receiver_path='/home/alex/HeptaRuntimeTasks/hia-v4-receive-'+pin(receiver)['sha256'][:16]+'.py'
(P/'RECEIVER_REF.json').write_bytes(wire({'path':receiver_path,**pin(receiver)}))
print(json.dumps({'receiver':pin(receiver),'receiver_path':receiver_path,'files':len(files),'bytes':sum(v['bytes'] for v in files.values())}))
if (P/'SENDER_BODY.py').exists():
    ref={'path':receiver_path,**pin(receiver)}
    snapshot_prefix=Path('/tmp/hia-v4-carrier6068-ssh-ai-a79e-r1/REMOTE_PREFIX.py').read_text()
    snapshot_constants=constants+"\nRECEIVER_REF = "+repr(ref)+"\n"
    observer=snapshot_prefix+snapshot_constants+(P/'REMOTE_OBSERVE_BODY.py').read_text()
    ast.parse(observer);(P/'REMOTE_OBSERVE.py').write_text(observer)
    request=json.loads((B/'EXPORT.REQUEST.json').read_bytes())
    value=json.loads(request['stdin'])
    value.update(root='/home/qq/HeptaRuntimeTasks/hia-final-c7-r4-v4-ssh-stream-a79e-r1',phase='ssh-stream-metadata-only',donors=None,export=None)
    value['stream']={'schema':'hepta.audit.v4-pinned-ssh-complete-stream.v1','receiver':ref,'observer':pin(observer.encode()),'files':files,'inbox_report':{'path':'/home/alex/HeptaRuntimeTasks/hia-final-c7-r4-v4-incoming-a79e-r1/metadata/REPORT.json','bytes':29898,'sha256':'e5c5a02780114b92716fae54cd811cc4bca8c22f03c3402e367aebd85779b67a'},'original_export_job':'1a2d0479923-17916-bd6','original_inbox_job':'1a2d0487fb1-17916-bf0','products':0}
    original_bytes={'request':wire(originals['request']),'start':wire(originals['start']),'status':wire(originals['status']),'stdout':final,'stderr':b''}
    value['stream']['process_originals']={name:base64.b64encode(data).decode() for name,data in original_bytes.items()}
    config=json.loads(Path('/tmp/hia-v4-carrier6068-ssh-ai-a79e-r1/EXPECTED_CONFIG.json').read_bytes())
    extra="\nEXPECTED_INPUT = "+repr(value)+"\nFILES = "+repr(files)+"\nEXPECTED_CONFIG = "+repr(config)+"\nREMOTE_CODE = "+repr(observer)+"\nRECEIVER_REF = "+repr(ref)+"\nREMOTE_PYTHON_PREFIX = Path('/home/alex/HeptaRuntimeTasks/hia-python31410-official-private-transport-a79e-r1/python')\nREMOTE_INBOX = Path('/home/alex/HeptaRuntimeTasks/hia-final-c7-r4-v4-incoming-a79e-r1/incoming')\n"
    sender=(P/'SENDER_BODY.py').read_text().replace('\nSSH=[',extra+'\nSSH=[',1)
    ast.parse(sender);(P/'RUN.py').write_text(sender);(P/'INPUT.json').write_bytes(wire(value))
    request.update(args=['-I','-B','-c',sender],stdin=wire(value).decode(),idempotency_key='hia-final-c7-r4-v4-ssh-stream-a79e-r1')
    (P/'H_REQUEST.json').write_bytes(wire(request))
    print(json.dumps({'sender':pin(sender.encode()),'observer':pin(observer.encode()),'input':pin(wire(value)),'request_bytes':len(wire(request))}))
