"""Independent existing official binutils static parse/disassembly only."""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
from run_static import cases,exact_image
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={'aarch64-linux-gnu-objdump':'b9ae08c9c02c91ced02b80a140c937ba119fe073872fff701f67477bf597a5eb','aarch64-linux-gnu-readelf':'24f2c9ff1291d14f86cdd07bf15a0e48c0275cb3776421d0ca1760cceda20be3'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',type=Path,required=True);p.add_argument('--tool-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();root=a.tool_root.resolve();usr=root/'usr';env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'));tools={k:usr/'bin'/k for k in PINS};assert {k:sha(t.read_bytes()) for k,t in tools.items()}==PINS
    rs=[]
    for op,x,y in cases():
        name=f'op{op}-{x}-{y}';f=a.actual/name/'actual-static-only.elf';b=f.read_bytes();m=exact_image(b,op,x,y);raw=f.with_name('static-text.bin');raw.write_bytes(b[176:])
        r=subprocess.run([str(tools['aarch64-linux-gnu-objdump']),'-D','-b','binary','-m','aarch64',str(raw)],env=env,capture_output=True,timeout=5);assert r.returncode==0 and r.stderr==b''
        lines=[(t.split(':',1)[0].strip(),t.split(':',1)[1].strip()) for t in r.stdout.decode().splitlines() if re.match(r'^\s+[0-9a-f]+:\s+[0-9a-f]{8}\s+',t)]
        assert len(lines)==6 and [int(t[0],16) for t in lines]==list(range(0,24,4)) and [t[1].split()[0] for t in lines]==m['actual_static_instruction_words']
        assert [t[1].split()[1] for t in lines]==['mov','mov',{1:'add',2:'sub',3:'mul',4:'and',5:'orr',6:'eor'}[op],'ubfx','mov','svc']
        q=subprocess.run([str(tools['aarch64-linux-gnu-readelf']),'-h','-l',str(f)],env=env,capture_output=True,timeout=5);assert q.returncode==0 and q.stderr==b'';report=q.stdout.decode();assert 'EXEC (Executable file)' in report and 'AArch64' in report and '0x4000b0' in report and 'GNU_STACK' in report and 'INTERP' not in report and 'DYNAMIC' not in report and '0x00000000000000c8' in report
        rs.append({'name':name,'actual_image_sha256':sha(b),'actual_raw_text_sha256':sha(b[176:]),'actual_disassembled_words_and_mnemonics':[t[1] for t in lines],'actual_readelf_report_sha256':sha(q.stdout),'actual_exact_static_tool_parse':True,'generated_executable_run':False})
    a.output.write_text(json.dumps({'actual_static_tool_parses':len(rs),'official_tool_pins':PINS,'actual_rows':rs,'target_execution':False},sort_keys=True,indent=2)+'\n');print('actual static official binutils',len(rs))
if __name__=='__main__':main()
