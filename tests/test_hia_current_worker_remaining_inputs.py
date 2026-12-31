"""Prepared-domain controls with explicit synthetic producer boundaries.

Real files, full physical captures, complete DAG bytes and original dataclass
preludes are exercised. Producer admission and the source authority are
isolated fixtures here; no native build, cold or installation is qualified.
"""
from contextlib import contextmanager
import copy
from hashlib import sha256
import json
from pathlib import Path
import stat
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from tools import hia_current_worker_remaining_inputs as p
from tools import hia_current_worker_prepared_inputs as earlier
from tools.hia_current_worker_controller_products import Capture
from tools.hia_release_prelude_recipe import decode_prelude
from tools.hia_native_worker_recipe import _capture_paths

def finite_vm(raw,inputs,imports=None,on_capture=None):
    values,outputs,counts={},{},{}
    for op,identity,args,payload in decode_prelude(raw)['nodes']:
        if op==12:value=payload
        elif op==1:
            rows=[]
            for alias,path in _capture_paths(payload):
                counts[path]=counts.get(path,0)+1
                if on_capture is not None:on_capture(path,counts[path],inputs)
                rows.append(inputs[path])
            value=tuple(rows)
        elif op==4:value=values[args[0]][args[1]]
        elif op==11:value=(imports or {})[payload.decode()]
        elif op==17:value=struct.pack('<Q',len(values[args[0]]))
        elif op==8:
            if values[args[0]]!=values[args[1]]:raise ValueError('complete byte equality refused')
        elif op==9:
            if sha256(values[args[0]]).digest()!=payload:raise ValueError('complete digest refused')
        elif op==7:
            if args[1] and sha256(values[args[0]]).digest()!=values[args[1]]:raise ValueError('publication refused')
            outputs[payload.decode()]=values[args[0]]
        else:raise ValueError('finite interpreter refuses execution or unexpected operations')
        if identity:values[identity]=value
    return outputs

@contextmanager
def fixture(kind):
    module,cls,names=p.definitions(kind)
    with tempfile.TemporaryDirectory() as directory:
        base=Path(directory).resolve();folder=base/'native-fixture';folder.mkdir()
        context={'fixture':'synthetic-producer-boundary','native_qualified':False}
        sources={name:p.c.digest((p.ROOT/name).read_bytes()) for name in
          (p.READER,'tools/hia_current_worker_prepared_inputs.py')}
        compiler=p.c.pin(base/'fixture-compiler',b'fixture compiler')
        cold=p.c.pin(base/'fixture-cold',b'fixture cold')
        records={}
        for index,name in enumerate(names):
            path=folder/name;raw=('finite '+name+' '+str(index)).encode();path.write_bytes(raw);path.chmod(0o500)
            records[name]=p.c.pin(path,raw)
        report={'schema':'finite-producer-fixture','native_qualified':False,'products':records}
        if kind in ('nominal','safe'):report['product']=records[names[0]]
        report_path=folder/'BUILD.json';report_path.write_bytes(p.c.encoded(report))
        calls=[]
        def construct():
            capture=Capture();observed=p.c.document(capture.read(report_path,limit=1<<20))
            for row in records.values():capture.read(row['path'],limit=1<<20)
            fields={'folder':folder,'context':context,'compiler':compiler,'cold_report':cold,
                    'capture':capture,'sources':sources,'report':observed}
            if kind in ('nominal','safe','core','typed'):
                def recheck_session():
                    capture.close()
                    if products.compiler_api.source_manifest()!=sources:
                        raise ValueError('finite fixture source changed')
                fields['session']=SimpleNamespace(recheck=recheck_session)
            if kind in ('core','typed','service'):fields['records']=records
            if kind in ('core','typed'):
                fields['nominal']=SimpleNamespace(folder=base/'nominal-fixture',recheck=lambda:None)
            if kind=='core':fields['safe']=SimpleNamespace(folder=base/'safe-fixture',recheck=lambda:None)
            return cls(**fields)
        selected=construct()
        expected=p.config_for(kind,selected)
        def admission(build_root,actual_context,**kwargs):
            if actual_context!=context or build_root!=str(folder) or kwargs!={k:v for k,v in expected.items() if k!='build_root'}:
                raise ValueError('finite producer binding differs')
            calls.append((build_root,actual_context,kwargs));return construct()
        products,_,_,manifest=p.c.modules()
        with (patch.object(module,'admit',side_effect=admission),
              patch.object(module,'build',side_effect=AssertionError('read admission dispatched a build')),
              patch.object(products.compiler_api,'source_manifest',side_effect=lambda:dict(sources)),
              patch.object(manifest,'core_inputs',return_value=(p.ROOT,{'hepta/finite_source.py':{}},{}))):
            yield SimpleNamespace(base=base,folder=folder,module=module,cls=cls,names=names,context=context,
              sources=sources,selected=selected,records=records,report=report,report_path=report_path,
              output=base/'prepared',calls=calls,manifest=manifest)

