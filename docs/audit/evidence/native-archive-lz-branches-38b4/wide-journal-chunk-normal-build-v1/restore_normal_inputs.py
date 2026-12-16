"""Restore exact prior normal compiler outputs as immutable inputs; no execution."""
from pathlib import Path
import hashlib,io,json,os,struct,zipfile
HERE=Path(__file__).resolve().parent
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def main():
 selected=json.loads((HERE/"ORIGINAL_MEMBERS.json").read_bytes())
 outer=Path("/tmp/hepta-native-continuation-38b4-construct-recovery-002/original.zip")
 with zipfile.ZipFile(outer) as z:raw=z.read("inputs/public/normal/actions-original.zip")
 assert pin(raw)=={"bytes":13274599,"git_blob":"35e98653186e8b064545f461d1e73041ef0ce402","sha256":"b2f368df10bb10366df6d4527f8451d80623bd35f60b98e203444c2f85665927"}
 rows=[]
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  for row in selected:
   b=z.read(row["path"]);assert pin(b)=={k:row[k] for k in ("bytes","git_blob","sha256")}
   name=Path(row["path"]).name;p=HERE/"original"/name;p.parent.mkdir(parents=True,exist_ok=True);p.open("xb").write(b);p.chmod(0o500 if name in ("hia-seed-assembly","hia-seed-projector","seed-cold-bulk-word.tool","cold_qualification_driver_packer-v1.tool") else 0o400)
   assert p.read_bytes()==b;rows.append({"original_member":row["path"],"path":str(p),**pin(b)})
 d={Path(r["path"]).name:Path(r["path"]).read_bytes() for r in rows}
 assert d["038-current-qualification-driver.stdout.bin"]==d["hia-cold-qualification-driver"]
 packet=d["038-current-qualification-driver.stdin.bin"]
 assert packet[:8]==b"HIAQDP01"
 a,b=struct.unpack_from("<2Q",packet,8)
 assert packet[24:24+a]==d["033-cold_qualification_driver-flat-cold-bulk-word.stdout.bin"]
 assert packet[24+a:]==d["tmp-cold-sha256-flat"] and len(packet)==24+a+b
 core=(HERE.parent/"original.core.json").read_bytes()
 assert core[-1:]==b"\n" and core[:-1]==d["031-cold_qualification_driver-core.stdout.bin"]
 q=d["032-cold_qualification_driver-project.stdout.bin"]
 assert q[:8]==b"HIAERW02"
 report={"schema":"hepta.audit.wide-chunk-normal-build-inputs.v1","source_head":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0","normal_run":49740569038,"nested_original_zip":pin(raw),"rows":rows,"full_original_framing_matched":True,"source_author_core_bytes_exact":True,"projection_header_words":list(struct.unpack_from("<8Q",q)),"native_calls":0}
 (HERE/"RESTORED_INPUTS.json").open("x").write(json.dumps(report,indent=2,sort_keys=True)+"\n")
 print(json.dumps({"restored_files":len(rows),"bytes":sum(r["bytes"] for r in rows),"projection_header_words":report["projection_header_words"],"native_calls":0}))
if __name__=="__main__":main()
