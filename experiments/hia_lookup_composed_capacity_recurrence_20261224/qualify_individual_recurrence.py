"""Actual individual optional f112/f113 self-source recurrence under original caps."""
import argparse,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compose_candidate import dependency,module,sha,require,write
from qualify_composed import capture,complete,jwrite,LIMIT,B3
U_IMAGE="2f70e3cdf942e71d095fea881ce8666001d9849a3c87b875d678ab67aa46afa0"
P_IMAGE="4886925cee71bc5c8f83f618a60741288611f15d5b8c7c6f8db6257bf709cd39"
def child(a):
    from tools.qualify_hia_hcl2_experimental import preserved
    r,g=capture(a);mod=module(a.prefilter,"prefilter","qualifier")
    rows=[]
    for kind,d,pin,blocks in (("prefilter",a.prefilter,P_IMAGE,1531),("unroll",a.unroll,U_IMAGE,1536)):
        source=dependency(d,kind,"source").read_bytes()
        first=bytes([0xa5])*LIMIT;work=bytes(LIMIT);image=r[0];generations=[];baseline=None
        for name in ("C1","C2","C3"):
            actual=mod.native(image,source,first,work);status,out,w=actual
            error=struct.unpack_from("<I",w,40)[0];admitted_blocks=struct.unpack_from("<I",w,80)[0]
            require(status[0]=="returned" and 0<status[1]<=LIMIT and error==0 and admitted_blocks==blocks and w[48]==2,
                ("individual optional source recurrence actual validity",kind,name,status,error,admitted_blocks,w[48]))
            produced=out[:status[1]]
            require(sha(produced)==pin,"original independently verified candidate image pin")
            if baseline is None:baseline=actual
            else:require(actual==baseline,("individual complete output/workspace/status recurrence mismatch",kind,name))
            write(a.output/(kind+"-"+name+".image.bin"),produced)
            generations.append({"generation":name,"input_compiler_sha256":sha(image),"source_sha256":sha(source),
                "actual_status":list(status),"produced_bytes":status[1],"produced_image_sha256":sha(produced),
                "full_output_sha256":sha(out),"full_workspace_sha256":sha(w),"admitted_blocks":admitted_blocks,"phase":w[48],"error":error})
            image=produced
        require(generations[0]["input_compiler_sha256"]==B3 and generations[1]["input_compiler_sha256"]==pin and generations[2]["input_compiler_sha256"]==pin and len({x["produced_image_sha256"] for x in generations})==1,"actual sequential seed custody")
        rows.append({"individual_option":kind,"source_sha256":sha(source),"original_block_cap":1536,"admitted_blocks":blocks,
            "all_complete_output_workspace_status_equal":True,"generations":generations})
    preserved(r,a.compiler,a.cold)
    jwrite(a.output/"recurrence.json",{"status":"FINITE_INDIVIDUAL_SOURCE_RECURRENCE_PASS","authority":"DENY_ALL",
        "original_compiler_sha256":B3,"original_cold_report_sha256":sha(r[1]),"individual_rows":rows,
        "fresh_actual_native_generations":6,"combined_recurrence_attempted":False,"combined_source_refusal_separate":True,
        "new_matching_cold_qualified":False,"default_route_changed":False,"runtime_authority":False})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","cold","unroll","prefilter","generated","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",action="store_true");a=p.parse_args()
    for k in ("root","compiler","cold","unroll","prefilter","generated","output"):setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    capture(a);a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","compiler","cold","unroll","prefilter","generated","output"):cmd.extend(["--"+k,str(getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",
        receipt_path=a.output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    require(complete(owner),"individual recurrence owner failed")
    capture(a);r=(a.output/"recurrence.json").read_bytes()
    require(json.loads(r)["status"]=="FINITE_INDIVIDUAL_SOURCE_RECURRENCE_PASS","actual individual recurrence")
    jwrite(a.output/"qualification.json",{"status":"FINITE_INDIVIDUAL_SOURCE_RECURRENCE_PASS","authority":"DENY_ALL","recurrence_sha256":sha(r),"owner":owner})
if __name__=="__main__":main()
