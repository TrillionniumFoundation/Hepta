"""Lossless packaging; no timed calls or performance scoring."""
import argparse,hashlib,json,os,struct,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent; STORE=R/'timing-content-addressed'
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def j(p,obj):p.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
def main():
 a=argparse.ArgumentParser();a.add_argument('--arm',type=int,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--publish',type=Path,required=True);a.add_argument('--parent',required=True);x=a.parse_args();d=x.out;pub=x.publish;pub.mkdir()
 own=read(d/'owner.json');arm=read(d/'arm.json') if (d/'arm.json').is_file() else None
 prior_file=R/'timing-published-payloads.json';prior=read(prior_file) if prior_file.exists() else {}
 payloads={}
 for p in sorted(STORE.iterdir()):
  if p.is_file():assert h(p.read_bytes())==p.name;payloads[p.name]=p.stat().st_size
 receipts=[];raw_check=0
 for p in sorted(d.glob('[0-9]*.receipt.json')):
  rec=read(p);key=rec['response_payload_sha256'];hdr=d/(rec['label']+'.header.bin');stderr=d/(rec['label']+'.stderr.bin');assert key in payloads
  raw=hdr.read_bytes()+(STORE/key).read_bytes();assert h(raw)==rec['response_sha256'] and h(stderr.read_bytes())==rec['stderr_sha256']
  receipts.append({'label':rec['label'],'receipt_sha256':h(p.read_bytes()),'payload_sha256':key,'response_sha256':h(raw),'quality':rec['quality']});raw_check+=1
 if arm is not None:
  assert len(receipts)==arm['calls']==86
  assert own['returncode']==0 and own['cleanup']['complete'] and own['cleanup']['observed_echild']
  assert arm['arm']==x.arm
 # Dedup exact semantic payload bytes; preceding remote terminal proof must contain the prior payload.
 add={k:v for k,v in payloads.items() if k not in prior}
 z=pub/'raw.zip'
 with zipfile.ZipFile(z,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as f:
  for p in sorted(d.iterdir()):
   if p.is_file():f.write(p,'owner/'+p.name)
  for k in sorted(add):f.write(STORE/k,'payload/'+k)
 manifest={}
 with zipfile.ZipFile(z) as f:
  assert f.testzip() is None
  for n in f.namelist():
   b=f.read(n);p=(d/n.removeprefix('owner/')) if n.startswith('owner/') else (STORE/n.removeprefix('payload/'));assert b==p.read_bytes();manifest[n]={'bytes':len(b),'sha256':h(b)}
 obj={'status':'ACTUAL_TERMINAL_COMPLETE' if arm is not None else 'ACTUAL_TERMINAL_REFUSAL_OR_INCOMPLETE','arm':x.arm,'parent':x.parent,'owner_sha256':h((d/'owner.json').read_bytes()),'actual_arm_sha256':h((d/'arm.json').read_bytes()) if arm else None,'actual_raw_responses_reconstructed':raw_check,'prior_remote_payloads':prior,'new_payloads':add,'raw_archive_sha256':h(z.read_bytes()),'raw_archive_bytes':z.stat().st_size,'raw_manifest':manifest,'raw_receipts':receipts,'not_scored':True}
 j(pub/'readback.json',obj)
 if arm: j(pub/'arm.json',arm)
 j(pub/'owner.json',own)
 print(obj['status'],raw_check,'new',len(add),'zip',z.stat().st_size,obj['raw_archive_sha256'])
if __name__=='__main__':main()
