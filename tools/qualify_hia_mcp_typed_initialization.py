from pathlib import Path
import sys,json,hashlib,subprocess,ctypes,struct,time,traceback
import argparse
ap=argparse.ArgumentParser(description='Execute actual compiled MCP typed initialization components against frozen Rust wires.')
ap.add_argument('--components',type=Path,required=True);ap.add_argument('--reference',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args();components=a.components;reference=a.reference;out=a.output;out.mkdir(mode=0o700,exist_ok=False)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.qualify_hia_mcp_line_bom import Image
from tools import generate_hia_mcp_http_session_policy as http
sha=lambda b:hashlib.sha256(b).hexdigest()
report={'schema':'hia.isolated-native-mcp-typed-init-sequence.v2','passed':False,'production_qualification':False,'component_build_sha256':sha((components/'report.json').read_bytes()),'rows':[],'http_controls':[]}
def save():(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
try:
 build=json.loads((components/'report.json').read_bytes());assert build['passed']
 images={}
 for item in build['images']:
  label=item['name']+'-'+item['version'];p=components/(label+'.flat');assert sha(p.read_bytes())==item['image_sha256'];images[label]=Image(p)
 sdk=images['mcp_sdk_request-unchanged'];sw=ctypes.create_string_buffer(32768);so=ctypes.create_string_buffer(160);w=ctypes.create_string_buffer(27263296);o=ctypes.create_string_buffer(16777728)
 state=27263040
 for index in (768,769,770,844,845,846):
  ref=reference/f'{index:04d}';raw=(ref/'input.bin').read_bytes()
  expected=[json.loads(line) for line in (ref/'reference.stdout').read_bytes().splitlines() if line]
  ctypes.memset(sw,0,len(sw));ctypes.memset(so,0,len(so));sdkstatus=sdk.invoke(raw,so,sw)
  (out/(str(index)+'.input.bin')).write_bytes(raw)
  row={'index':index,'input_sha256':sha(raw),'reference_stdout_sha256':sha((ref/'reference.stdout').read_bytes()),'reference_responses':expected,'sdk_status':sdkstatus,'components':[]}
  valid=bool(expected and 'result' in expected[0])
  assert sdkstatus in (0,1,160),(index,sdkstatus,expected)
  for transport in ('mcp_service_session','mcp_http_session_policy'):
   for version in ('original','candidate'):
    if sdkstatus!=160:
     assert not expected,(index,sdkstatus,expected)
     continue
    ctypes.memset(w,0,len(w));struct.pack_into('<Q',w,state+8,sdkstatus);ctypes.memmove(ctypes.addressof(w)+state+16,so,160)
    status=images[transport+'-'+version].invoke(raw,o,w);assert 0<status<=len(o),(index,transport,version,status)
    replybytes=o.raw[:status];reply=json.loads(replybytes)
    entry={'transport':transport,'version':version,'status':status,'reply':reply,'reply_sha256':sha(replybytes)}
    if not valid:
     assert expected==[reply],(index,transport,version,reply,expected)
    elif version=='candidate':
     expected_result={'protocolVersion':expected[0]['result']['protocolVersion'],'capabilities':{'tools':{},'resources':{}},'serverInfo':{'name':'hepta-hia','version':'1'}}
     if transport=='mcp_http_session_policy':expected_result={'protocolVersion':expected[0]['result']['protocolVersion'],'capabilities':http.CAPABILITIES,'serverInfo':http.SERVER_INFO,'instructions':http.INSTRUCTIONS}
     assert reply=={'jsonrpc':'2.0','id':expected[0]['id'],'result':expected_result},(index,transport,reply)
    else:assert reply['error']=={'code':-32602,'message':'HIA wire negotiation refused'},(index,transport,reply)
    row['components'].append(entry)
  row['passed']=True;report['rows'].append(row)
 # HTTP retains its original strict no-BOM entry even though line transport now accepts one BOM.
 raw=(reference/'1056/input.bin').read_bytes().splitlines()[0]
 assert raw.startswith(b'\xef\xbb\xbf')
 for prefix in (False,True):
  value=raw if prefix else raw[3:]
  ctypes.memset(sw,0,len(sw));ctypes.memset(so,0,len(so));sdkstatus=sdk.invoke(value,so,sw);assert sdkstatus==160
  for version in ('original','candidate'):
   ctypes.memset(w,0,len(w));struct.pack_into('<Q',w,state+8,160);ctypes.memmove(ctypes.addressof(w)+state+16,so,160)
   status=images['mcp_http_session_policy-'+version].invoke(value,o,w);assert 0<status<=len(o);reply=json.loads(o.raw[:status])
   assert ('result' in reply)==(not prefix),(version,prefix,reply)
   report['http_controls'].append({'version':version,'prefix_bom':prefix,'input_sha256':sha(value),'status':status,'reply':reply,'passed':True})
 report['passed']=True;save();print(json.dumps({'passed':True,'rows':len(report['rows']),'http_controls':len(report['http_controls']),'report':str(out/'report.json'),'sha256':sha((out/'report.json').read_bytes())}),flush=True)
except BaseException as e:report['error']=repr(e);save();traceback.print_exc();raise
