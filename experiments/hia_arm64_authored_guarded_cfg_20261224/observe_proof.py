"""Record exact original decoder observations, including UNKNOWN; not a qualification gate.
No helper or generated target execution. Never replaces prove.py's full-scope gate.
"""
from pathlib import Path
import argparse,json,struct
from prove import fixtures,prove

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('actual',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=[];mutants=[]
    for f in fixtures():
        name=f['name'];text=(a.actual/name/'actual.text').read_bytes()
        try:r=prove(f['document'],text)
        except ValueError as exc:
            assert name=='hia_guarded_word_rem' and str(exc)=='machine semantic obligation unknown';rows.append({'name':name,'original_decoder':'UNKNOWN','qualification':'REFUSED','actual_unmodified_exception':str(exc)});continue
        rows.append({'name':name,'original_decoder':'UNSAT','actual_results':r});op=f['document']['functions'][0]['blocks'][1]['ops'][0]['op'];guard_word=0x9a9f27eb if 'sh' in op else 0x9a9f07eb
        controls=[(guard_word,0x9a9f17eb,'wrong guard'),(0x9aca212b,0x9aca252b,'wrong shift direction') if op=='int.shl.checked' else (0x9aca252b,0x9aca212b,'wrong shift direction') if op=='int.shr.checked' else (0xf94007ea,0xf94003ea,'unsafe divisor')]
        for old,new,label in controls:
            buf=bytearray(text);at=48+256+4 if label=='unsafe divisor' else buf.find(struct.pack('<I',old));assert at>=0 and struct.unpack_from('<I',buf,at)[0]==old;struct.pack_into('<I',buf,at,new)
            try:prove(f['document'],bytes(buf))
            except ValueError as exc:assert str(exc)=='machine semantic obligation sat';mutants.append({'fixture':name,'control':label,'actual_original_decoder':'SAT'})
            else:raise AssertionError('wrong machine semantics accepted')
    successful=[r['actual_results'] for r in rows if r['original_decoder']=='UNSAT'];assert len(successful)==3 and len(mutants)==6
    data={'original_verifier_unchanged':True,'whole_original_gate_passed':False,'actual_full_scope_original_gate':'UNKNOWN/REFUSED','actual_object_observations':rows,'partial_direct_UNSAT':sum(r['all_raw_argument_high_bits_prologue_unsat']+sum(b['unsat_counterexample_queries'] for b in r['all_blocks']) for r in successful),'actual_mutants':mutants,'target_execution':False,'qualification':False}
    a.output.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
