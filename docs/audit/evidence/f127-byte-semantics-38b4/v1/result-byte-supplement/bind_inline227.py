"""Pure data binding of an actual code span, not private-function attribution."""
from pathlib import Path
import hashlib, json, re, struct, time, traceback

ROOT = Path(__file__).resolve().parent
ACTUAL = Path('/tmp/hia-native-budgeted-projection-001/native-packet-module-v2/inline8724/attempt001')
OUT = ROOT / 'inline8724-byte-binding-001'
EXPECTED = {'03-object0/output.bin': 'a7162c99b29260e4b323e2d57495bf623a437e1d',
 '04-object1/output.bin': '9250910c168c65f4b56890b443f1d2ae137d2f5c',
 '06-inspect/linked-image.elf': '5f6cadc2e92a69654e2e44bad285881c1f266dd8'}

def pin(b):
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(),
      'git_blob': hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}

def physical(p):
    s=p.stat()
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def read(p):
    a=physical(p); b=p.read_bytes(); assert a==physical(p)
    return b,dict(pin(b),path=str(p),physical=a)

def span(b,o,n):
    assert 0<=o<=len(b) and 0<=n<=len(b)-o
    return b[o:o+n]

def string(b,o):
    assert 0<=o<len(b)
    return b[o:b.index(0,o)].decode('ascii')

def header(b,kind):
    h=struct.unpack('<16sHHIQQQIHHHHHH',span(b,0,64))
    assert h[0][:7]==b'\x7fELF\x02\x01\x01' and h[1:4]==(kind,62,1) and h[8]==64
    return h

def object_table(b):
    h=header(b,1); assert h[11]==64 and 0<h[12]<32 and h[13]<h[12]
    sections=[struct.unpack('<IIQQQQIIQQ',span(b,h[6]+i*64,64)) for i in range(h[12])]
    ns=sections[h[13]]; names=span(b,ns[4],ns[5]); rows=[]; symbols=[]; relocs=[]
    for i,s in enumerate(sections):
        span(b,s[4],s[5]); name=string(names,s[0])
        rows.append({'index':i,'name':name,'fields':s})
        if s[1]==2:
            assert s[9]==24 and s[5]%24==0 and s[6]<len(sections)
            q=sections[s[6]]; strings=span(b,q[4],q[5])
            for j,o in enumerate(range(s[4],s[4]+s[5],24)):
                x=struct.unpack('<IBBHQQ',span(b,o,24))
                symbols.append({'index':j,'name':string(strings,x[0]),'info':x[1],
                  'other':x[2],'section':x[3],'value':x[4],'size':x[5]})
        if s[1]==4:
            assert s[9]==24 and s[5]%24==0
            for o in range(s[4],s[4]+s[5],24):
                a,info,addend=struct.unpack('<QQq',span(b,o,24))
                relocs.append({'section':s[7],'offset':a,'symbol':info>>32,'type':info&0xffffffff,'addend':addend})
    texts=[x for x in rows if x['name']=='.text']; assert len(texts)==1
    assert texts[0]['fields'][2]==6
    return {'sections':rows,'text':texts[0],'symbols':symbols,'relocations':relocs}

