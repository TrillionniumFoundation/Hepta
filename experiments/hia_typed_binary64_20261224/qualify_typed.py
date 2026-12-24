"""Exercise actual typed source, canonical Core, VM and explicit native adapter."""
from pathlib import Path
import argparse
import ctypes as C
from copy import deepcopy
from hashlib import sha256
import json
import os
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from experiments.hia_typed_binary64_20261224.typed import (PROFILE,SCHEMA,OP,MACHINE_PROFILE,TypedRejected,
    TypedProgram,assemble_typed,verify_typed,execute_typed,compile_typed,admit_typed_artifact,describe_profile,wire)
from experiments.hia_binary64_leaf_20261224.qualify import (vectors,literal_oracle_controls,oracle,sealed_image)
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program

def require(ok,why):
    if not ok:raise RuntimeError(why)

def source(module,name,x,y,st,res,block,*,crlf=False):
    result=f"""hia-asm.v2 {SCHEMA} {module}
exports({name})
fn {name}({x}:f64,{y}:f64) -> (u64,f64) effects() entry({block})
block {block}(*)
  {st}:u64,{res}:f64 = {OP}({x},{y})
  ret({st},{res})
end
"""
    return result.replace("\n","\r\n").encode() if crlf else result.encode()

def refuse(name,fn,results):
    try:fn()
    except (ValueError,TypeError) as error:results[name]=str(error)
    else:raise RuntimeError("negative control accepted: "+name)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);a=p.parse_args()
    out=a.output.resolve();out.mkdir(exist_ok=False)
    report={"schema":SCHEMA+".qualification.v1","status":"failed","authority":"DENY_ALL",
            "descriptor":describe_profile(),"cases":[],"controls":{},
            "source":{"head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                      "tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,text=True).strip(),
                      "experiment_files":{p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(Path(__file__).parent.glob("*.py"))}}}
    start=time.monotonic_ns();fds=[];loaded=[]
    try:
      first=source("fp_arithmetic","add_binary64","lhs","rhs","status","result","entry")
      second=source("typed_math","checked_plus","a","b","code","sum","start",crlf=True)
      c1,m1=assemble_typed(first,profile=PROFILE)
      same,crmap=assemble_typed(first.replace(b"\n",b"\r\n"),profile=PROFILE)
      require(same==c1 and crmap["source_sha256"]!=m1["source_sha256"] and crmap["core_sha256"]==m1["core_sha256"],"CRLF canonical identity or byte map drift")
      for m,raw in ((m1,first),(crmap,first.replace(b"\n",b"\r\n"))):
          for span in m["spans"].values():
              require(raw[span["byte_start"]:span["byte_end"]].decode()==span["lexeme"],"original source map offset")
      refuse("standard_asm_refuses_experimental_profile",lambda:assemble_program(first.decode()),report["controls"])
      refuse("standard_core_refuses_experimental_schema",lambda:verify_program(c1.canonical_bytes),report["controls"])
      refuse("missing_explicit_profile",lambda:assemble_typed(first,profile=None),report["controls"])
      src_mutants={
          "wrong_type":first.replace(b"lhs:f64",b"lhs:f32"),
          "wrong_operation":first.replace(OP.encode(),b"f64.mul.rne.finite.status"),
          "wrong_operand_binding":first.replace(b".status(lhs,rhs)",b".status(rhs,lhs)"),
          "duplicate_ssa":first.replace(b"status:u64,result:f64",b"lhs:u64,result:f64").replace(b"ret(status,result)",b"ret(lhs,result)"),
          "wrong_return_order":first.replace(b"ret(status,result)",b"ret(result,status)"),
          "unexpected_effects":first.replace(b"effects()",b"effects(read)"),
          "bare_cr":first.replace(b"\n",b"\r",1),
          "extra_operation":first.replace(b"  ret(",b"  result:f64 = const 1\n  ret("),
      }
      for k,mutant in src_mutants.items():refuse(k,lambda m=mutant:assemble_typed(m,profile=PROFILE),report["controls"])
      raw=json.loads(c1.canonical_bytes)
      for field,value in (("rounding","rtz"),("nonfinite_input","propagate-nan"),("overflow","trap")):
          mutant=deepcopy(raw);mutant["functions"][0]["blocks"][0]["ops"][0]["attrs"][field]=value
          refuse("json_"+field,lambda x=mutant:verify_typed(wire(x),profile=PROFILE),report["controls"])
      duplicate=c1.canonical_bytes.replace(b'"module":',b'"module":"duplicate","module":',1)
      refuse("duplicate_json_key",lambda:verify_typed(duplicate,profile=PROFILE),report["controls"])
      refuse("forged_core_digest",lambda:execute_typed(TypedProgram(c1.canonical_bytes,"0"*64,c1.export),c1.export,[0,0],profile=PROFILE),report["controls"])
      refuse("invalid_argument_bits",lambda:execute_typed(c1,c1.export,[True,0],profile=PROFILE),report["controls"])
      forbidden=out/"must-not-exist"
      refuse("missing_physical_adapter",lambda:compile_typed(first,forbidden,profile=PROFILE,adapter=None),report["controls"])
      require(not forbidden.exists(),"rejected typed compile changed output")
      observer=out/"observer.so"
      subprocess.run(["cc","-shared","-fPIC","-O2","-msse2","-fno-fast-math",
          str(ROOT/"experiments/hia_binary64_leaf_20261224/observer.c"),"-o",str(observer)],check=True,timeout=20,capture_output=True)
      libobs=C.CDLL(str(observer));libobs.supported_mxcsr_mask.restype=C.c_uint32
      mask=libobs.supported_mxcsr_mask()
      proposed=[0x1f80,0x3f80,0x5f80,0x7f80,0x9fc0,0x1f9f,0xdfff,0,0x6000]
      if mask&~0xffff:proposed.append(0x1f80|(mask&~0xffff))
      modes=[x for x in proposed if not x&~mask]
      require(0 in modes and len(modes)>=6,"expected actual FP env canaries")
      ii=C.c_uint64;uu=C.c_uint32; observe=libobs.observe_leaf
      observe.argtypes=[C.c_void_p,ii,ii,uu,C.POINTER(ii),C.POINTER(ii),C.POINTER(uu),C.POINTER(uu)]
      observe.restype=C.c_int
      pairs=vectors()+[(x,y) for x,y,_ in literal_oracle_controls()]
      native_hashes=[];actual=[]
      for index,raw_source in enumerate((first,second),1):
        target=out/f"typed-{index}"
        checked,mapping,receipt=compile_typed(raw_source,target,profile=PROFILE,adapter=MACHINE_PROFILE)
        (target/"source.hepta.experimental").write_bytes(raw_source)
        verified,vmap,image,fresh=admit_typed_artifact(raw_source,target,profile=PROFILE,adapter=MACHINE_PROFILE)
        require(verified==checked and vmap==mapping,"actual typed compile/import custody drift")
        fd=sealed_image(image);fds.append(fd)
        counts={"calls":0,"nonfinite":0,"finite":0}
        lib=C.CDLL("/proc/self/fd/"+str(fd));loaded.append(lib)
        pointer=C.cast(getattr(lib,receipt["physical_export"]),C.c_void_p)
        for j,(x,y) in enumerate(pairs):
            vm=execute_typed(checked,checked.export,[x,y],profile=PROFILE)
            require((vm["status"],vm["bits"])==oracle(x,y),"independent rational VM and fixed-scale integer oracle differ")
            for mode in modes:
                status,bits,before,after=ii(),ii(),uu(),uu()
                rc=observe(pointer,x,y,mode,C.byref(status),C.byref(bits),C.byref(before),C.byref(after))
                require(rc==0 and (status.value,bits.value)==(vm["status"],vm["bits"]) and before.value==after.value==mode,
                        ("typed native/VM/MXCSR mismatch",index,j,hex(mode),vm,status.value,bits.value,rc))
                counts["calls"]+=1;counts["nonfinite" if status.value else "finite"]+=1
                actual.append((index,j,x,y,mode,status.value,bits.value,before.value,after.value))
        native_hashes.append(sha256(image).hexdigest())
        report["cases"].append({"typed_export":checked.export,"source_sha256":mapping["source_sha256"],"core_sha256":checked.sha256,
            "source_map_sha256":sha256((target/"source-map.json").read_bytes()).hexdigest(),
            "adapter_receipt_sha256":sha256((target/"adapter-receipt.json").read_bytes()).hexdigest(),
            "proof_queries_sha256":sha256((target/"proof-queries.json").read_bytes()).hexdigest(),
            "physical_abi":"u64/u64 to RAX/RDX bitpattern status/result; not standard FP XMM ABI",
            "native_binding":receipt["binding"],"fresh_proof":fresh,"counts":counts,
            "source_map_exact_spans":len(mapping["spans"])})
      require(len(set(fds))==2,"independent sealed descriptors required")
      require(report["cases"][0]["core_sha256"]!=report["cases"][1]["core_sha256"] and len(set(native_hashes))==1,
              "distinct logical typed identities must not be conflated with identical physical leaf")
      # Identical physical bytes are insufficient to authorize a stale logical
      # source or receipt; compare the full typed identity after actual proof.
      refuse("wrong_typed_source_same_physical_bytes",lambda:admit_typed_artifact(second,out/"typed-1",profile=PROFILE,adapter=MACHINE_PROFILE),report["controls"])
      receipt_path=out/"typed-1/adapter-receipt.json"; original=receipt_path.read_bytes()
      altered=json.loads(original);altered["typed_core_sha256"]=report["cases"][1]["core_sha256"]
      receipt_path.write_bytes(wire(altered))
      try:refuse("wrong_logical_receipt_same_physical_bytes",lambda:admit_typed_artifact(first,out/"typed-1",profile=PROFILE,adapter=MACHINE_PROFILE),report["controls"])
      finally:receipt_path.write_bytes(original)
      corrupted=out/"typed-1/proof-queries.json"; before=corrupted.read_bytes()
      changed=json.loads(before);changed[0]["smt2"]+="\n; altered"
      corrupted.write_bytes(wire(changed))
      try:refuse("mutated_actual_smt_query",lambda:admit_typed_artifact(first,out/"typed-1",profile=PROFILE,adapter=MACHINE_PROFILE),report["controls"])
      finally:corrupted.write_bytes(before)
      altered=json.loads(original);altered["machine_semantics"]["whole_isa_or_program_safety_proved"]=True
      receipt_path.write_bytes(wire(altered))
      try:refuse("fabricated_proof_scope",lambda:admit_typed_artifact(first,out/"typed-1",profile=PROFILE,adapter=MACHINE_PROFILE),report["controls"])
      finally:receipt_path.write_bytes(original)
      raw_observations=json.dumps(actual,separators=(",",":")).encode()+b"\n"
      (out/"actual-typed-observations.json").write_bytes(raw_observations)
      report.update(status="completed",native_calls=len(actual),pairs=len(pairs),mode_canaries=[hex(x) for x in modes],
                    independent_rational_vm_equals_integer_oracle=True,all_actual_native_match_vm=True,mxcsr_all_restored=True,
                    native_observation_sha256=sha256(raw_observations).hexdigest(),standard_fp_abi_or_core_admitted=False,
                    standard_registry_promoted=False,distinct_sealed_descriptors=True)
    except BaseException as error:
      report["failure"]=str(error);raise
    finally:
      for fd in fds:os.close(fd)
      report["wall_ns"]=time.monotonic_ns()-start
      (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:report[k] for k in ("status","native_calls","pairs","mode_canaries","controls")},indent=2))

if __name__=="__main__":main()
