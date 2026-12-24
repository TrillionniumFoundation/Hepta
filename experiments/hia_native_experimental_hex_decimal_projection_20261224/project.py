"""Explicit experimental authoring projection only: hex lexeme -> native decimal bytes -> ordinary decimal source.
This tool never registers a syntax or emits target machine code.
"""
from pathlib import Path
import ctypes,hashlib,json
from hepta.hia_agent_assembly import assemble_program_with_map
sha=lambda b:hashlib.sha256(b).hexdigest()
def req(x,m):
 if not x:raise ValueError(m)
def native_exports(path):
 lib=ctypes.CDLL(str(Path(path).resolve()));start=lib.hex_start;step=lib.hex_step;finish=lib.hex_finish;render=lib.decimal_render;start.argtypes=[ctypes.c_uint64]*2;start.restype=ctypes.c_uint64;step.argtypes=[ctypes.c_uint64]*5;step.restype=ctypes.c_uint64;finish.argtypes=[ctypes.c_uint64]*4;finish.restype=ctypes.c_uint64;render.argtypes=[ctypes.c_uint64]*4;render.restype=ctypes.c_uint64;return lib,start,step,finish,render

def lex_native(width,lex,start,step,finish,counts):
 meta=start(10,width);counts['hex_start']+=1;req(meta==width*256+1,'actual native hex author width init');value=0;trace=[]
 for off,b in enumerate(lex):
  req((meta&255)==off+1,'actual native hex author raw lexeme byte offset');nm=step(10,meta,value,b,0);counts['hex_step']+=1
  if not nm:trace.append({'offset':off,'byte':b,'prior_meta':meta,'prior_value':value,'actual_meta':0,'refused':True});return {'accepted':False,'refused_offset':off,'trace':trace,'meta':0,'value':0}
  nv=step(10,meta,value,b,1);counts['hex_step']+=1;req(nm==meta+1,'actual consumed exactly one author byte');trace.append({'offset':off,'byte':b,'prior_meta':meta,'prior_value':value,'actual_meta':nm,'actual_value':nv});meta,value=nm,nv
 fm=finish(10,meta,value,0);counts['hex_finish']+=1
 if not fm:return {'accepted':False,'refused_offset':len(lex),'trace':trace,'meta':0,'value':0}
 fv=finish(10,meta,value,1);counts['hex_finish']+=1;req(fm==meta and fv==value,'actual native terminal lexed value');return {'accepted':True,'refused_offset':None,'trace':trace,'meta':meta,'value':value}

def decimal_native(width,value,render,counts):
 length=render(10,width,value,32)-1;counts['decimal_render']+=1;req(1<=length<=20,'actual native decimal digit count');records=[]
 for i in range(length):
  b=render(10,width,value,i);counts['decimal_render']+=1;req(48<=b<=57,'actual native decimal ASCII byte');records.append((i,b))
 data=bytes(b for i,b in records);return data,{'native_decimal_length':length,'native_decimal_digit_receipts':records}

def fixture(width,fmt,literal):
 prefix=(f'hia-asm.{fmt} hepta.hia.program.v8 numeric_probe\nexports(numeric)\nfn numeric() -> (u{width}) effects() entry(entry)\nblock entry()\n  v:u{width} = const'+('() {"value":' if fmt=='v1' else ' ')).encode();suffix=(b'}' if fmt=='v1' else b'')+b'\n  ret(v)\nend\n';return prefix+literal+suffix,len(prefix),len(prefix)+len(literal)
def ordinary(raw,bs,be):
 try:
  c,m=assemble_program_with_map(raw);v=c.as_dict()['functions'][0]['blocks'][0]['ops'][0]['attrs']['value'];attrs=[z for z in m['nodes'] if z['path']=='/functions/0/blocks/0/ops/0/attrs'];req(len(attrs)==1 and attrs[0]['byte_start']<=bs<=be<=attrs[0]['byte_end'],'ordinary exact source map span covers projected literal');return {'accepted':True,'core_sha256':c.sha256,'actual_value':v,'source_sha256':m['source_sha256'],'attribute_span':attrs[0]}
 except ValueError as e:return {'accepted':False,'error':str(e).split('\n')[0],'code':getattr(e,'code',None)}
def project(width,lex,lib,counts):
 """Explicit author document, raw byte span, native value and projected decimal source.
 Host never converts numeric value to source digits; collects actual native renderer output.
 """
 _,start,step,finish,render=lib;author_prefix=f'hex-author.v1 u{width} '.encode();author=author_prefix+lex;start_offset=len(author_prefix);end=len(author);parsed=lex_native(width,lex,start,step,finish,counts);orig=[]
 for fmt in ('v1','v2'):
  raw,bs,be=fixture(width,fmt,lex);orig.append({'form':fmt,'raw_hex_source_sha256':sha(raw),'raw_hex_literal_span':[bs,be],'ordinary_raw_hex':ordinary(raw,bs,be)})
 row={'width':width,'explicit_author_document_sha256':sha(author),'explicit_author_literal_span':[start_offset,end],'raw_author_lexeme_hex_bytes':lex.hex(),'native_hex':parsed,'ordinary_unprojected_raw_forms':orig,'experimental_hex_not_ordinary_syntax':True}
 if not parsed['accepted']:
  row['native_absolute_author_refusal_offset']=start_offset+parsed['refused_offset'];row['projected_sources']=[];return row
 dec,dr=decimal_native(width,parsed['value'],render,counts);row['actual_native_decimal_bytes']=dec.decode('ascii');row['native_decimal_renderer']=dr;row['projected_sources']=[]
 for fmt in ('v1','v2'):
  raw,bs,be=fixture(width,fmt,dec);ad=ordinary(raw,bs,be);req(ad['accepted'] and ad['actual_value']==parsed['value'],'unchanged ordinary Core validates actual native projected decimal source');row['projected_sources'].append({'form':fmt,'projected_source_sha256':sha(raw),'projected_literal_span':[bs,be],'native_decimal_span_to_original_author_lexeme':{'from':[start_offset,end],'to':[bs,be]},'ordinary_projected':ad})
 return row
