"""Verify native MCP projection boundaries using frozen independent Rust wires.
This is component evidence, not release, whole business, or SDK934 qualification.
"""
from pathlib import Path
import argparse,ctypes,hashlib,json,struct,sys,traceback
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.qualify_hia_mcp_line_bom import Image
def sha(raw):return hashlib.sha256(raw).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for field in ('components','reference','probes','output'):ap.add_argument('--'+field,type=Path,required=True)
 ap.add_argument('--catalog',type=Path,default=Path(__file__).resolve().parents[1]/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json')
 a=ap.parse_args();a.output.mkdir(mode=0o700,exist_ok=False)
 report={'schema':'hia.native-mcp-typed-projection-components.v1','passed':False,'production_qualification':False,'sdk934_equivalence_claimed':False,'component_build_sha256':sha((a.components/'report.json').read_bytes()),'probe_report_sha256':sha((a.probes/'report.json').read_bytes()),'stream_cases':[],'diagnostic_cases':[],'valid_value_cases':[],'http_bom_controls':[],'core_strict_controls':[]}
 def save():(a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 try:
  build=json.loads((a.components/'report.json').read_bytes());assert build['passed'] and build['compiler_embedded_unique']
  images={}
  for item in build['images']:
   label=item['name']+'-'+item['version'];path=a.components/(label+'.flat');assert sha(path.read_bytes())==item['image_sha256'];images[label]=Image(path)
  sdk=images['mcp_sdk_request-unchanged'];sw=ctypes.create_string_buffer(32768);so=ctypes.create_string_buffer(160);w=ctypes.create_string_buffer(27263296);o=ctypes.create_string_buffer(16777728);state=27263040
  dw=ctypes.create_string_buffer(33554432);do=ctypes.create_string_buffer(8389120);catalog=sha(a.catalog.read_bytes()).encode()
  cw=ctypes.create_string_buffer(64+262144*56+(8<<20)+16384);co=ctypes.create_string_buffer(8<<20)
  def diagnostic(version,raw,selector):
   ctypes.memset(dw,0,len(dw));ctypes.memset(do,0,len(do));struct.pack_into('<Q',dw,0,(selector<<32)|1);ctypes.memmove(ctypes.addressof(dw)+8,catalog,64)
   status=images['mcp_input_diagnostic-'+version].invoke(raw,do,dw)
   result={'status':status}
   if 0<status<=len(do):result['error']=json.loads(do.raw[:status])
   return result
  def session(image,raw):
   ctypes.memset(sw,0,len(sw));ctypes.memset(so,0,len(so));status=sdk.invoke(raw,so,sw)
   result={'sdk_status':status}
   if status not in (1,160):return result
   struct.pack_into('<Q',w,state+8,status)
   if status==160:ctypes.memmove(ctypes.addressof(w)+state+16,so,160)
   result['sdk_descriptor_sha256']=sha(so.raw)
   value=image.invoke(raw,o,w);result['status']=value
   if 0<value<=len(o):result['reply']=json.loads(o.raw[:value])
   if value==0xffffffeb:result['descriptor']=list(struct.unpack('<11Q',o.raw[8:96]))
   return result
  init=(a.reference/'1107/input.bin').read_bytes().splitlines()[0]
  def started(image):
   ctypes.memset(w,0,len(w));first=session(image,init);assert 'result' in first['reply'],first
  for index in (1107,1109,1111,1112):
   path=a.reference/f'{index:04d}';wire=(path/'input.bin').read_bytes();lines=wire.splitlines();assert len(lines)==3
   raw=lines[1];expected=[json.loads(x) for x in (path/'reference.stdout').read_bytes().splitlines()]
   reqid=json.loads(raw)['id'];selected=[x for x in expected if x.get('id')==reqid];assert len(selected)==1
   row={'index':index,'input_sha256':sha(wire),'frame_sha256':sha(raw),'reference_stdout_sha256':sha((path/'reference.stdout').read_bytes()),'versions':[]}
   for version in ('original','candidate'):
    image=images['mcp_service_session-'+version];started(image);got=session(image,raw)
    row['versions'].append({'version':version,**got})
    if index==1111:
     assert got.get('reply')==selected[0],(index,version,got,selected)
    elif version=='original':
     assert got['reply']['error']=={'code':-32602,'message':'HIA native wire admission refused'},(index,got)
    else:
     assert got.get('status')==0xffffffeb,(index,got)
     span=struct.unpack_from('<Q',so,48)[0];start=(span&16777215)-1;size=((span>>24)&16777215)-start;args=raw[start:start+size]
     desc=got['descriptor'];assert desc[0]==2 and desc[4]==start and desc[5]==size,(index,got,start,size)
     row['argument_span']={'offset':start,'bytes':size,'sha256':sha(args)}
     observed=diagnostic('candidate',args,1);row['diagnostic']=observed
     if index==1109:
      assert observed['status']==0,(index,observed)
      status=images['mcp_canonical-unchanged'].invoke(args,co,cw);assert co.raw[:status]==b'{"section":"manifest"}'
      row['canonical_arguments_sha256']=sha(co.raw[:status]);row['business_reference_comparison_claimed']=False
     else:assert observed.get('error')==selected[0]['error'],(index,observed,selected)
   if index in (1107,1112):
    rw=ctypes.create_string_buffer(27263296);ro=ctypes.create_string_buffer(8192)
    status=images['mcp_request_route-candidate'].invoke(raw,ro,rw);assert status!=88
    row['standalone_strict_route_status']=status
   row['passed']=True;report['stream_cases'].append(row)
  probes=json.loads((a.probes/'report.json').read_bytes());assert probes['passed'] and probes['reference_controller_override'] is False
  for item in probes['rows']:
   raw=(a.probes/item['name']/'arguments.bin').read_bytes();assert sha(raw)==item['arguments_sha256']
   row={'name':item['name'],'input_sha256':sha(raw),'expected_error':item['expected_error'],'observations':[]}
   for selector in (0,1):
    old=diagnostic('original',raw,selector);new=diagnostic('candidate',raw,selector)
    if selector==0:assert new==old,(item['name'],selector,old,new)
    else:assert new.get('error')==item['expected_error'],(item['name'],selector,new,item['expected_error'])
    row['observations'].append({'selector':selector,'original':old,'candidate':new})
   row['passed']=True;report['diagnostic_cases'].append(row)
  valid=[
   ('same-last-value',b'{"section":"manifest","section":"manifest"}'),
   ('invalid-first-valid-last',b'{"section":false,"section":"manifest"}'),
   ('escaped-last-key',b'{"section":"bad","sect\\u0069on":"manifest"}'),
  ]
  for name,raw in valid:
   old=diagnostic('original',raw,1);strict=diagnostic('candidate',raw,0);new=diagnostic('candidate',raw,1)
   assert old['status']==strict['status']==4294967292 and new['status']==0,(name,old,strict,new)
   status=images['mcp_canonical-unchanged'].invoke(raw,co,cw);assert 0<status<=len(co);canonical=co.raw[:status];assert canonical==b'{"section":"manifest"}'
   report['valid_value_cases'].append({'name':name,'input_sha256':sha(raw),'original_raw':old,'candidate_strict':strict,'candidate_raw':new,'canonical_sha256':sha(canonical),'passed':True})
  requests=[
   ('tool',b'{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"hia_describe","arguments":{}}}','HIA native wire admission refused'),
   ('resource',b'{"jsonrpc":"2.0","id":2,"method":"resources/read","params":{"uri":"hia://artifacts/Example"}}','HIA resource wire admission refused'),
  ]
  for name,plain,message in requests:
   for prefixed in (False,True):
    raw=(b'\xef\xbb\xbf' if prefixed else b'')+plain
    for transport in ('mcp_service_session','mcp_http_session_policy'):
     for version in ('original','candidate'):
      image=images[transport+'-'+version];started(image);got=session(image,raw)
      accepted=(not prefixed) or (transport=='mcp_service_session' and version=='candidate')
      if accepted:assert got.get('status')==0xffffffeb,(name,prefixed,transport,version,got)
      else:assert got.get('reply',{}).get('error')=={'code':-32602,'message':message},(name,prefixed,transport,version,got)
      report['http_bom_controls'].append({'name':name,'prefix_bom':prefixed,'transport':transport,'version':version,'actual':got,'passed':True})
  for component in ('json_preflight','json_decode'):
   image=images[component+'-unchanged'];work=ctypes.create_string_buffer(8192);output=ctypes.create_string_buffer(1<<20)
   for name,raw in [('plain',b'{"x":1}'),('duplicate',b'{"x":1,"x":2}'),('escaped-duplicate',b'{"x":1,"\\u0078":2}')]:
    ctypes.memset(work,0,len(work));struct.pack_into('<2Q',work,48,2048,128);status=image.invoke(raw,output,work)
    if name=='plain':assert (status==0 if component=='json_preflight' else 0<status<4294967292)
    else:assert status==(4 if component=='json_preflight' else 4294967292),(component,name,status)
    report['core_strict_controls'].append({'component':component,'name':name,'status':status,'passed':True})
  for image in images.values():assert image.path.read_bytes()==image.raw
  report['passed']=True;save()
  print(json.dumps({'passed':True,'report':str(a.output/'report.json'),'sha256':sha((a.output/'report.json').read_bytes()),'counts':{k:len(report[k]) for k in ('stream_cases','diagnostic_cases','valid_value_cases','http_bom_controls','core_strict_controls')}}),flush=True)
 except BaseException as e:report['error']=repr(e);save();traceback.print_exc();raise
if __name__=='__main__':main()
