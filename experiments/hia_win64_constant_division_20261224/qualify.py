"""Exact v1/v2 cross-ISA finite quotient corpus, independent COFF/PE observation."""
from __future__ import annotations
import hashlib,struct
from experiments.hia_arm64_constant_division_20261224.qualify import values as v1_values
from experiments.hia_arm64_constant_division_v2_20261224.qualify import SPECS as V2_SPECS,values as v2_values
V1_SPECS=((2,'mulhi_shift',1<<63,0),(3,'mulhi_shift',12297829382473034411,1),
          (5,'mulhi_shift',14757395258967641293,2),(10,'mulhi_shift',14757395258967641293,3),(16,'mulhi_shift',1<<63,3))
SPECS=tuple((1,*s) for s in V1_SPECS)+tuple((2,*s) for s in V2_SPECS)


def values(version,d):
 if version==1 and d in tuple(s[0] for s in V1_SPECS):return v1_values()
 if version==2 and d in tuple(s[0] for s in V2_SPECS):return v2_values(d)
 raise ValueError('reviewed exact finite divisor case required')


def corpus(version,d):return b''.join(struct.pack('<QQ',n,n//d) for n in values(version,d))


def expected_header(version,d,text):
 if type(text)is not bytes or len(text)!=(21 if version==1 else 8 if any(s[:2]==(d,'power_shift') for s in V2_SPECS) else 28):raise ValueError('exact reviewed text size')
 return (f'#define VERSION {version}\n#define DIVISOR UINT64_C(0x{d:016x})\n#define CASE_COUNT {len(values(version,d))}\nstatic const unsigned char expected_text[]={{'+','.join(f'0x{n:02x}' for n in text)+'};\n').encode()


def check(ok,why):
 if not ok:raise ValueError(why)


def unpack(data,fmt,at):
 check(0<=at<=len(data)-struct.calcsize(fmt),'bounded PE unpack');return struct.unpack_from(fmt,data,at)


def bind_pe(data,text):
 """Independent exact one-public-export PE final text binding, not a loader proof."""
 check(type(data)is bytes and 128<=len(data)<=32*1024*1024 and data[:2]==b'MZ' and type(text)is bytes and len(text) in (8,21,28),'bounded PE image and reviewed text extent')
 pe=unpack(data,'<I',0x3c)[0];check(pe>=64 and data[pe:pe+4]==b'PE\0\0','PE signature')
 machine,n,_,_,_,osize,flags=unpack(data,'<HHIIIHH',pe+4)
 check(machine==0x8664 and 1<=n<=32 and osize>=240 and flags&2 and not flags&0x2000,'AMD64 PE32+ executable')
 opt=pe+24;check(unpack(data,'<H',opt)[0]==0x20b and unpack(data,'<I',opt+108)[0]>=1,'PE32+ export directory')
 export_rva,export_size=unpack(data,'<II',opt+112);check(export_rva>0 and export_size>=40,'nonempty export directory')
 sections=[]
 for i in range(n):
  name,vs,va,rs,ra,_,_,_,_,ch=unpack(data,'<8sIIIIIIHHI',opt+osize+40*i)
  check(ra<=len(data) and rs<=len(data)-ra,'section file extent');sections.append((name.rstrip(b'\0'),vs,va,rs,ra,ch))
 def locate(rva,size):
  matches=[r for r in sections if r[2]<=rva and rva-r[2]+size<=r[3] and rva-r[2]+size<=max(r[1],r[3])]
  check(len(matches)==1,'exact unique bounded RVA');r=matches[0];return r[4]+rva-r[2],r
 ex,sec=locate(export_rva,export_size);check(sec[5]&0x80000000==0,'nonwritable export table')
 _,_,_,_,_,base,functions,names,ft,nt,ot=unpack(data,'<IIHHIIIIIII',ex)
 check(functions==1 and names==1,'exact sole public function export')
 f,_=locate(ft,4);np,_=locate(nt,4);ordinal,_=locate(ot,2)
 check(unpack(data,'<H',ordinal)[0]==0,'one ordinal')
 name_at,_=locate(unpack(data,'<I',np)[0],7);check(data[name_at:name_at+7]==b'divide\0','exact exported divide symbol')
 rva=unpack(data,'<I',f)[0];check(not export_rva<=rva<export_rva+export_size,'no export forwarder')
 offset,row=locate(rva,len(text));flags=row[5]
 check(row[0]==b'.text' and flags&0x60000000==0x60000000 and flags&0x80000000==0,'nonwritable RX PE text')
 check(data[offset:offset+len(text)]==text,'whole exact original direct text')
 return {'machine':'AMD64','symbol':'divide','rva':rva,'size':len(text),'file_offset':offset,'text_sha256':hashlib.sha256(text).hexdigest(),'pe_sha256':hashlib.sha256(data).hexdigest(),'complete_linked_text_equal':True}


def verify_raw(raw,version,d,text,*,host,pe=None):
 check((host=='native_windows_amd64')==(pe is not None),'native Windows label requires independent PE binding; Linux must not consume one')
 ns=values(version,d);lines=raw.decode('ascii').splitlines()
 check(host in ('linux_cross_abi','native_windows_amd64') and lines[0]==f'HOST {host}','exact host scope')
 check(len(lines)==len(ns)+4,'complete finite output')
 for phase,line in (('before',lines[1]),('after',lines[-2])):
  suffix=f'{len(text)} {text.hex()}'
  expected=f'MAP {phase} {suffix}'+(f' RVA {pe["rva"]:x} MEM_IMAGE PAGE_EXECUTE_READ' if host=='native_windows_amd64' and pe is not None else ' PRIVATE_RX')
  check(line==expected,'complete actual loaded-byte mapping row')
 for i,n in enumerate(ns):check(lines[i+2]==f'ROW {i} {n:016x} {n//d:016x} GPR_RSP_HOME_XMM6_15_DF_MXCSR_X87','exact original independent quotient and actual ABI check row')
 check(lines[-1]==f'PASS {version} {d} {len(ns)} {host}','exact terminal scope')
 return {'host':host,'version':version,'divisor_u64_decimal':str(d),'actual_calls':len(ns),'actual_abi_rows':len(ns),'mapping_rows':2,'raw_sha256':hashlib.sha256(raw).hexdigest(),
         'native_windows_execution_observed':host=='native_windows_amd64','pe_binding_used':pe is not None}