def change_report(ref,change):
    path=Path(ref['path']);value=json.loads(path.read_bytes());change(value)
    path.chmod(0o600);raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode();path.write_bytes(raw);path.chmod(0o400)
    return p.c.pin(path,raw)

class RemainingPreparedTests(unittest.TestCase):
    def test_all_five_producer_classes_roundtrip_complete_physical_and_native_stage_bytes(self):
        for kind,size in (('nominal',1),('safe',1),('core',5),('typed',3),('service',11)):
            with self.subTest(kind=kind),fixture(kind) as f:
                report,ref=p.prepare(kind,f.selected,f.output);admitted=p.admit_prepared(ref,f.context);admitted.recheck()
                self.assertEqual(len(report['prepared_products']),size);self.assertEqual(len(f.calls),1)
                self.assertEqual(report['producer_admission'],f.report)
                first,second=[Path(report['stages'][name]['path']).read_bytes() for name in report['stage_paths']]
                view={name:Path(row['path']).read_bytes() for name,row in report['source_view_inputs'].items()}
                private=finite_vm(first,view);public=finite_vm(second,{},private)
                self.assertEqual(public,{name:Path(row['path']).read_bytes() for name,row in f.records.items()})
                self.assertEqual(decode_prelude(first)['imports'],())
                self.assertEqual(len(decode_prelude(first)['captures']),size*2)
                for private,row in report['relations'].items():
                    original=Path(row['original']['path']);prepared=Path(row['prepared']['path'])
                    self.assertNotEqual(original.stat().st_ino,prepared.stat().st_ino)
                    self.assertEqual(stat.S_IMODE(prepared.stat().st_mode),0o400)
                    self.assertEqual(prepared.stat().st_nlink,1)
                    self.assertEqual(f.selected.capture.limits[str(original)],1<<20)
                    self.assertEqual(admitted.capture.limits[str(prepared)],8<<20)
    def test_eight_groups_have_closed_distinct_ordered_stage_pairs(self):
        paths=[];private=[]
        for kind in p.KINDS:
            module,_,_=p.definitions(kind);paths.extend((module.PREPARED_PATH,module.RECIPE_PATH));private.extend(p.aliases(kind).values())
        for kind in earlier.KINDS:
            paths.append(earlier.paths(kind));private.extend(earlier.expected_names(kind))
        self.assertEqual(len(p.KINDS)+len(earlier.KINDS),8)
        self.assertEqual(len(paths),len(set(paths)));self.assertEqual(len(private),len(set(private)))
        self.assertLessEqual(2*(len(p.KINDS)+len(earlier.KINDS)),31)
    def test_select_preserves_exact_producer_configuration_and_original_build_root(self):
        for kind in p.KINDS:
            with self.subTest(kind=kind),fixture(kind) as f:
                selected=p.select(kind,f.context,p.config_for(kind,f.selected))
                self.assertIs(type(selected),f.cls);self.assertEqual(len(f.calls),1)
                bad=p.config_for(kind,f.selected);bad['unrecognized']=False
                with self.assertRaises(ValueError):p.select(kind,f.context,bad)
                self.assertEqual(len(f.calls),1)
    def test_unknown_kind_and_duck_typed_objects_are_not_admitted(self):
        for kind in ('../nominal','store',True,None):
            with self.subTest(kind=kind),self.assertRaises(ValueError):p.definitions(kind)
        for kind in p.KINDS:
            with self.subTest(kind=kind),self.assertRaises(ValueError):p.records(kind,SimpleNamespace(records={}))
    def test_complete_product_domain_is_required_before_capture(self):
        for kind in p.KINDS:
            module,_,names=p.definitions(kind);refs={value:p.c.pin('/finite/'+value,b'finite') for value in p.aliases(kind).values()}
            for extra in (False,True):
                wrong=copy.deepcopy(refs)
                if extra:wrong['unknown']=next(iter(refs.values()))
                else:wrong.pop(next(iter(wrong)))
                with self.subTest(kind=kind,extra=extra),self.assertRaises(ValueError):p.prepared_recipe(kind,wrong)
    def test_boolean_extents_digest_case_and_extra_pin_fields_are_rejected(self):
        for fields in ({'bytes':True},{'bytes':0},{'sha256':'A'*64},{'sha256':'a'*63},{'unknown':0}):
            refs={n:p.c.pin('/finite/'+n,b'finite') for n in p.aliases('service').values()}
            next(iter(refs.values())).update(fields)
            with self.subTest(fields=fields),self.assertRaises(ValueError):p.prepared_recipe('service',refs)
    def test_full_digest_extent_and_second_capture_are_enforced(self):
        for mode in ('digest','extent','recapture'):
            with self.subTest(mode=mode),fixture('service') as f:
                report,_=p.prepare('service',f.selected,f.output)
                first=Path(report['stages'][report['stage_paths'][0]]['path']).read_bytes()
                inputs={k:Path(v['path']).read_bytes() for k,v in report['source_view_inputs'].items()}
                name=next(iter(inputs));hook=None
                if mode=='digest':inputs[name]=b'X'+inputs[name][1:]
                elif mode=='extent':inputs[name]+=b'X'
                else:
                    def hook(path,count,values):
                        if count==2:values[path]=b'X'+values[path][1:]
                with self.assertRaises(ValueError):finite_vm(first,inputs,on_capture=hook)
    def test_prepared_location_must_not_overlap_original_or_checkout(self):
        with fixture('nominal') as f:
            for output in (f.folder/'child',p.ROOT/'finite-forbidden-child',f.folder):
                with self.subTest(output=output),self.assertRaises((ValueError,FileExistsError)):p.prepare('nominal',f.selected,output)
            self.assertFalse((f.folder/'child').exists());self.assertFalse((p.ROOT/'finite-forbidden-child').exists())
    def test_reserved_namespace_is_not_added_to_actual_core_authority(self):
        with fixture('typed') as f,patch.object(f.manifest,'core_inputs',return_value=(p.ROOT,{'prepared_products/forbidden':{}},{})):
            with self.assertRaises(ValueError):p.prepare('typed',f.selected,f.output)
            self.assertFalse(f.output.exists())
    def test_reader_must_be_part_of_matching_current_cold_source(self):
        with fixture('safe') as f:
            f.sources[p.READER]='0'*64
            with self.assertRaises(ValueError):p.prepare('safe',f.selected,f.output)
            self.assertFalse(f.output.exists())
    def test_incomplete_manifest_rejects_before_any_producer_read_admission(self):
        with fixture('nominal') as f:
            path=f.base/'PREPARED_INPUTS.json';raw=b'{"schema":"hepta.hia.current-worker-remaining-inputs.v1"}';path.write_bytes(raw)
            with self.assertRaises(ValueError):p.admit_prepared(p.c.pin(path,raw),f.context)
            self.assertEqual(f.calls,[])
    def test_scope_bits_types_and_unknown_report_fields_cannot_grant_authority(self):
        changes=({'worker_installation_qualified':True},{'original_receipts_rewritten':0},
                 {'prepared_products_are_core_sources':True},{'source_view_constructed':True},{'extra':False})
        for change in changes:
            with self.subTest(change=change),fixture('nominal') as f:
                _,ref=p.prepare('nominal',f.selected,f.output)
                ref=change_report(ref,lambda r:r.update(change))
                with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
                self.assertEqual(f.calls,[])
    def test_another_context_cannot_relabel_prepared_inputs(self):
        with fixture('core') as f:
            _,ref=p.prepare('core',f.selected,f.output)
            with self.assertRaises(ValueError):p.admit_prepared(ref,{'different':True})
            self.assertEqual(f.calls,[])
    def test_original_producer_report_must_match_fresh_admission(self):
        with fixture('typed') as f:
            _,ref=p.prepare('typed',f.selected,f.output)
            ref=change_report(ref,lambda r:r['producer_admission'].update(native_qualified=True))
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
            self.assertEqual(len(f.calls),1)
    def test_actual_original_receipt_change_is_not_hidden_by_a_prepared_copy(self):
        with fixture('safe') as f:
            _,ref=p.prepare('safe',f.selected,f.output)
            raw=dict(f.report);raw['changed_after_preparation']=True;f.report_path.write_bytes(p.c.encoded(raw))
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_complete_original_reference_is_preserved(self):
        with fixture('core') as f:
            _,ref=p.prepare('core',f.selected,f.output)
            def mutate(r):next(iter(r['original_product_references'].values()))['sha256']='0'*64
            ref=change_report(ref,mutate)
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_prepared_filename_cannot_be_redirected_to_another_product(self):
        with fixture('service') as f:
            _,ref=p.prepare('service',f.selected,f.output)
            def mutate(r):next(iter(r['prepared_products'].values()))['path']=str(f.folder/f.names[0])
            ref=change_report(ref,mutate)
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_replacement_with_identical_bytes_still_changes_physical_custody(self):
        with fixture('typed') as f:
            report,ref=p.prepare('typed',f.selected,f.output)
            path=Path(next(iter(report['prepared_products'].values()))['path']);other=f.base/'replacement'
            other.write_bytes(path.read_bytes());other.chmod(0o400);other.replace(path)
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_write_permission_cannot_be_reauthorized_by_rehashing_report(self):
        with fixture('service') as f:
            report,ref=p.prepare('service',f.selected,f.output)
            path=Path(next(iter(report['prepared_products'].values()))['path']);path.chmod(0o600)
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_relations_and_complete_source_view_rows_are_exact(self):
        for target in ('relations','source_view_inputs','prepared_outputs_closed'):
            with self.subTest(target=target),fixture('typed') as f:
                _,ref=p.prepare('typed',f.selected,f.output)
                ref=change_report(ref,lambda r:r[target].pop(next(iter(r[target]))))
                with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_evidence_domain_cannot_be_changed_into_core_source(self):
        with fixture('service') as f:
            _,ref=p.prepare('service',f.selected,f.output)
            def mutate(r):next(iter(r['relations'].values()))['core_source_qualification_inherited']=True
            ref=change_report(ref,mutate)
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_prepared_stage_must_precede_its_exact_consumer(self):
        with fixture('core') as f:
            _,ref=p.prepare('core',f.selected,f.output)
            ref=change_report(ref,lambda r:r['stage_paths'].reverse())
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_full_generated_stage_cannot_be_rehashed_after_mutation(self):
        with fixture('nominal') as f:
            report,ref=p.prepare('nominal',f.selected,f.output);name=report['stage_paths'][0]
            path=Path(report['stages'][name]['path']);path.chmod(0o600);raw=path.read_bytes()+b'x';path.write_bytes(raw);path.chmod(0o400)
            ref=change_report(ref,lambda r:r['stages'].__setitem__(name,p.c.pin(path,raw)))
            with self.assertRaises(ValueError):p.admit_prepared(ref,f.context)
    def test_membership_and_bytes_remain_closed_after_read_admission(self):
        for change in ('member','bytes'):
            with self.subTest(change=change),fixture('service') as f:
                report,ref=p.prepare('service',f.selected,f.output);admitted=p.admit_prepared(ref,f.context)
                if change=='member':(Path(report['prepared_root'])/'unknown').write_bytes(b'unknown')
                else:
                    path=Path(next(iter(report['prepared_products'].values()))['path']);path.chmod(0o600);path.write_bytes(b'changed')
                with self.assertRaises(ValueError):admitted.recheck()
    def test_each_new_read_admission_rechecks_the_producer(self):
        with fixture('service') as f:
            _,ref=p.prepare('service',f.selected,f.output)
            first=p.admit_prepared(ref,f.context);second=p.admit_prepared(ref,f.context)
            self.assertEqual(len(f.calls),2);self.assertIsNot(first.capture,second.capture)
            self.assertIsNot(first.original.capture,second.original.capture)
    def test_all_source_and_installation_authority_claims_remain_false(self):
        for name,value in p.SCOPE.items():
            if name!='requires_original_process_owner':self.assertIs(value,False)
        self.assertIs(p.SCOPE['requires_original_process_owner'],True)

if __name__=='__main__':unittest.main()
