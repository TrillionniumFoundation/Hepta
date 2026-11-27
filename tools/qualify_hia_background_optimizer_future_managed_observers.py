"""Actual managed Future wait/as_completed and native custody qualification.

The two retained native suites keep every original assertion and the 400-second
per-suite budget. Public set/namedtuple/generator binding is a separate gate.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,time

def pin(path):
 raw=path.read_bytes()
 return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def main():
 p=argparse.ArgumentParser()
 for name in ('root','image','output','reference-root','runtime-checkpoint','runtime-tools-root'):
  p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False);rows=[]
 common=[]
 for name in ('root','image','reference-root','runtime-checkpoint','runtime-tools-root'):
  common+=['--'+name,str(getattr(a,name.replace('-','_')))]
 for group in ('wait','custody'):
  script=Path(__file__).with_name('qualify_hia_background_optimizer_future_managed_observers_'+group+'.py')
  command=[sys.executable,'-B','-u',str(script),*common,'--output',str(a.output/group)]
  start=time.monotonic()
  with (a.output/(group+'.log')).open('wb') as log:
   result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,timeout=400)
  report=a.output/group/'report.json'
  row=dict(group=group,command=command,exit_code=result.returncode,seconds=time.monotonic()-start,qualifier=pin(script),report=pin(report) if report.exists() else None)
  rows.append(row);(a.output/'partial.json').write_text(json.dumps(rows,indent=2)+'\n')
  assert result.returncode==0 and report.exists(),row
  actual=json.loads(report.read_text());assert actual['passed'],actual
  row['case_count']=len(actual['cases']);print('ACTUAL_MANAGED_FUTURE_GROUP_PASS',group,row['case_count'],flush=True)
 assert [x['case_count']for x in rows]==[9,6],rows
 report=dict(passed=True,component_qualified=True,groups=15,suites=rows,image=pin(a.image),root=pin(a.root),qualifier=pin(Path(__file__)),original_domains_assertions_and_400_second_budgets_unchanged=True,true_public_sets_namedtuple_generator_qualified=False,whole_public_future_qualified=False)
 (a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('ACTUAL_MANAGED_FUTURE_OBSERVER_PASS',15,flush=True)
if __name__=='__main__':main()
