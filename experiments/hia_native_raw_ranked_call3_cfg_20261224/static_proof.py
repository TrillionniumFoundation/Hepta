"""Independent symbolic block proof and mnemonic-object readback only; never launches QEMU."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,importlib.util,subprocess,json,sys,os,struct,shutil
H=Path(__file__).resolve().parent
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(b):return sha256(b).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-root",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True);p.add_argument("--receipt-sha256",required=True);p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    root=a.source_root.resolve();tool=a.tool_root.resolve();out=a.output.resolve();sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
    def git(*s):return subprocess.check_output(["git","-C",str(root),*s],timeout=15).decode().strip()
    req(git("rev-parse","HEAD")=="5eeb378bf008d70921eef9cae3702146a9a755a6" and git("rev-parse","HEAD^{tree}")=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact historical source")
    refpath=root/"experiments/hia_arm64_authored_calls_cfg_20261224/reference.py";profilepath=refpath.with_name("profile.py")
    req(sha(refpath.read_bytes())=="6466db298fde8405ab0baa6e38dd3cdd0c9b48d8b6d3d274b27894bf35159fb0" and sha(profilepath.read_bytes())=="d8052cab760022809a96e8820d89f3a86aa5fe700b755d6dda3e010daf7e4aef","exact reference")
    ref=load(refpath,"reference");profile=load(profilepath,"profile");t=load(H/"prove_words.py","native_word_proof")
    raw=a.receipt.read_bytes();req(sha(raw)==a.receipt_sha256,"exact receipt");r=json.loads(raw);req(r["schema"]=="hepta.audit.native-raw-canonical-ranked-call3-packet.v1","exact receipt type")
    assembler=tool/"usr/bin/aarch64-linux-gnu-as";req(sha(assembler.read_bytes())=="4e623869baaf4e0e165573b095f0aedaf47fe26f000ea8f3288e1c1a582cc644","exact original assembler")
    out.mkdir(exist_ok=False);solver=t.Solver();records=[]
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_","PYTHON"))};env["LD_LIBRARY_PATH"]=str(tool/"usr/lib/x86_64-linux-gnu")
    for i,row in enumerate(r["cases"]):
        source=bytes.fromhex(row["source_hex"]);packet=bytes.fromhex(row["native_packet_hex"]);code=bytes.fromhex(row["actual_A64_text_hex"])
        req(sha(source)==row["source_sha256"] and sha(packet)==row["native_packet_sha256"] and sha(code)==row["actual_A64_text_sha256"],"source/packet/code receipt")
        c,_=assemble_program_with_map(source);req(c.sha256==row["core_sha256"] and profile.admit(c.as_dict())[1]==packet,"independent original profile exact")
        symbol=row["public_name"];d=out/f"case_{i}";d.mkdir();asm=d/"reference.s";obj=d/"reference.o";asm.write_text(ref.assembly(packet,symbol))
        proc=subprocess.run([str(assembler),str(asm),"-o",str(obj)],env=env,capture_output=True,timeout=10,check=True);req(not proc.stderr and not proc.stdout,"independent mnemonic assembly")
        parsed=Elf(obj.read_bytes(),1);req(parsed.body(symbol)==code and ".rela.text" not in parsed.by_name,"whole actual native lowered text equals independently assembled reference")
        proofs=t.prove(solver,c,code)
        rec={"case":row["case"],"actual_native_text_sha256":sha(code),"packet_sha256":sha(packet),"reference_object_sha256":sha(obj.read_bytes()),"reference_text_exact":True,"proofs":proofs}
        records.append(rec)
    # Negative controls are decoded/proved only, never executed.
    first=r["cases"][0];c,_=assemble_program_with_map(bytes.fromhex(first["source_hex"]));code=bytes.fromhex(first["actual_A64_text_hex"])
    mutants=[]
    for label,off,value in (("self_BL",48,0x94000000),("wrong_order_BL",72,0x94000036),("wrong_callee_arithmetic",616,0x8b0a012b)):
        q=bytearray(code);struct.pack_into("<I",q,off,value)
        try:t.prove(solver,c,bytes(q))
        except ValueError as e:mutants.append({"name":label,"rejected":True,"diagnostic":str(e),"mutant_sha256":sha(q),"executed":False})
        else:raise ValueError("negative proof accepted "+label)
    result={"schema":"hepta.audit.raw-ranked-call3-a64-static-block-proof.v1","source_report_sha256":sha(raw),"actual_A64_execution":False,"actual_BV_UNSAT":sum(len(x["proofs"]) for x in records),"solver":{"sha256":solver.pin,"version":solver.version,"timeout_ms":5000},"records":records,"mutants":mutants,"termination_proved":False,"production":False}
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":")));print(json.dumps({k:v for k,v in result.items() if k!="records"}))
if __name__=="__main__":main()
