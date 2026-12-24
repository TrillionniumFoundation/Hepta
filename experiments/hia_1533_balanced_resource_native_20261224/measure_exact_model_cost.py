"""Compare verification work of two exact previously qualified pure scalar objects.

No new model/decoder or admission. This times only existing finite model checks
on known exact object bytes, not all proof/search/install/rollback costs.
"""
from pathlib import Path
import json,statistics,sys,time
from check_exact_resource_machine import require,sha,inventory,verify,PIN,TEXT_PIN,DESCRIPTOR_PIN
from check_measured_leaf16_machine import OBJECT,TEXT,DECODER

def main():
 import check_exact_resource_machine as model
 require(sha(Path(model.__file__).read_bytes())==DECODER,'unchanged exact bounded model')
 raws={'incumbent':Path(sys.argv[1]).read_bytes(),'leaf16':Path(sys.argv[2]).read_bytes()};desc=Path(sys.argv[3]).read_bytes();require(sha(raws['incumbent'])==PIN and sha(raws['leaf16'])==OBJECT and sha(desc)==DESCRIPTOR_PIN,'exact known input pins')
 words=[int.from_bytes(desc[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(desc),8)]
 reference={};samples={k:[] for k in raws}
 for r in range(7):
  for label in (('incumbent','leaf16') if r%2==0 else ('leaf16','incumbent')):
   start=time.perf_counter_ns();cpu0=time.process_time_ns();t,sy=inventory(raws[label]);require(sha(t)==(TEXT_PIN if label=='incumbent' else TEXT),'exact observed text pin');result=verify(t,sy,words);cpu=time.process_time_ns()-cpu0;wall=time.perf_counter_ns()-start
   if label in reference:require(result==reference[label],'exact model result across samples')
   else:reference[label]=result
   samples[label].append({'round':r,'cpu_ns':cpu,'wall_ns':wall})
 med={k:{'cpu_ns':statistics.median(x['cpu_ns'] for x in v),'wall_ns':statistics.median(x['wall_ns'] for x in v)} for k,v in samples.items()}
 report={'schema':'hepta.audit.exact-resource-model-cost.v1','existing_model_sha256':DECODER,'descriptor_sha256':DESCRIPTOR_PIN,'object_pins':{'incumbent':PIN,'leaf16':OBJECT},'rounds':7,'actual_checks':14,'samples':samples,'median':med,'paired_cpu_speedup':statistics.median(a['cpu_ns']/b['cpu_ns'] for a,b in zip(samples['incumbent'],samples['leaf16'])),'wins':sum(a['cpu_ns']>b['cpu_ns'] for a,b in zip(samples['incumbent'],samples['leaf16'])),'scope':'local actual unchanged exact finite model cost only, no native compilation, broader verifier, source selection or adoption, different host from prior native timing; not all lifecycle or proof infrastructure costs','production_activated':False}
 Path(sys.argv[4]).write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
