#!/usr/bin/env python3
"""Actual stock hosted intake of all tracked .hepta; bounded pure object emission only."""
import argparse,collections,gzip,hashlib,json,os,signal,struct,subprocess,sys
from pathlib import Path
CORE='87b25b5fff3c53f53fcf95fdd427c6c39100dd1d';TREE='93e9de68241374666e00042a584099f232c14c10'
SCALARS=frozenset({'bool','isize','usize'}|{f'{p}{n}' for p in ('u','i') for n in (8,16,32,64)})
PURE_OPS=frozenset({'const','int.add.checked','int.add.wrap','int.sub.checked','int.sub.wrap','int.mul.checked','int.mul.wrap','int.div.checked','int.rem.checked','int.cast','int.neg.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor','bit.not','bool.and','bool.or','bool.not','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','select','call'})
PURE_TERMS=frozenset({'ret','jump','branch','trap'})
NEGATIVE='docs/evidence/hia-audit-20261206/mcp-cold-onboarding/negative.hepta'
NEGATIVE_DOC='docs/evidence/hia-audit-20261206/mcp-cold-onboarding/README.zh-CN.md'
class CaseTimeout(Exception):pass
def alarm(*_):raise CaseTimeout('bounded inventory per-file 90-second deadline expired')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def git(r,*args):return subprocess.check_output(['git','-C',str(r),*args])
def dump(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def pathclass(path):
    if path.startswith('examples/hia_bootstrap/'):return 'current_bootstrap_source'
    if path.startswith('examples/'):return 'ordinary_example'
    if path.startswith('benchmarks/'):return 'benchmark_fixture'
    if path.startswith('formal/'):return 'formal_fixture'
    if path.startswith('tests/'):return 'test_fixture'
    if path.startswith('docs/'):return 'historical_documentation_evidence'
    if path.startswith('experiments/'):return 'experimental_or_historical_source'
    return 'other_tracked_source'
def declared(raw):
    first=next((ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith(b'#')),b'')
    if first.startswith(b'hia-asm.'):
        tokens=first.split(maxsplit=3);return {'kind':'assembly','header':tokens[0].decode('ascii',errors='backslashreplace'),'declared_schema':tokens[1].decode('ascii',errors='backslashreplace') if len(tokens)>1 else None,'stock_intake':'assemble_program'}
    if raw.lstrip().startswith(b'{'):
        try:
            j=json.loads(raw);schema=j.get('schema') if isinstance(j,dict) else None
        except (UnicodeError,ValueError):schema=None
        return {'kind':'json','header':None,'declared_schema':schema,'stock_intake':'verify_program'}
    return {'kind':'other_or_fragment','header':None,'declared_schema':None,'stock_intake':'assemble_program'}
def shape(program):
    fs=program['functions'];bs=[b for f in fs for b in f['blocks']];ops=[o for b in bs for o in b['ops']];types={v['type'] for f in fs for v in f['params']}|{v for f in fs for v in f['returns']}|{v['type'] for b in bs for v in b['params']}|{v['type'] for o in ops for v in o['out']};effects={e for f in fs for e in f['effects']};terms=collections.Counter(b['term']['op'] for b in bs);actualops=collections.Counter(o['op'] for o in ops)
    return {'schema':program['schema'],'functions':len(fs),'blocks':len(bs),'operations':len(ops),'opcode_counts':dict(actualops),'terminator_counts':dict(terms),'types':sorted(types),'effects':sorted(effects),'return_loans_present':any(x is not None for f in fs for x in f.get('return_loans',[]))}
def emission_scope(path,klass,s):
    reasons=[]
    if klass not in ('ordinary_example','benchmark_fixture','formal_fixture','test_fixture'):reasons.append('not ordinary current scalar example/test/benchmark/formal fixture')
    if any(x in path.lower() for x in ('selfhost_original','owner','loan','borrow','install','release','resource','host_region','artifact_session')):reasons.append('owner/resource/loan/install/historical fixture path excluded from emission')
    if s['operations']>64:reasons.append('over 64 total primitive operations')
    if not set(s['types'])<=SCALARS:reasons.append('not exclusively scalar types')
    if not set(s['effects'])<={'trap'}:reasons.append('effects outside pure trap subset')
    if s['return_loans_present']:reasons.append('return loan present')
    if not set(s['opcode_counts'])<=PURE_OPS:reasons.append('opcode outside explicit pure allowlist')
    if not set(s['terminator_counts'])<=PURE_TERMS:reasons.append('terminator outside pure CFG allowlist')
    return reasons
def inspect_elf(raw,machine):
    require(len(raw)>=64 and raw[:6]==b'\x7fELF\x02\x01','not ELF64 LE');require(struct.unpack_from('<2H',raw,16)==(1,machine),'ELF architecture/type mismatch');sh=struct.unpack_from('<Q',raw,40)[0];ent,num,sti=struct.unpack_from('<3H',raw,58);require(ent==64 and 0<sti<num<4096 and sh+ent*num<=len(raw),'ELF section table extent');rows=[struct.unpack_from('<IIQQQQIIQQ',raw,sh+i*ent) for i in range(num)]
    def data(i):
        v=rows[i];require(v[4]+v[5]<=len(raw),'section extent');return raw[v[4]:v[4]+v[5]]
    def st(table,off):
        require(0<=off<len(table),'section name out of range');end=table.find(b'\0',off);require(end>=off,'unterminated section name');return table[off:end].decode('ascii')
    names=[st(data(sti),v[0]) for v in rows];require(names.count('.text')==1,'unique text section expected');i=names.index('.text');v=rows[i];require(v[2]&4 and not v[2]&1 and v[5]>0,'nonwritable executable text section expected');text=data(i);return text,{'machine':machine,'ELF_type':'ET_REL','section_count':num,'text_section_flags':v[2],'text':pin(text),'relocation_section_bytes':sum(v[5] for v in rows if v[1] in (4,9))}
def error(e):return {'exception_type':type(e).__name__,'code':getattr(e,'code',None),'phase':getattr(e,'phase',None),'line':getattr(e,'line',None),'reason':str(e)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh outside source output required');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean Core required')
    sys.path.insert(0,str(core));from hepta.hia_program import verify_program,HIAProgramRejected
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine,HIAProgramNativeRejected
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,HIAProgramAArch64DirectRejected
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();entries=[]
    for item in git(core,'ls-tree','-rlz',TREE).split(b'\0'):
        if not item:continue
        m,path=item.split(b'\t',1);parts=m.decode().split();path=os.fsdecode(path)
        if path.endswith('.hepta'):
            mode,typ,blob,size=parts;require(mode=='100644' and typ=='blob','tracked regular HIA blob expected');entries.append((path,blob,int(size)))
    indexed=sorted(os.fsdecode(x) for x in git(core,'ls-files','-z','*.hepta').split(b'\0') if x);require(sorted(x[0] for x in entries)==indexed and len(entries)==725 and sum(x[2] for x in entries)==63174823,'exact tracked HIA inventory changed')
    negative_doc=(core/NEGATIVE_DOC).read_bytes();require(negative_doc==git(core,'show',CORE+':'+NEGATIVE_DOC) and '负控通过类型／Core 检查是预期现象'.encode() in negative_doc,'documented semantic negative expectation changed')
    rows=[];op_counts=collections.Counter();terms=collections.Counter();classes=collections.Counter();declared_schemas=collections.Counter();formats=collections.Counter();admitted_schemas=collections.Counter();refusals=collections.Counter();emit_counts=collections.Counter();status_counts=collections.Counter();byclass={};total_functions=total_blocks=total_ops=0
    signal.signal(signal.SIGALRM,alarm)
    for idx,(path,blob,size) in enumerate(entries,1):
        source=(core/path).read_bytes();require(not (core/path).is_symlink() and len(source)==size and hashlib.sha1(b'blob '+str(size).encode()+b'\0'+source).hexdigest()==blob,'actual tracked source bytes differ '+path)
        d=declared(source);klass=pathclass(path);classes[klass]+=1;formats[d['kind']+(':'+d['header'] if d['header'] else '')]+=1;declared_schemas[str(d['declared_schema'])]+=1
        row={'path':path,'git_blob':blob,'source':pin(source),'source_class':klass,**d};checked=None
        if path==NEGATIVE:row['documented_semantic_negative']={'expected_stock_type_admission':True,'not_equivalent_to_intended_baseline':True,'evidence_doc':NEGATIVE_DOC,'evidence_doc_pin':pin(negative_doc)}
        try:
            signal.alarm(90);checked=verify_program(source) if d['kind']=='json' else assemble_program(source,source_name=path)
            program=checked.as_dict();s=shape(program);row.update({'intake_status':'STOCK_VERIFIED','verified_core':pin(checked.canonical_bytes),'verified_shape':s,'structured_input':checked.structured_bytes is not None});require(checked.sha256==row['verified_core']['sha256'],'verified Core digest mismatch')
            admitted_schemas[s['schema']]+=1;op_counts.update(s['opcode_counts']);terms.update(s['terminator_counts']);total_functions+=s['functions'];total_blocks+=s['blocks'];total_ops+=s['operations']
        except HIAProgramRejected as exc:
            row.update({'intake_status':'STOCK_REFUSED','original_refusal':error(exc)});refusals[str(exc.code)]+=1;checked=None
        except CaseTimeout as exc:
            row.update({'intake_status':'INVENTORY_TIMEOUT_NOT_STOCK_REFUSAL','actual_error':error(exc)});checked=None
        except Exception as exc:
            row.update({'intake_status':'UNEXPECTED_RUNTIME_EXCEPTION_NOT_STOCK_REFUSAL','actual_error':error(exc)});checked=None
        finally:signal.alarm(0)
        status_counts[row['intake_status']]+=1;byclass.setdefault(klass,collections.Counter())[row['intake_status']]+=1
        if checked is not None:
            reasons=emission_scope(path,klass,s);row['object_emission_scope']={'eligible':not reasons,'exclusions':reasons}
            if not reasons:
                row['actual_direct_object_emission']={}
                for target,emitter,refused,machine in (('x86_64-unknown-linux-gnu',emit_program_machine,HIAProgramNativeRejected,62),('aarch64-unknown-linux-gnu',emit_program_aarch64_direct,HIAProgramAArch64DirectRejected,183)):
                    try:
                        signal.alarm(90);image=emitter(checked,target=target);text,info=inspect_elf(image.object_bytes,machine);require(image.core_sha256==checked.sha256 and text==image.text_bytes and image.sha256==pin(image.object_bytes)['sha256'],'actual pinned machine object or independent text mismatch')
                        result={'status':'STOCK_DIRECT_EMITTED_OBJECT_MEMORY_ONLY','object':pin(image.object_bytes),'independent_structure':info,'exports':list(image.exports),'native_executed':False}
                    except (refused,HIAProgramRejected) as exc:result={'status':'STOCK_DIRECT_REFUSED','original_refusal':error(exc),'native_executed':False}
                    except CaseTimeout as exc:result={'status':'EMITTER_TIMEOUT_NOT_STOCK_REFUSAL','actual_error':error(exc),'native_executed':False}
                    except Exception as exc:result={'status':'UNEXPECTED_EMITTER_EXCEPTION_NOT_STOCK_REFUSAL','actual_error':error(exc),'native_executed':False}
                    finally:signal.alarm(0)
                    row['actual_direct_object_emission'][target]=result;emit_counts[target+':'+result['status']]+=1
        rows.append(row)
        if idx%25==0 or idx==len(entries):print('INVENTORY_PROGRESS',idx,'/',len(entries),dict(status_counts),dict(emit_counts),flush=True)
    require(not git(core,'status','--short') and git(core,'rev-parse','HEAD').decode().strip()==CORE,'source changed')
    report={'schema':'hepta.audit.tracked-hia-stock-source-inventory-1750.v1','status':'ACTUAL_COMPLETE_TRACKED_SOURCE_ATTEMPTS_RECORDED','exact_commit':CORE,'exact_tree':TREE,'tracked_hepta_count':len(entries),'tracked_source_bytes':sum(x[2] for x in entries),'actual_stock_intake_attempts':len(rows),'input_format_counts':dict(formats),'declared_schema_counts_static_distinct_from_admission':dict(declared_schemas),'source_class_counts':dict(classes),'intake_status_counts':dict(status_counts),'intake_by_source_class':{k:dict(v) for k,v in byclass.items()},'actual_admitted_core_schema_counts':dict(admitted_schemas),'actual_verified_function_occurrences':total_functions,'actual_verified_block_occurrences':total_blocks,'actual_verified_operation_occurrences':total_ops,'actual_verified_opcode_counts':dict(op_counts),'actual_verified_terminator_counts':dict(terms),'stock_refusal_codes':dict(refusals),'actual_bounded_pure_emission_counts':dict(emit_counts),'bounded_pure_emission_eligible_files':sum(r.get('object_emission_scope',{}).get('eligible',False) for r in rows),'eligibility_scope':{'allowed_source_classes':['ordinary_example','benchmark_fixture','formal_fixture','test_fixture'],'maximum_total_operations':64,'scalar_types':sorted(SCALARS),'pure_opcodes':sorted(PURE_OPS),'allowed_effects':['trap'],'ordinary_only_no_bootstrap_historical_experimental_owner_resource_files':True,'stored_objects':False},'semantic_negative_fixture_admission_not_equivalence':True,'input_duplicates_counted_per_tracked_path':True,'actual_rows':rows,'actual_target_execution':False,'actual_owner_or_install_execution':False,'native_helper_selected':False,'production_qualified':False,'universal_backend_refinement_proved':False}
    _require_source_scope();out.mkdir(mode=0o700);raw=dump(report);z=gzip.compress(raw,compresslevel=9,mtime=0);(out/'TRACKED_HIA_ACTUAL_INVENTORY.json.gz').write_bytes(z);summary={k:v for k,v in report.items() if k!='actual_rows'};summary.update({'raw_actual_report':pin(raw),'compressed_report':pin(z)});(out/'PUBLIC_SUMMARY.json').write_bytes(dump(summary));print(json.dumps(summary,sort_keys=True),flush=True)
if __name__=='__main__':main()
