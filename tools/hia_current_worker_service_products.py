"""Admit eleven original Service-slot products before native publication.

Every original 20-second child and complete one-MiB output is reread. This
does not rewrite receipts, repack products or substitute a wider filter.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import stat
from tools import hia_current_worker_producer_prelude as c
from tools import build_hia_worker_service_slot as original
ROOT=Path(__file__).resolve().parents[1]
READER='tools/hia_current_worker_service_products.py'
PRODUCTS=tuple(original.PRODUCTS)
INPUT_NAMES={name:'current-producer-'+name for name in PRODUCTS}
RECIPE_PATH='examples/hia_bootstrap/release_stage_current_service_products.hiastd'
PREPARED_PATH='examples/hia_bootstrap/release_stage_prepared_current_service_products.hiastd'
SCHEMA='hepta.hia.current-worker-service-products-admission.v1'
SCOPE={'worker_installation_qualified':False,'service_slot_invocation_qualified':False,
 'worker_recovery_qualified':False,'original_receipts_rewritten':False,
 'requires_original_process_owner':True,'native_product_executions_during_admission':0}
SUFFIXES=('.input.bin','.output.bin','.request.json','.stdout.log','.stderr.log','.receipt.json')

def pack_stage(capture,folder,label,predecessor,predecessor_bytes,source,runner):
    c.require(type(label) is str and label in {f'pack-{i:02d}' for i,spec in enumerate(original.PRODUCTS.values()) if 'packer' in spec}
      and type(source) is bytes and 0<len(source)<=c.CAPACITY,'original Service-slot pack selection required')
    predecessor=c.canonical_path(predecessor);folder=c.canonical_path(folder)
    c.require(capture.read(predecessor,limit=c.CAPACITY)==predecessor_bytes,'original Service-slot packer changed')
    paths={s:folder/(label+s) for s in SUFFIXES};raw={s:c.read_bounded(capture,p,c.CAPACITY) for s,p in paths.items()}
    request,child,receipt=(c.document(raw[s]) for s in ('.request.json','.stdout.log','.receipt.json'))
    wanted={'format':'flat-x86-64','image':str(predecessor),'image_sha256':c.digest(predecessor_bytes),
      'source':str(paths['.input.bin']),'source_sha256':c.digest(source),'capacity':c.CAPACITY,
      'workspace_size':c.CAPACITY,'workspace_fill':0,'output':str(paths['.output.bin'])}
    additions={'case','input_sha256','input_bytes','artifact_sha256','format','runner_sha256','wall_elapsed_ns'}
    c.require(c.same(request,wanted) and type(child) is dict and type(receipt) is dict
      and set(receipt)==set(child)|additions and all(c.same(receipt[k],v) for k,v in child.items())
      and receipt.get('case')==label and receipt.get('status')=='returned'
      and type(receipt.get('abi_status')) is int and receipt['abi_status']==0
      and type(receipt.get('core_u32')) is int and 0<receipt['core_u32']<=c.CAPACITY
      and type(receipt.get('result_u64')) is int and receipt['result_u64']==receipt['core_u32']
      and receipt.get('return_encoding')=='zero-extended-u32' and receipt.get('source_unchanged') is True
      and receipt.get('forbidden_compiler_modules_loaded')==[] and c.same(receipt.get('limits'),c.LIMITS)
      and receipt.get('source_sha256')==receipt.get('input_sha256')==c.digest(source)
      and type(receipt.get('input_bytes')) is int and receipt['input_bytes']==len(source)
      and receipt.get('artifact_sha256')==receipt.get('image_sha256')==c.digest(predecessor_bytes)
      and receipt.get('format')=='flat-x86-64' and receipt.get('runner_sha256')==runner
      and type(receipt.get('wall_elapsed_ns')) is int and 0<receipt['wall_elapsed_ns']<20_000_000_000
      and raw['.input.bin']==source and raw['.stderr.log']==b'' and len(raw['.output.bin'])==c.CAPACITY
      and receipt.get('output_sha256')==c.digest(raw['.output.bin']),
      'original Service-slot pack request, complete stream or child bounds differ')
    product=original._check_pack_output(receipt,raw['.output.bin'],artifact=predecessor_bytes,source=source,capacity=c.CAPACITY)
    c.require(raw['.output.bin'][len(product):]==b'\xa5'*(c.CAPACITY-len(product)),
              'original Service-slot complete output tail changed')
    return product,receipt,raw['.output.bin'],{s:c.pin(paths[s],raw[s]) for s in SUFFIXES}

def admit(output,context,compiler,cold_report):
    capture,root,rows,sources,seed,cold=c.current_context(context,compiler,cold_report)
    c.require(root==ROOT==original.ROOT,'Service-slot producer belongs to another Core')
    output=c.canonical_path(output)
    c.require(not output.is_relative_to(ROOT),'Service-slot product directory overlaps Core')
    held={n:capture.read(root/n) for n in (*original.SOURCE_INPUTS,READER)}
    c.require(all(sources.get(n)==c.digest(raw) for n,raw in held.items()),'Service-slot source differs from matching cold')
    raw_report=capture.read(output/'BUILD.json');reported=c.document(raw_report)
    runner=c.digest(capture.read(c.modules()[0].compiler_api.CHILD));images={};compiled={};stages={}
    for index,path in enumerate(original.POLICY_INPUTS):
        label=f'source-{index:02d}'
        image,raw,receipt,files=c.native_stage(capture,output,label,Path(compiler['path']),seed,held[path],runner)
        images[path]=raw;stages[label]=files
        compiled[path]={'source':original.pin(held[path]),'image':c.pin(image,raw),'native_receipt':receipt}
    evidence={};records={};wanted={'BUILD.json'}
    for files in stages.values():wanted.update(Path(row['path']).name for row in files.values())
    for index,(name,spec) in enumerate(original.PRODUCTS.items()):
        parts=tuple(images[original.source_path(stem)] for stem in spec['sources'])
        if 'packer' not in spec:product,details=parts[0],{}
        else:
            label=f'pack-{index:02d}';path=original.source_path(spec['packer']);wire=original.product_frame(spec,parts)
            product,receipt,full,files=pack_stage(capture,output,label,Path(compiled[path]['image']['path']),images[path],wire,runner)
            stages[label]=files;wanted.update(Path(row['path']).name for row in files.values())
            request_path=output/(label+'.request.bin');full_path=output/(label+'.complete-output.bin')
            c.require(capture.read(request_path,limit=c.CAPACITY)==wire and capture.read(full_path,limit=c.CAPACITY)==full,
                      'original Service-slot retained pack buffers differ')
            wanted.update((request_path.name,full_path.name))
            details={'request':c.pin(request_path,wire),'complete_output':c.pin(full_path,full),
              'packer_source':path,'native_pack_receipt':receipt}
        details['complete_product_comparison']=original.verify_product(name,product,parts,held)
        details['application_sources']={original.source_path(stem):compiled[original.source_path(stem)] for stem in spec['sources']}
        if name=='service-slot-lease-entry.image.bin':
            binding=original.read_adapter_binding(held[original.source_path('entry_packer')],
              held['tools/hia_service_slot_lease_entry.S'],calls=3)
            details['deferred_configuration_adapter']={'adapter_bytes':binding[1],'adapter_sha256':binding[0].hex(),
              'call_holes':list(binding[2]),'entry_configuration_built':False}
        path=output/name;c.require(capture.read(path,limit=c.CAPACITY)==product
          and stat.S_IMODE(path.lstat().st_mode)==spec.get('mode',0o500),'Service-slot product bytes or mode differ')
        records[name]=c.pin(path,product);evidence[name]=details;wanted.add(name)
    expected={'schema':original.BUILD_SCHEMA,'status':'PASS_CURRENT_SERVICE_SLOT_PRODUCTS','compiler':compiler,
      'cold_report':cold_report,'sources':{n:original.pin(held[n]) for n in original.SOURCE_INPUTS},
      'products':records,'construction':{'compilations':compiled,'products':evidence,
        'native_compilations':len(compiled),'native_packs':len(PRODUCTS)-1},'inputs_closed':True,
      'worker_installation_qualified':False,'subject_published':False,'service_slot_invocation_qualified':False,
      'worker_recovery_qualified':False}
    c.require(c.same(reported,expected),'complete original Service-slot producer report differs')
    c.require({p.name for p in output.iterdir()}==wanted,'original Service-slot producer files are not closed')
    report={'schema':SCHEMA,'context':context,'compiler':compiler,'cold_report':cold_report,
      'original_report':c.pin(output/'BUILD.json',raw_report),'original_admission':reported,
      'original_stages':stages,'products':records,**SCOPE}
    selected=ServiceProducts(output,context,compiler,cold_report,capture,sources,report,records);selected.recheck();return selected

@dataclass(frozen=True)
class ServiceProducts:
    folder:Path
    context:dict
    compiler:dict
    cold_report:dict
    capture:object
    sources:dict
    report:dict
    records:dict
    def recheck(self):
        self.capture.close();c.require(c.modules()[0].compiler_api.source_manifest()==self.sources,
          'complete Service-slot Core source changed')
    def prelude(self):
        from tools.hia_release_prelude_recipe import PreludeRecipe
        self.recheck();r=PreludeRecipe()
        for name in PRODUCTS:
            row=self.records[name];raw=r.import_product(INPUT_NAMES[name])
            r.node(8,(r.length(raw),r.q(row['bytes'])));r.node(9,(raw,),bytes.fromhex(row['sha256']))
            r.publish(name,raw,row['sha256'])
        self.recheck();return r

def build(output,context,compiler,cold_report):
    capture,root,rows,sources,seed,cold=c.current_context(context,compiler,cold_report)
    c.require(root==ROOT==original.ROOT and sources.get(READER)==c.digest(capture.read(ROOT/READER)),
              'Service-slot builder is outside selected current source')
    try:original.build(Path(output),Path(compiler['path']),Path(cold_report['path']))
    finally:
        capture.close();c.require(c.modules()[0].compiler_api.source_manifest()==sources,
          'Service-slot source changed during original construction')
    return admit(output,context,compiler,cold_report)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--action',choices=('build','admit'),required=True)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(argv);cfg=c.document(a.input.read_bytes())
    c.require(type(cfg) is dict and set(cfg)=={'context','compiler','cold_report'},'explicit Service-slot source and compiler required')
    selected=(build if a.action=='build' else admit)(a.output,**cfg)
    print(json.dumps(selected.report,sort_keys=True))

if __name__=='__main__':main()
