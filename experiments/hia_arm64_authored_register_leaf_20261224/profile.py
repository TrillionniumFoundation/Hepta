"""Exact original eleven pure scalar fixtures and independently bounded new plan admission."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
from hepta.hia_arm64_scalar_lowering_native import scalar_lowering_packet
from tools.qualify_hia_macos_arm64_scalar import fixtures

def admit(doc):
    p=verify_program(doc);d=p.as_dict();assert d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1;f=d['functions'][0];assert len(f['blocks'])==1 and len(f['params'])<=6 and len(f['returns'])==1 and f['effects']==[] and d.get('exports',[f['name']])==[f['name']];b=f['blocks'][0];t=f['returns'][0];assert t in ('u8','u32','u64') and b['params']==f['params'] and b['term']['op']=='ret' and len(b['term']['values'])==1 and len(b['ops'])<=12 and len(b['params'])+len(b['ops'])>=1
    assert all(x['type']==t for x in f['params']) and all(op['op'] in ('const','int.add.wrap','int.sub.wrap','int.mul.wrap') and len(op['out'])==1 and op['out'][0]['type']==t for op in b['ops']);return p,scalar_lowering_packet(f,b)
