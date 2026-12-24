#!/usr/bin/env python3
"""Package actual source-qualified bitpattern artifacts as data, never load/execute."""
import argparse,collections,gzip,hashlib,json,re,subprocess,zipfile
from pathlib import Path
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def dump(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def require(ok,why):
    if not ok:raise ValueError(why)
def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',type=Path,required=True);p.add_argument('--initial-refused',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.actual.resolve(strict=True);initial=a.initial_refused.resolve(strict=True);out=a.output.resolve(strict=True)
    raw=(src/'ACTUAL_BINARY64_CLASS_ORDER.json').read_bytes();z=(src/'ACTUAL_BINARY64_CLASS_ORDER.json.gz').read_bytes();summary=json.loads((src/'PUBLIC_SUMMARY.json').read_bytes());report=json.loads(raw);require(gzip.decompress(z)==raw and pin(raw)==summary['raw_report'] and pin(z)==summary['compressed_report'],'raw report identity differs')
    members={}
    for name,key in [('binary64_class_order.x86_64.o','actual_x64_object'),('binary64_class_order.x86_64.so','actual_x64_shared'),('binary64_class_order.aarch64.o','actual_linux_aarch64_object_not_executed')]:
        b=(src/name).read_bytes();require(pin(b)==report[key],'actual stock artifact pin differs')
        if name.endswith(('.x86_64.o','.x86_64.so')):require((initial/name).read_bytes()==b,'artifact changed after initially refused naive comparison')
        members[name]=b
    shared=src/'binary64_class_order.x86_64.so';version=subprocess.check_output(['objdump','--version']).decode().splitlines()[0];observed=subprocess.check_output(['objdump','-d','--no-show-raw-insn','-j','.text','-M','intel',str(shared)]).decode();rows=[]
    allow={'and','call','cmp','jmp','jne','lea','leave','mov','movabs','not','or','push','ret','shl','shr','sub','test','ud2','xor','rex sete','rex setne','rex seta','rex setb'}
    for line in observed.splitlines():
        m=re.fullmatch(r'\s*([0-9a-f]+):\s+(\S.*)',line)
        if not m:continue
        at=int(m.group(1),16);instruction=m.group(2).strip();words=instruction.split();name=' '.join(words[:2]) if words[0]=='rex' else words[0]
        require(name in allow and not re.search(r'\b(?:[xyz]mm\d+|st\([0-7]\)|mxcsr)\b',instruction,re.I),'unexpected disassembler mnemonic/register '+instruction)
        rows.append({'linked_virtual_address':at,'instruction':instruction,'mnemonic':name})
    binding=report['independent_original_relocation_binding'];base=binding['linked_text_virtual_address'];n=binding['linked_text']['bytes'];require(rows and rows[0]['linked_virtual_address']==base and rows[-1]['linked_virtual_address']==base+n-1 and rows[-1]['mnemonic']=='ret','disassembly text boundary differs');require(all(0<b['linked_virtual_address']-a['linked_virtual_address']<=15 for a,b in zip(rows,rows[1:])),'unexpected disassembly gaps');require(pin(members['binary64_class_order.x86_64.so'])==report['actual_linked_image_pre_post'],'linked input custody differs')
    archive=out/'MACHINE_ARTIFACTS.zip';require(not archive.exists(),'fresh archive required')
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
        for name,b in sorted(members.items()):
            zi=zipfile.ZipInfo(name,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as zz:require(zz.namelist()==sorted(members) and all(zz.read(name)==b for name,b in members.items()),'archive member bytes differ')
    evidence={'schema':'hepta.audit.binary64-bitpattern-actual-artifact-data.v1','actual_raw_report':pin(raw),'initial_refused_comparison_x64_artifacts_exact_unchanged':True,'actual_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in sorted(members.items())},'observed_stock_linked_text_instruction_inventory':{'tool_version':version,'actual_rows':rows,'observed_mnemonic_counts':dict(collections.Counter(r['mnemonic'] for r in rows)),'all_observed_text_mnemonics_integer_control_or_failure_stub':True,'tool_observation_not_formal_ISA_refinement':True},'target_machine_artifacts_executed_in_packaging':False}
    (out/'ARTIFACT_AND_DISASSEMBLY.json').write_bytes(dump(evidence));(out/'ACTUAL_BINARY64_CLASS_ORDER.json.gz').write_bytes(z);(out/'PUBLIC_SUMMARY.json').write_bytes((src/'PUBLIC_SUMMARY.json').read_bytes());print(json.dumps({k:v for k,v in evidence.items() if k!='observed_stock_linked_text_instruction_inventory'},sort_keys=True))
if __name__=='__main__':main()
