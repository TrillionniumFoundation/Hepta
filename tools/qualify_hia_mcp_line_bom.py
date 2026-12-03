"""Execute real B3-compiled MCP components with immutable raw-wire controls.
This is isolated component evidence; it does not promote a release.
"""
from pathlib import Path
import argparse,ctypes,hashlib,json,mmap,struct,sys
def sha(raw):return hashlib.sha256(raw).hexdigest()
class Image:
 def __init__(self,path):
  self.path=Path(path);self.raw=self.path.read_bytes()
  self.memory=mmap.mmap(-1,len(self.raw),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC)
  self.memory.write(self.raw)
  self.entry=ctypes.CFUNCTYPE(ctypes.c_uint32,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t)(ctypes.addressof(ctypes.c_ubyte.from_buffer(self.memory)))
 def invoke(self,raw,output,workspace):
  inp=ctypes.create_string_buffer(raw,max(1,len(raw)))
  status=self.entry(inp,len(raw),output,len(output),workspace,len(workspace))
  assert inp.raw[:len(raw)]==raw,'raw input mutated'
  return status
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--components',type=Path,required=True);ap.add_argument('--reference',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
 a=ap.parse_args();a.output.mkdir(mode=0o700,exist_ok=False)
 build=json.loads((a.components/'report.json').read_bytes());assert build['passed'] and build['compiler_embedded_unique']
 images={}
 for item in build['images']:
  name=item['name']+'-'+item['version'];p=a.components/(name+'.flat')
  assert sha(p.read_bytes())==item['image_sha256'];images[name]=Image(p)
 init=(a.reference/'1056/input.bin').read_bytes().splitlines()[0]
 assert init.startswith(b'\xef\xbb\xbf');plain=init[3:];bom=b'\xef\xbb\xbf'
 variants=[
  ('plain',plain,True),('prefix-bom',init,True),('prefix-bom-whitespace',bom+b' \t'+plain,True),
  ('leading-whitespace',b' \t'+plain,True),('empty',b'',False),('only-bom',bom,False),
  ('repeated-bom',bom+bom+plain,False),('truncated-one',b'\xef',False),('truncated-two',b'\xef\xbb',False),
  ('truncated-prefix-one',b'\xef'+plain,False),('truncated-prefix-two',b'\xef\xbb'+plain,False),
  ('bom-after-space',b' '+bom+plain,False),('embedded-before-key',plain[:1]+bom+plain[1:],False),
  ('embedded-after-object',plain+bom,False),
  ('bom-character-inside-string',plain.replace(b'"init"',b'"in'+bom+b'it"',1),True)]
 for name,raw,_ in variants:(a.output/(name+'.input.bin')).write_bytes(raw)
 rows=[];workspace=ctypes.create_string_buffer(27263296);out=ctypes.create_string_buffer(8192)
 for version in ('original','candidate'):
  for component,accepted_status in [('mcp_request_route',88),('mcp_negotiation',112)]:
   image=images[component+'-'+version]
   for name,raw,valid in variants:
    ctypes.memset(workspace,0,len(workspace));ctypes.memset(out,0,len(out))
    result=image.invoke(raw,out,workspace)
    expected=valid and (version=='candidate' or not raw.startswith(bom))
    assert (result==accepted_status)==expected,(version,component,name,result,expected)
    rows.append({'kind':'route-negotiation','version':version,'component':component,'name':name,'input_sha256':sha(raw),'status':result,'accepted':result==accepted_status,'passed':True})
 sdk=images['mcp_sdk_request-unchanged'];sdk_work=ctypes.create_string_buffer(32768);sdk_out=ctypes.create_string_buffer(160)
 session_output=ctypes.create_string_buffer(16777728);state_offset=27263040;sdk_offset=state_offset+16
 def session_step(image,raw):
  ctypes.memset(sdk_work,0,len(sdk_work));ctypes.memset(sdk_out,0,len(sdk_out))
  sdk_status=sdk.invoke(raw,sdk_out,sdk_work)
  if sdk_status not in (1,160):return {'sdk_status':sdk_status,'session_called':False}
  struct.pack_into('<Q',workspace,state_offset+8,sdk_status)
  if sdk_status==160:ctypes.memmove(ctypes.addressof(workspace)+sdk_offset,sdk_out,160)
  result=image.invoke(raw,session_output,workspace)
  item={'sdk_status':sdk_status,'session_called':True,'status':result}
  if 0<result<=len(session_output):
   reply=session_output.raw[:result];item['reply']=json.loads(reply);item['reply_sha256']=sha(reply)
  return item
 ping=b'{"jsonrpc":"2.0","id":"ping","method":"ping"}'
 for version in ('original','candidate'):
  image=images['mcp_service_session-'+version]
  for name,raw,valid in variants:
   ctypes.memset(workspace,0,len(workspace));result=session_step(image,raw)
   if valid:
    assert result['sdk_status']==160 and result['session_called']
    expected=version=='candidate' or not raw.startswith(bom)
    assert ('result' in result['reply'])==expected,(version,name,result)
    if expected:
     second=session_step(image,ping);assert second['reply']=={'jsonrpc':'2.0','id':'ping','result':{}},(version,name,second)
     result['next_ping']=second
    else:assert result['reply']['error']['code']==-32602,(version,name,result)
   else:assert result['sdk_status']==0 and result['session_called'] is False,(version,name,result)
   rows.append({'kind':'session','version':version,'name':name,'input_sha256':sha(raw),'actual':result,'passed':True})
 # A U+FEFF character in a quoted string remains ordinary JSON data.  Only
 # out-of-string token placement and extra BOM prefixes are malformed.
 calls=[
  b'{"jsonrpc":"2.0","id":"wire\\u0031","method":"tools/call","params":{"name":"hia_describe","arguments": { "x" : 1 }}}',
  b'{"jsonrpc":"2.0","id":-9007199254740991,"method":"tools/call","params":{"name":"hia_describe","arguments":{"text":"a'+bom+b'b"}}}',
 ]
 span_records=[]
 for raw_plain in calls:
  for raw in (raw_plain,bom+raw_plain):
   ctypes.memset(workspace,0,len(workspace));r=images['mcp_request_route-candidate'].invoke(raw,out,workspace);assert r==88,r
   words=struct.unpack('<8s10Q',out.raw[:88]);magic,role,kind,id_at,id_n,params_at,params_n,tool,arg_at,arg_n,decision=words
   assert magic==b'HIAMCP01' and role==5 and decision==0 and tool>0,words
   ctypes.memset(workspace,0,len(workspace))
   got=session_step(images['mcp_service_session-candidate'],init);assert 'result' in got['reply']
   got=session_step(images['mcp_service_session-candidate'],raw);assert got['status']==0xffffffeb,got
   sw=struct.unpack('<8s11Q',session_output.raw[:96]);smagic,action,sid_at,sid_n,stool,sarg_at,sarg_n,modern,sparams_at,sparams_n,idnumber,idkind=sw
   assert smagic==b'HIAMSQ01' and action==2
   assert (sid_at,sid_n,sarg_at,sarg_n,sparams_at,sparams_n)==(id_at,id_n,arg_at,arg_n,params_at,params_n),(words,sw)
   spans={key:{'offset':at,'bytes':n,'hex':raw[at:at+n].hex()} for key,at,n in [('id',id_at,id_n),('params',params_at,params_n),('arguments',arg_at,arg_n)]}
   for at,n in ((id_at,id_n),(params_at,params_n),(arg_at,arg_n)):assert n>0 and at+n<=len(raw)
   span_records.append({'input_sha256':sha(raw),'prefix_bytes':3 if raw.startswith(bom) else 0,'spans':spans,'passed':True})
 for offset in (0,2):
  x,y=span_records[offset:offset+2]
  for key in x['spans']:
   assert y['spans'][key]['offset']==x['spans'][key]['offset']+3
   assert y['spans'][key]['bytes']==x['spans'][key]['bytes']
   assert y['spans'][key]['hex']==x['spans'][key]['hex']
 # Explicit original generic JSON ABI controls: no new acceptance outside MCP.
 core=[]
 for component in ('json_preflight','json_decode'):
  image=images[component+'-unchanged'];cw=ctypes.create_string_buffer(8192);co=ctypes.create_string_buffer(1<<20)
  for name,raw in [('plain',plain),('prefix-bom',init),('repeated-bom',bom+init),('embedded-before-key',plain[:1]+bom+plain[1:])]:
   ctypes.memset(cw,0,len(cw));struct.pack_into('<2Q',cw,48,2048,128)
   r=image.invoke(raw,co,cw);accepted=(r==0) if component=='json_preflight' else (0<r<0xfffffffc)
   assert accepted==(name=='plain'),(component,name,r)
   core.append({'component':component,'name':name,'status':r,'accepted':accepted,'passed':True})
 for image in images.values():assert image.path.read_bytes()==image.raw
 report={'schema':'hia.isolated-native-mcp-bom-byte-tests.v1','passed':True,'production_qualification':False,'compiler_sha256':build['compiler_sha256'],'component_build_sha256':sha((a.components/'report.json').read_bytes()),'variant_count':len(variants),'rows':rows,'span_cases':span_records,'core_strict_controls':core,'semantic_scope':'One exact BOM at raw byte offset zero per line; original raw offsets retained; BOM characters within JSON strings stay ordinary data; generic Core JSON unchanged.'}
 target=a.output/'report.json';target.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'passed':True,'path':str(target),'sha256':sha(target.read_bytes()),'observations':len(rows),'span_cases':len(span_records),'core_controls':len(core)}),flush=True)
if __name__=='__main__':main()
