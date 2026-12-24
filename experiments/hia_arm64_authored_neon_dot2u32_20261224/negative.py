"""Actual unsigned widening dot negative controls: never execute mutant bytes."""
import argparse,hashlib,json,struct
from pathlib import Path
from prove import prove,fixtures
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();f=fixtures()[0];text=(a.actual/f['name']/'actual.text').read_bytes();ref=(a.actual/'reference.o').read_bytes();assert hashlib.sha256(ref).hexdigest()=='abc41606158ee57c830098d26a06b0eaf202ab9d9e9f275c267263356e706768';e=Elf(ref,1);rows=[]
    for name,at,new,refname in [('wrong-reduction',12,0x5ef1b820,'negative_wrong_reduction'),('signed-widen',8,0x0ea1c000,'negative_signed_widen'),('wrong-second-input',4,0x9e670001,None)]:
        b=bytearray(text);old=struct.unpack_from('<I',b,at)[0];assert old!=new;struct.pack_into('<I',b,at,new)
        if refname:assert bytes(b)==e.body(refname)
        try:prove(f['document'],bytes(b))
        except ValueError as err:assert str(err)=='actual unsigned dot proof sat';rows.append({'control':name,'actual_pc':at,'actual_old_word':hex(old),'actual_mutant_word':hex(new),'actual_result':'SAT','independent_reference_exact':refname is not None,'executed':False})
        else:raise AssertionError('wrong dot operation accepted')
    a.output.write_text(json.dumps({'actual_machine_controls':rows,'all_three_SAT':len(rows)==3,'executed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
