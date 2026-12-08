"""Development reference for a HIA-owned, import-free Darwin executable envelope.
This author is not a native qualification or an installed compiler."""
from pathlib import Path
import hashlib,json,os,platform,resource,struct,subprocess,time
ROOT=Path("/Users/qianqi/hia-aarch64-compact-24a982-20261207")
OUT=ROOT/"independent-linker-reference-v1"
PAGE=16384
BASE=0x100000000
IDENT=b"hia.native.darwin.compact\0"
def align(n,a):return (n+a-1)&-a
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def envelope(code):
 assert code and len(code)%4==0
 textsize=align(PAGE+len(code),PAGE)
 slots=(textsize+4095)//4096
 hash_offset=align(88+len(IDENT),8)
 cdsize=hash_offset+slots*32
 sigsize=20+cdsize
 commands=[]
 def segment(name,vm,vs,fo,fs,prot,sections=b""):
  return struct.pack("<II16sQQQQiiII",0x19,72+len(sections),name,vm,vs,fo,fs,prot,prot,len(sections)//80,0)+sections
 commands.append(segment(b"__PAGEZERO",0,BASE,0,0,0))
 section=struct.pack("<16s16sQQIIIIIIII",b"__text",b"__TEXT",BASE+PAGE,len(code),PAGE,2,0,0,0x80000400,0,0,0)
 assert len(section)==80
 commands.append(segment(b"__TEXT",BASE,textsize,0,textsize,5,section))
 commands.append(segment(b"__LINKEDIT",BASE+textsize,align(sigsize,PAGE),textsize,sigsize,1))
 dyld=b"/usr/lib/dyld\0";dsize=align(12+len(dyld),8)
 commands.append(struct.pack("<III",0xe,dsize,12)+dyld+bytes(dsize-12-len(dyld)))
 lib=b"/usr/lib/libSystem.B.dylib\0";lsize=align(24+len(lib),8)
 commands.append(struct.pack("<6I",0xc,lsize,24,0,0x10000,0x10000)+lib+bytes(lsize-24-len(lib)))
 commands.append(struct.pack("<6I",0x32,24,1,0xb0000,0xb0000,0))
 commands.append(struct.pack("<IIQQ",0x80000028,24,PAGE,0))
 commands.append(struct.pack("<4I",0x1d,16,textsize,sigsize))
 joined=b"".join(commands)
 header=struct.pack("<8I",0xfeedfacf,0x100000c,0,2,len(commands),len(joined),0x200085,0)+joined
 assert len(header)<PAGE
 body=header+bytes(PAGE-len(header))+code+bytes(textsize-PAGE-len(code))
 cd=struct.pack(">9I4B4I4Q",0xfade0c02,cdsize,0x20400,0x20002,hash_offset,88,0,slots,textsize,32,2,0,12,0,0,0,0,0,0,textsize,1)
 assert len(cd)==88
 cd+=IDENT+bytes(hash_offset-88-len(IDENT))
 cd+=b"".join(hashlib.sha256(body[i:i+4096]).digest() for i in range(0,textsize,4096))
 assert len(cd)==cdsize
 signature=struct.pack(">5I",0xfade0cc0,sigsize,1,0,20)+cd
 assert len(signature)==sigsize
 return body+signature,{"text_bytes":textsize,"code_bytes":len(code),"entry_offset":PAGE,"signature_bytes":sigsize,"signature_offset":textsize,"code_directory":pin(cd),"code_slots":slots,"code_signature_page_bytes":4096,"vm_page_bytes":PAGE,"load_commands":len(commands),"load_command_bytes":len(joined),"write_execute_segments":0}
def limits():
 resource.setrlimit(resource.RLIMIT_CPU,(2,2));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_FSIZE,(16777216,16777216));resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
def main():
 assert platform.system()=="Darwin" and platform.machine()=="arm64"
 assert not OUT.exists();OUT.mkdir()
 # Complete instructions: MOVZ x0,7; MOVZ x16,1; SVC #0x80; BRK #0.
 code=struct.pack("<4I",0xd28000e0,0xd2800030,0xd4001001,0xd4200000)
 raw,layout=envelope(code)
 target=OUT/"exit-seven";target.write_bytes(raw);target.chmod(0o500)
 rows=[]
 for name,argv,expected in (
 ("codesign-display",["/usr/bin/codesign","--display","--verbose=4",str(target)],0),
 ("codesign-verify",["/usr/bin/codesign","--verify","--strict","--verbose=4",str(target)],0),
 ("execute",[str(target)],7)):
  start=time.monotonic();run=subprocess.run(argv,capture_output=True,timeout=20,preexec_fn=limits)
  (OUT/(name+".stdout")).write_bytes(run.stdout);(OUT/(name+".stderr")).write_bytes(run.stderr)
  row={"name":name,"argv":argv,"returncode":run.returncode,"expected_returncode":expected,"stdout":pin(run.stdout),"stderr":pin(run.stderr),"seconds":time.monotonic()-start}
  rows.append(row);(OUT/"progress.json").write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n")
  assert run.returncode==expected,(name,run.returncode,run.stderr.decode(errors="replace"))
  assert target.read_bytes()==raw,"external validator changed image"
 result={"schema":"hepta.hia.darwin-import-free-executable-reference.v1","status":"PASS","layout":layout,"image":pin(raw),"provider":"Python author with SHA-256 reference; validation-only system codesign and actual Darwin loader","native_hia_linker_qualified":False,"whole_delivery_qualified":False,"rows":rows}
 (OUT/"REPORT.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
 print(json.dumps(result),flush=True)
if __name__=="__main__":main()
