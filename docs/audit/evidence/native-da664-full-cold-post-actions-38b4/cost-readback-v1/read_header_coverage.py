"""Pure header-copy coverage from the already validated original encoded journals."""
import hashlib,importlib.util,json,pathlib,struct,time,zipfile,collections
R=pathlib.Path('/tmp/native-da664-resource-read-v1');P=pathlib.Path('/tmp/native-da664-journal-reader-v3/read_journals_diagnostic_v4.py')
spec=importlib.util.spec_from_file_location('forensic_decoder',P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
pins={x['phase']:x['journal'] for x in json.loads((R/'CODEC_COUNTS.json').read_bytes())['rows']}
def one(raw):
 at=0;body=0;header=bytearray();index=0;c=collections.Counter();failed=None
 while at<len(raw):
  size,payload,mode=struct.unpack_from('<3Q',raw,at+8)
  if raw[at:at+8]==b'HIAQAZ03':prior=m.q(raw,at+32);enc=m.q(raw,prior+16)+32;encoded=raw[prior:prior+enc];advance=40
  else:advance=32+payload;encoded=raw[at:at+advance]
  at+=advance;c['physical_chunks']+=1
  if body>=size:body-=size;c['opaque_chunks']+=1;continue
  data=m.decode(encoded);assert len(data)==size;c['materialized_chunks']+=1
  j=0;pending=False;full=0
  while j<size:
   if body:
    n=min(size-j,body);body-=n;j+=n
   else:
    direct=len(header)==0 and size-j>=64
    if not direct and pending:c['candidate_header_copy_calls']+=1;c['candidate_header_copy_bytes']+=64;pending=False
    n=min(size-j,64-len(header));header.extend(data[j:j+n]);j+=n;c['original_header_copy_calls']+=1;c['original_header_copy_bytes']+=n
    if not direct:c['candidate_header_copy_calls']+=1;c['candidate_header_copy_bytes']+=n
    if len(header)==64:
     h=struct.unpack('<8Q',header)
     valid=header[:8]==b'HIAQJL01' and h[1]==index and 1<=h[2]<=17 and h[3]<=4096 and h[4]<=128 and h[5]<=1048576 and h[6]<=9223372036853726207 and h[7]==0
     if direct:full+=1;c['direct_complete_headers']+=1
     if not valid:
      failed={'index':index,'qwords':h}
      if direct:c['candidate_header_copy_calls']+=1;c['candidate_header_copy_bytes']+=64;pending=False
      break
     body=h[4]*8+h[5]+h[6];index+=1;header.clear()
     if direct:pending=True
  if pending:c['candidate_header_copy_calls']+=1;c['candidate_header_copy_bytes']+=64
  if full>=2:c['chunks_with_multiple_direct_headers']+=1
  if failed:break
 return {'counts':dict(c),'complete_zero_status_records':index,'first_invalid_header':failed,'header_partial_bytes':len(header),'body_remaining':body,'analysis_stops_at_first_original_rejection':True}
rows=[];start=time.monotonic()
with zipfile.ZipFile(m.ARCHIVE) as z:
 for phase,pin in sorted(pins.items()):
  raw=z.read('chain/cold/qualification/'+phase+'/evidence.hiaqj');assert m.pin(raw)==pin
  r=one(raw)|{'phase':phase,'journal':pin};rows.append(r);print(phase,r['counts'].get('chunks_with_multiple_direct_headers',0),r['counts']['original_header_copy_calls']-r['counts']['candidate_header_copy_calls'],flush=True)
out={'schema':'hepta.original-cold-header-copy-coverage.v1','rows':rows,'encoded_validation_input':m.pin((R/'CODEC_COUNTS.json').read_bytes()),'data_reader_only':True,'product_execution':False,'whole_cold_qualification':False,'seconds':time.monotonic()-start}
b=(json.dumps(out,indent=2,sort_keys=True)+'\n').encode();(R/'HEADER_COVERAGE.json').write_bytes(b);print(json.dumps({'result':m.pin(b),'seconds':out['seconds']}))
