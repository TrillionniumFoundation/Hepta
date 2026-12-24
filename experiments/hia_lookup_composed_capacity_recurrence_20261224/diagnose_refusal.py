"""Actual original-admitted B3 refusal of over-cap exact composed source."""
import argparse,json,re,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compose_candidate import dependency,module,sha,require,write
from qualify_composed import capture,complete,jwrite,LIMIT,B3
U_IMAGE="2f70e3cdf942e71d095fea881ce8666001d9849a3c87b875d678ab67aa46afa0"
P_IMAGE="4886925cee71bc5c8f83f618a60741288611f15d5b8c7c6f8db6257bf709cd39"
def shape(raw):
    return {"functions":len(re.findall(rb"(?m)^fn ",raw)),"blocks":len(re.findall(rb"(?m)^block ",raw)),
        "operations":len(re.findall(rb"(?m)^  (?:v[0-9]+:[^=]+|_) = ",raw))}
def child(a):
    from tools.qualify_hia_hcl2_experimental import preserved
    r,g=capture(a);mod=module(a.prefilter,"prefilter","qualifier")
    candidates=[("original-selfhost",(a.root/"examples/hia_bootstrap/selfhost.hepta").read_bytes(),B3,1520),
                ("independent-f112",dependency(a.unroll,"unroll","source").read_bytes(),U_IMAGE,1536),
                ("independent-f113",dependency(a.prefilter,"prefilter","source").read_bytes(),P_IMAGE,1531),
                ("exact-composed", (a.generated/"selfhost_lookup_composed_f112_f113.hepta").read_bytes(),None,1547)]
    rows=[];first=bytes([0xa5])*LIMIT;work=bytes(LIMIT)
    for label,source,image_pin,blocks in candidates:
        sh=shape(source);require(sh["functions"]==126 and sh["blocks"]==blocks and sh["operations"]<=8192,"exact original source shape")
        status,out,w=mod.native(r[0],source,first,work)
        error=struct.unpack_from("<I",w,40)[0];error_at=struct.unpack_from("<I",w,104)[0]
        admitted_blocks=struct.unpack_from("<I",w,80)[0];phase=w[48]
        row={"case":label,"source_sha256":sha(source),"shape":sh,"actual_status":list(status),
             "error_code":error,"error_at":error_at,"admitted_block_count":admitted_blocks,"phase":phase,
             "output_sha256":sha(out),"workspace_sha256":sha(w),"output_unchanged":out==first}
        if image_pin:
            require(status[0]=="returned" and 0<status[1]<=LIMIT and sha(out[:status[1]])==image_pin and error==0 and admitted_blocks==blocks,
                ("positive original individually admitted source control",label,row))
            row["produced_image_sha256"]=image_pin;row["produced_bytes"]=status[1]
        else:
            require(status==("returned",4294967295) and error==18 and admitted_blocks==1535 and phase==0 and out==first,
                ("exact combined expected original block-cap refusal",row))
            row["source_error_neighborhood_hex"]=source[max(0,error_at-24):error_at+40].hex()
            # Original edge target guard refuses before actual next block declaration.
            current_function=w[72]
            function_block_base=struct.unpack_from("<Q",w,4096+current_function*320+8)[0]
            target=re.search(rb"jump b([0-9]+)$",source[max(0,error_at-64):error_at])
            require(target is not None,"actual original failing jump target")
            target_name=b"b"+target.group(1)
            discovery_count=struct.unpack_from("<Q",w,488)[0]
            matches=[]
            for index in range(discovery_count):
                offset,length,h=struct.unpack_from("<QQQ",w,1004304+index*24)
                if source[offset:offset+length]==target_name:matches.append(index)
            require(len(matches)==1,"exact original discovered block name lookup")
            target_local=matches[0];target_global=function_block_base+target_local
            require(target_global==1536,"actual target reaches original block cap")
            row["first_unadmitted_block_header_offset"]=list(re.finditer(rb"(?m)^block ",source))[1536].start()
            row["actual_edge_target"]={"function_ordinal":current_function,"function_block_base":function_block_base,"target_spelling":target_name.decode(),"discovered_local_ordinal":target_local,"global_block":target_global}
            row["original_first_error_guard"]="edge: bid >= 1536 (INVALID18), before block declaration cap check"
            row["produced_image_sha256"]=None;row["produced_bytes"]=None
            # Only existing original failure state; never synthesize an image.
            write(a.output/"refused-output.bin",out);write(a.output/"refused-workspace.bin",w)
        rows.append(row)
    preserved(r,a.compiler,a.cold)
    jwrite(a.output/"refusal.json",{"status":"FINITE_EXPLICIT_COMPOSITION_REFUSAL_CONFIRMED","authority":"DENY_ALL",
        "original_compiler_sha256":B3,"original_cold_report_sha256":sha(r[1]),"original_block_cap":1536,"original_instruction_cap":8192,
        "combined_source_sha256":g["combined_source_sha256"],"independent_f112_blocks_added":16,"independent_f113_blocks_added":11,
        "source_rows":rows,"combined_c1_emitted":False,"c2_c3_executed":False,"combined_timing_executed":False,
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
    require(complete(owner),"explicit combined refusal diagnostic owner failed")
    capture(a);r=(a.output/"refusal.json").read_bytes()
    require(json.loads(r)["status"]=="FINITE_EXPLICIT_COMPOSITION_REFUSAL_CONFIRMED","actual refusal evidence")
    jwrite(a.output/"qualification.json",{"status":"FINITE_EXPLICIT_COMPOSITION_REFUSAL_CONFIRMED","authority":"DENY_ALL","refusal_sha256":sha(r),"owner":owner})
if __name__=="__main__":main()