def main():
    OUT.mkdir(mode=0o700,exist_ok=False)
    result={'schema':'hepta.audit.actual-inline-code-byte-binding.v1','passed':False,
      'started_ns':time.time_ns(),'new_native_calls':0,'new_lean_calls':0,'product_imports':0}
    captured={}; raw={}
    try:
        for rel in (*EXPECTED,'06-inspect/CHILD_RESULT.json','02-frontend1/packet-assembly.hepta','02-frontend1/output.bin'):
            raw[rel],captured[rel]=read(ACTUAL/rel)
            if rel in EXPECTED: assert captured[rel]['git_blob']==EXPECTED[rel]
        lean,captured['HiaF127Decoder.lean']=read(ROOT/'source/formal/HiaF127Decoder.lean')
        assert captured['HiaF127Decoder.lean']['git_blob']=='4224de8059cce9ca4566b32f2de165b2ca75821c'
        body=re.search(rb'def actualBytes : List Nat := \[(.*?)\]',lean,re.S).group(1)
        assert re.fullmatch(rb'[\s,0-9a-fx]+',body)
        code=bytes(int(x.strip(),16) for x in body.split(b',') if x.strip())
        assert len(code)==227 and pin(code)['git_blob']=='a1c23c521c0db4dfc2c2275d04a728d528c7c845'
        inspection=json.loads(raw['06-inspect/CHILD_RESULT.json'])
        assert inspection['success'] and inspection['target_executed'] is False
        linked=raw['06-inspect/linked-image.elf']; assert pin(linked)==inspection['image_pin']
        for i in range(2): assert pin(raw[f'0{3+i}-object{i}/output.bin'])==inspection['objects'][i]
        table=object_table(raw['04-object1/output.bin']); t=table['text']; s=t['fields']
        text=span(raw['04-object1/output.bin'],s[4],s[5]); assert text.count(code)==1
        assert not any(x['section']==t['index'] for x in table['relocations'])
        assert not any('f0004f127' in x['name'] for x in table['symbols'])
        assert linked.count(text)==1 and linked.count(code)==1
        module_offset=linked.index(text); within=text.index(code); offset=module_offset+within
        assert linked[offset:offset+227]==code
        h=header(linked,2); assert h[9]==56 and 0<h[10]<16
        ph=[struct.unpack('<IIQQQQQQ',span(linked,h[5]+i*56,56)) for i in range(h[10])]
        for x in ph: span(linked,x[2],x[5])
        rx=[x for x in ph if x[0]==1 and x[1]&1 and x[2]<=module_offset and module_offset+len(text)<=x[2]+x[5]]
        assert len(rx)==1 and rx[0][1]&2==0
        assert inspection['entry']['rx_begin']<=offset and offset+227<=inspection['entry']['rx_end']
        asm=raw['02-frontend1/packet-assembly.hepta']; fn=re.findall(rb'^fn (\w+)\(',asm,re.M)
        assert len(fn)==64 and fn[-1]==b'f127' and raw['02-frontend1/output.bin'].endswith(asm)
        last=asm[asm.rfind(b'\nfn f127(')+1:]; assert last.startswith(b'fn f127(') and last.endswith(b'end\n')
        result.update(passed=True,code_pin=pin(code),helper_object_table=table,program_headers=ph,
          helper_text_pin=pin(text),helper_text_file_offset=s[4],helper_text_linked_offset=module_offset,
          code_offset_in_helper_text=within,code_object_file_offset=s[4]+within,
          code_linked_file_offset=offset,code_linked_end=offset+227,
          code_virtual_address=rx[0][3]+offset-rx[0][2],entire_helper_text_identical=True,
          matching_code_occurrences=1,helper_text_relocations=0,exported_f127_symbol_present=False,
          source_function_count=len(fn),last_source_function='f127',last_source_definition_pin=pin(last),
          source_function_to_private_offset_proved=False,
          scope='Exact actual linked byte span and full helper text are bound to the prior conditional trace theorems. Private source-function offset attribution and general compiler correctness are not asserted.')
        (OUT/'CODE227.hex').write_text(code.hex()+'\n')
        (OUT/'LAST_SOURCE_DEFINITION.hepta.txt').write_bytes(last)
    except BaseException:
        result['error']=traceback.format_exc()
    finally:
        result['inputs_before']=captured; result['inputs_after']={}
        for name,old in captured.items():
            try:
                _,new=read(Path(old['path'])); result['inputs_after'][name]=new; assert old==new
            except BaseException:
                result['passed']=False; result.setdefault('finally_errors',[]).append(traceback.format_exc())
        result['finished_ns']=time.time_ns()
        (OUT/'RESULT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result.get(k) for k in ['passed','error','code_linked_file_offset','source_function_to_private_offset_proved']}))
    return 0 if result['passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
