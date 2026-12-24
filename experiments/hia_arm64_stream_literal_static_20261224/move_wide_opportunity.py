"""Measure exact static opportunity from source-VM trace; no implemented candidate."""
import argparse,json,zipfile
from pathlib import Path
from static_proof import graph,verify_program,sha
from move_wide_minimality import theorem
def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();d=a.actual
    prior=json.loads((d/'move-wide-minimality.json').read_bytes());assert json.dumps(theorem(),sort_keys=True)==json.dumps(prior['rows'],sort_keys=True)
    v=json.loads((d/'summary.json').read_bytes());counts={'live':0,'dead':0,'actual_MOVZ_words':0,'hypothetical_min_words':0,'strictly_improved':0};families={};rows=[]
    with zipfile.ZipFile(d/'STATIC_REFERENCE_OBJECTS.zip') as z:
        for i,r in enumerate(v['actual_rows']):
            c=verify_program(z.read(f'{i:03}-{r["fixture_id"]}.core.json'));_,ops,_=graph(c);o=families.setdefault(r['family'],dict.fromkeys(counts,0))
            for s in r['actual_VM_step_trace']:
                op,x,y,imm=ops[s['slot']-1]
                if op!=7:continue
                if s['dead']:
                    counts['dead']+=1;o['dead']+=1;continue
                actual=s['actual_VM_count'];lanes=[(imm>>(16*j))&65535 for j in range(4)];zc=max(1,sum(v!=0 for v in lanes));nc=max(1,sum(v!=65535 for v in lanes));minimum=min(zc,nc);assert actual==zc
                for q in (counts,o):
                    q['live']+=1;q['actual_MOVZ_words']+=actual;q['hypothetical_min_words']+=minimum;q['strictly_improved']+=int(minimum<actual)
                if minimum<actual:rows.append({'source':r['fixture_id'],'slot':s['slot'],'immediate_hex':f'{imm:016x}','actual_source_VM_MOVZ_count':actual,'hypothetical_move_wide_min_count':minimum})
    v={'source_summary_sha256':sha((d/'summary.json').read_bytes()),'actual_static_source_VM_live_literal_counts':counts,'by_family':families,'hypothetical_improved_rows':rows,'actual_optimized_emitter_implemented':False,'new_target_execution':False}
    a.output.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print(counts)
if __name__=='__main__':main()
