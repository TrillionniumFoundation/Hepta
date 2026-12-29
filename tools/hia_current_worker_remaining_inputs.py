"""Prepared nominal, Safe Core, Core, typed and original Service-slot products.

Original producer receipts and paths remain intact. Two ordered native DAGs
capture complete prepared bytes, then publish the closed logical product set.
No prepared product is added to Core SOURCE_FILES or cold source authority.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import stat
from tools import hia_current_worker_producer_prelude as c
from tools.hia_current_worker_prepared_inputs import _write

ROOT=Path(__file__).resolve().parents[1]
READER='tools/hia_current_worker_remaining_inputs.py'
SCHEMA='hepta.hia.current-worker-remaining-inputs.v1'
KINDS=('nominal','safe','core','typed','service')
DOMAIN='prepared_products'
SCOPE={'core_checkout_modified':False,'prepared_products_are_core_sources':False,
 'original_receipts_rewritten':False,'worker_installation_qualified':False,'worker_request_qualified':False,
 'source_view_constructed':False,'requires_original_process_owner':True}

def definitions(kind):
    if kind=='nominal':
        from tools import hia_current_worker_nominal as module
        return module,module.NominalProduct,(module.PRODUCT,)
    if kind=='safe':
        from tools import hia_current_worker_safe_proof as module
        return module,module.SafeProduct,(module.PRODUCT,)
    if kind=='core':
        from tools import hia_current_worker_core_products as module
        return module,module.CoreProducts,module.PRODUCTS
    if kind=='typed':
        from tools import hia_current_worker_typed as module
        return module,module.TypedProducts,module.PRODUCTS
    if kind=='service':
        from tools import hia_current_worker_service_products as module
        return module,module.ServiceProducts,module.PRODUCTS
    raise ValueError('explicit remaining-product kind required')

def aliases(kind):
    module,_,names=definitions(kind)
    return {name:('current-producer-'+name) for name in names}

def records(kind,selected):
    module,cls,names=definitions(kind)
    c.require(type(selected) is cls,'actual current producer admission required')
    result=selected.records if kind in ('core','typed','service') else {module.PRODUCT:selected.report['product']}
    c.require(type(result) is dict and set(result)==set(names),'complete current product set required')
    return result

def prepared_recipe(kind,refs):
    from tools.hia_release_prelude_recipe import PreludeRecipe,decode_prelude,product_name
    names=tuple(aliases(kind).values())
    c.require(type(refs) is dict and set(refs)==set(names),'complete prepared product domain required')
    r=PreludeRecipe();views={}
    for name in names:
        product_name(name);c.modules()[1].checked_pin(refs[name])
        views[name]=r.source(DOMAIN+'/'+name)
        r.node(8,(r.length(views[name]),r.q(refs[name]['bytes'])))
        r.node(9,(views[name],),bytes.fromhex(refs[name]['sha256']))
    r.recapture_paths(tuple(DOMAIN+'/'+name for name in names))
    for name in names:r.publish(name,views[name],refs[name]['sha256'])
    plan=decode_prelude(r.binary())
    c.require(plan['imports']==() and plan['outputs']==names,'prepared DAG imported unproduced products')
    return r

def authority(context,selected,capture):
    _,_,_,manifest=c.modules();root,rows,_=manifest.core_inputs(capture,context)
    c.require(root==ROOT and not any(n==DOMAIN or n.startswith(DOMAIN+'/') for n in rows),
              'prepared product namespace overlaps actual Core sources')
    for name in (READER,'tools/hia_current_worker_prepared_inputs.py'):
        c.require(selected.sources.get(name)==c.digest(capture.read(ROOT/name)),
                  'prepared input code is outside matching cold source')

def config_for(kind,selected):
    cfg={'build_root':str(selected.folder),'compiler':selected.compiler,'cold_report':selected.cold_report}
    if kind=='core':cfg.update(nominal_root=str(selected.nominal.folder),safe_root=str(selected.safe.folder))
    if kind=='typed':cfg.update(nominal_root=str(selected.nominal.folder))
    return cfg

def select(kind,context,config):
    module,cls,_=definitions(kind)
    fields={'build_root','compiler','cold_report'}|({'nominal_root','safe_root'} if kind=='core' else {'nominal_root'} if kind=='typed' else set())
    c.require(type(config) is dict and set(config)==fields,'explicit original producer configuration required')
    options={k:v for k,v in config.items() if k!='build_root'}
    selected=module.admit(config['build_root'],context,**options)
    c.require(type(selected) is cls,'original producer returned another admission type')
    return selected

def prepare(kind,selected,output):
    module,cls,names=definitions(kind);original=records(kind,selected)
    output=c.canonical_path(output,fresh=True)
    c.require(not output.is_relative_to(ROOT) and not output.is_relative_to(selected.folder)
      and not selected.folder.is_relative_to(output),'prepared domain overlaps source or original native build')
    selected.recheck();capture=c.modules()[1].Capture();authority(selected.context,selected,capture)
    output.mkdir(mode=0o700)
    original,staged,relations,closed=_write(capture,output,original,{},aliases(kind),selected.recheck)
    first,second=prepared_recipe(kind,staged),selected.prelude()
    stage_paths=(module.PREPARED_PATH,module.RECIPE_PATH)
    c.require(stage_paths[0]!=stage_paths[1],'prepared and consuming stages must differ')
    stages={};products=c.modules()[0]
    for path,recipe in zip(stage_paths,(first,second),strict=True):
        target=output/'recipes'/path;target.parent.mkdir(parents=True,exist_ok=True)
        stages[path]=products.write_new(target,recipe.binary())
        c.require(capture.pinned(stages[path])==recipe.binary(),'prepared stage writeback differs')
    report={'schema':SCHEMA,'status':'CURRENT_REMAINING_PRODUCTS_PREPARED','kind':kind,
      'context':selected.context,'producer_config':config_for(kind,selected),'producer_admission':selected.report,
      'original_product_references':original,'prepared_products':staged,'relations':relations,
      'prepared_root':str(output/DOMAIN),'prepared_outputs_closed':closed,'stage_paths':list(stage_paths),
      'stages':stages,'source_view_inputs':{row['source_view_path']:{**row['prepared'],
          'physical':row['prepared_physical'],'authority_domain':'prepared-product'} for row in relations.values()},**SCOPE}
    reference=products.json_new(output/'PREPARED_INPUTS.json',report)
    c.require(capture.pinned(reference)==(json.dumps(report,sort_keys=True,indent=2)+'\n').encode(),
              'prepared manifest writeback differs')
    selected.recheck();capture.close()
    return report,reference

@dataclass(frozen=True)
class PreparedInputs:
    reference:dict
    capture:object
    original:object
    report:dict
    def recheck(self):
        self.original.recheck();self.capture.close()
        c.require({p.name for p in Path(self.report['prepared_root']).iterdir()}==set(self.report['prepared_products']),
                  'prepared product membership changed')

def admit_prepared(reference,context):
    capture=c.modules()[1].Capture();report=c.document(capture.pinned(reference))
    fields={'schema','status','kind','context','producer_config','producer_admission','original_product_references',
      'prepared_products','relations','prepared_root','prepared_outputs_closed','stage_paths','stages','source_view_inputs',*SCOPE}
    c.require(type(report) is dict and set(report)==fields and report['schema']==SCHEMA
      and report['status']=='CURRENT_REMAINING_PRODUCTS_PREPARED' and report['kind'] in KINDS
      and c.same(report['context'],context) and all(c.same(report[k],v) for k,v in SCOPE.items()),
      'closed prepared manifest and current source context required')
    kind=report['kind'];module,_,_=definitions(kind);selected=select(kind,context,report['producer_config'])
    authority(context,selected,capture);original=records(kind,selected);alias=aliases(kind)
    c.require(c.same(report['producer_admission'],selected.report)
      and c.same(report['original_product_references'],original),'prepared inputs lost original full producer admission')
    output=c.canonical_path(Path(reference['path']).parent)
    c.require(Path(reference['path']).name=='PREPARED_INPUTS.json' and not output.is_relative_to(ROOT)
      and report['prepared_root']==str(output/DOMAIN),'prepared products are outside fixed ordinary location')
    c.require(type(report['prepared_products']) is dict and set(report['prepared_products'])==set(alias.values())
      and type(report['relations']) is dict and set(report['relations'])==set(alias.values()),'prepared product set differs')
    view={};wanted_closed={}
    for name,ref in original.items():
        private=alias[name];prepared=report['prepared_products'][private]
        c.modules()[1].checked_pin(prepared)
        c.require(prepared['path']==str(output/DOMAIN/private),'prepared product leaves exact plain slot')
        raw=capture.pinned(ref);c.require(capture.pinned(prepared)==raw,'prepared bytes differ from original product')
        identity=capture.held[prepared['path']][1]
        c.require(stat.S_IMODE(identity['st_mode'])==0o400,'prepared product mode differs from exact read-only domain')
        row={'original':ref,'original_physical':capture.held[ref['path']][1],'prepared':prepared,
          'prepared_physical':identity,'mode':0o400,'source_view_path':DOMAIN+'/'+private,
          'authority_domain':'prepared-product','core_source_qualification_inherited':False,'bytes_equal':True}
        c.require(c.same(report['relations'][private],row),'prepared product identity or original relation differs')
        view[DOMAIN+'/'+private]={**prepared,'physical':identity,'authority_domain':'prepared-product'}
        wanted_closed[prepared['path']]={**prepared,'physical':identity,'mode':0o400}
    c.require(c.same(report['source_view_inputs'],view) and c.same(report['prepared_outputs_closed'],wanted_closed),
              'complete prepared source-view or closed output set differs')
    paths=[module.PREPARED_PATH,module.RECIPE_PATH]
    c.require(report['stage_paths']==paths and type(report['stages']) is dict and set(report['stages'])==set(paths),
              'prepared first stage and consumer adjacency differ')
    for path,recipe in zip(paths,(prepared_recipe(kind,report['prepared_products']),selected.prelude()),strict=True):
        ref=report['stages'][path]
        c.require(ref['path']==str(output/'recipes'/path) and capture.pinned(ref)==recipe.binary(),
                  'prepared stage bytes differ from complete source and product binding')
    result=PreparedInputs(reference,capture,selected,report);result.recheck();return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--action',choices=('prepare','admit'),required=True)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path)
    a=p.parse_args(argv);cfg=c.document(a.input.read_bytes())
    if a.action=='prepare':
        c.require(type(cfg) is dict and set(cfg)=={'kind','context','producer_config'} and a.output is not None,
                  'explicit original producer and new output required')
        _,ref=prepare(cfg['kind'],select(cfg['kind'],cfg['context'],cfg['producer_config']),a.output)
    else:
        c.require(type(cfg) is dict and set(cfg)=={'context','prepared_manifest'} and a.output is None,
                  'read admission requires original prepared manifest')
        ref=admit_prepared(cfg['prepared_manifest'],cfg['context']).reference
    print(json.dumps({'prepared_manifest':ref,'installation_qualified':False},sort_keys=True))

if __name__=='__main__':main()
