#!/usr/bin/env python3
"""Actual-Core symbolic checked shift/table/range guard obligations, not full dtoa proof."""
import argparse,gzip,hashlib,json,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);out=a.output.absolute();require(not out.exists() and not out.is_relative_to(core),'fresh output required');git=lambda *args:subprocess.check_output(['git','-C',str(core),*args]);require(git('rev-parse','HEAD').decode().strip()==CORE and git('rev-parse','HEAD^{tree}').decode().strip()==TREE and not git('status','--short'),'exact clean source')
    sys.path[:0]=[str(zroot),str(core)];import z3 as z;require(z.get_version_string()=='4.15.4','exact solver version');from hepta.hia_agent_assembly import assemble_program
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();source=Path(__file__).with_name('binary64_json_finite_length.hepta').read_bytes();checked=assemble_program(source);fn=next(f for f in checked.as_dict()['functions'] if f['name']=='to_decimal');require(len(fn['blocks'])==1 and [p['type'] for p in fn['params']]==['u64','i64','bool'],'actual source shape differs');block=fn['blocks'][0];sig=z.BitVec('significand',64);raw=z.BitVec('raw_exp',64);regular=z.Bool('regular');env={'bin_sig':sig,'raw_exp':raw,'regular':regular};types={p['name']:p['type'] for p in fn['params']};checks=[];abstract=[]
    for node in block['ops']:
        op=node['op'];args=[env[v] for v in node['args']];outs=node['out'];attr=node['attrs'];ts=[out['type'] for out in outs];signed=bool(node['args']) and types[node['args'][0]]=='i64'
        if op=='call':
            require(attr.get('function') in ('pow10_pair','mul192','muladd128') and all(t=='u64' for t in ts),'unexpected abstracted proven helper call');result=[z.BitVec('abstract_'+o['name'],64) for o in outs];abstract.append({'function':attr['function'],'input_names':node['args'],'output_names':[o['name'] for o in outs]})
        elif op=='const':result=[z.BitVecVal(attr['value'],64)] if ts[0]!='bool' else [z.BoolVal(attr['value'])]
        elif op=='int.cast':require(attr=={'mode':'wrap'} and ts==['u64'],'unexpected cast');result=args
        else:
            require(attr=={} and len(outs)==1,'unexpected actual source opcode shape')
            if op=='int.add.wrap':v=args[0]+args[1]
            elif op=='int.sub.wrap':v=args[0]-args[1]
            elif op=='int.mul.wrap':v=args[0]*args[1]
            elif op=='int.shr.checked' or op=='int.shl.checked':
                checks.append((outs[0]['name'],z.ULT(args[1],64)))
                v=args[0]<<args[1] if op=='int.shl.checked' else (args[0]>>args[1] if signed else z.LShR(args[0],args[1]))
            elif op=='bit.or':v=args[0]|args[1]
            elif op=='bit.and':v=args[0]&args[1]
            elif op=='compare.gt':v=args[0]>args[1] if signed else z.UGT(*args)
            elif op=='compare.lt':v=args[0]<args[1] if signed else z.ULT(*args)
            elif op=='compare.eq':v=args[0]==args[1]
            elif op=='bool.or':v=z.Or(*args)
            elif op=='bool.not':v=z.Not(args[0])
            elif op=='select':v=z.If(*args)
            else:raise ValueError('unsupported actual verified opcode '+op)
            result=[v]
        require(len(outs)==len(result),'actual abstracted call arity')
        for o,v in zip(outs,result):env[o['name']]=v;types[o['name']]=o['type']
    # Admitted source domain: raw exponent maps nonzero finite subnorm to 1;
    # all other actual normals use raw in 1..2046 and normal significand.
    domain=z.And(z.UGE(raw,1),z.ULE(raw,2046),z.UGE(sig,1),z.ULT(sig,1<<53),z.If(regular,z.Or(raw==1,z.UGT(sig,1<<52)),sig==1<<52))
    observations=[('all_actual_to_decimal_checked_shift_counts_within_width',z.And(*[v for _,v in checks])),('actual_pow10_lookup_in_exact_normalized_table',z.And(env['k']>=-293,env['k']<=324)),('actual_scaled_shift_in_3_to_7',z.And(z.UGE(env['shift'],3),z.ULE(env['shift'],7))),('actual_scaled_significand_shift_has_no_lost_bits',z.LShR(env['scaled'],env['shift'])==sig),('actual_regular_half_ulp_shift_at_least_one',z.Implies(regular,z.UGE(env['half_shift'],1)))]
    result=[]
    for name,condition in observations:
        s=z.Solver();s.set(timeout=30000);s.add(domain,z.Not(condition));query=s.to_smt2();r=s.check();require(str(r)=='unsat','actual source domain obligation not UNSAT '+name+': '+str(r));result.append({'name':name,'actual':str(r),'query_smt2':query,'query':pin(query.encode())});print(name,r,flush=True)
    report={'schema':'hepta.audit.binary64-decimal-source-domain-1549.v1','exact_core':CORE,'source':pin(source),'verified_core':pin(checked.canonical_bytes),'actual_UNSAT_queries':result,'actual_checked_shift_sites':len(checks),'abstracted_previously_qualified_integer_helpers':abstract,'source_domain':'all finite nonzero binary64 raw exponent/significand/regular combinations (subnormals raw exponent 1); abstract helper values unrestricted for shift/index guard proofs','formal_full_decimal_semantic_equivalence_or_backend_refinement':False,'target_execution':False}
    _require_source_scope();require(not git('status','--short'),'source changed');raw=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n';out.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));print(pin(raw),pin(out.read_bytes()),flush=True)
if __name__=='__main__':main()
