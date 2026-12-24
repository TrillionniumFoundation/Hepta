"""Actual unsigned widening dot negative controls: never execute mutant bytes."""
import argparse,hashlib,json,struct
from pathlib import Path
from prove import prove,fixtures
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();f=fixtures()[0];text=(a.actual/f['name']/'actual.text').read_bytes();ref=(a.actual/'reference.o').read_bytes();assert hashlib.sha256(ref).hexdigest()=='ef613728aa571c7b94976272702c3ecdcf2a038d6d12918b79dec682fc3aee50';e=Elf(ref,1);rows=[]
    for name,at,new,refname in [('wrong-reduction',16,0x6eb03820,'negative_wrong_reduction'),('signed-dot',12,0x4e829420,'negative_signed_dot'),('nonzero-accumulator',8,0x4f000420,'negative_nonzero_accumulator')]:
        b=bytearray(text);old=struct.unpack_from('<I',b,at)[0];assert old!=new;struct.pack_into('<I',b,at,new)
        if refname:assert bytes(b)==e.body(refname)
        try:prove(f['document'],bytes(b))
        except ValueError as err:assert str(err)=='actual unsigned dot proof sat';rows.append({'control':name,'actual_pc':at,'actual_old_word':hex(old),'actual_mutant_word':hex(new),'actual_result':'SAT','independent_reference_exact':refname is not None,'executed':False})
        else:raise AssertionError('wrong dot operation accepted')
    a.output.write_text(json.dumps({'actual_machine_controls':rows,'all_three_SAT':len(rows)==3,'executed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
