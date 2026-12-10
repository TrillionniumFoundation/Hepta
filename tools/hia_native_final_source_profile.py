"""Exact final source composition; no qualification is inherited."""
from __future__ import annotations
from contextlib import contextmanager
import json
from pathlib import Path
from tools import hia_native_retirement_source_profile as previous
from tools import hia_proof_constructor_successor as proof
from tools import generate_hia_core_register_bindings as register
ROOT=Path(__file__).resolve().parents[1]
SELF='tools/hia_native_final_source_profile.py'
DOCUMENT='docs/HIA_NATIVE_SOURCE_COMPOSITION.json'
AUTHOR='tools/generate_hia_native_final_source_composition.py'
PROFILE='native-proof-retirement-register-source-v1'
OPERATOR_PROFILE='native-proof-retirement-register-common-operator-source-v1'
AUTHORITY,COLD_FILES,CONTRACT=previous.AUTHORITY,previous.COLD_FILES,previous.CONTRACT
STAGE_TABLE,RETIRED=previous.STAGE_TABLE,previous.RETIRED
SOURCE_COUNT,PARENT_SOURCE_COUNT=1878,1876
ADDITIONS=('docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json','examples/hia_bootstrap/core_cli/register_relay.hepta')
PREVIOUS_PIN = (15692, '6ea29caea5e8a193dda25724e5d1d83a9e8f76db7aec025d0376f438fb677516')
DOCUMENT_PIN = (8172, '1a67fbc4f09a40e8c61f26344446cc98f686c319a098466573d3fa30a5849e06')
AUTHORITY_PIN = (112859, 'f9ee94c7937c40ef68aacac70bcebd9a799ea920e22d99f90fced558f2d380ec')
COLD_PIN = (112837, 'c127eab28922f36cb43ba2d4d53231d5c438362ca7b11bc9d3e10c1164cc9a5f')
TABLE_PINS = {'combined_36_proof_register': (122590, '40f04a44f6c2aa772428da1559396bf45c9df06d234ce8b21eb6e7faaa08e204'), 'proof_37': (127277, '78c6895fe8704167612fb3cf94518c1508ead81a30c8dab849f853a1c151fcde'), 'register_37': (127360, '719dbbdfee987004e0ce8bb565384a496efd8b0a9f769c276db77d5c7737420a'), 'retained_37': (127223, 'cf2f4102190d7059288d3728cbd09bb06deb60ca891fb5ee78532483566f0a14'), 'retired_36': (122399, '57ea8d0500c87262044af4e40a0fa6589e0c68bb2aea9881222fb1207b3f11de'), 'retired_36_proof': (122453, '3ac14a19e7a363d71bee97f8bee41d4dfc412d65d5b264ab10c2ff7ab6cc8b97')}
READER_PINS = {'tools/hia_native_retirement_source_profile.py': (15692, '6ea29caea5e8a193dda25724e5d1d83a9e8f76db7aec025d0376f438fb677516'), 'tools/hia_public_typed_source_profile.py': (11268, '4b4081d0fc20532d3b017c865efa0dc16ff0cc0e03b8dbb8360d06cd27c8adcd'), 'tools/hia_proof_constructor_successor.py': (9412, '5bb55afc2ef59c83a3c3ecd9d3215e628fa04cd5d456375a3ac54e5f05ca016a'), 'tools/generate_hia_core_register_bindings.py': (17073, '55b350c28776ccecc3afb2c91956b07b463bbf90b7ef86b71c5c1f4957007e53'), 'tools/generate_hia_release_extension_catalog.py': (13061, '3b7bb533e29e4af932dace029ffdb120be78282537f0b5ecadc56f6905b928c2'), 'tools/hia_native_release_dependencies.py': (14361, '35a3f2bd0efe29f9dbce70dc7a98bbe2fb77001647c96bab7c7fc27f5ae43451'), 'tools/hia_native_worker_source_authority.py': (7697, 'd56f76367d941171bd18ba893dbeb888e2dd46aa793e4e427746fd3782f3868b'), 'tools/build_hia_native_distribution.py': (51201, 'da2bb4145aeecd99657edd251a6db5bfe8a3be2c880bce68d0651951d1408174')}
ADDITION_PINS = {'docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json': (83673, '4d3e017a8b920dea3f54d2c430cdb000d1d7fb6474fccf38c35d5c3627566730'), 'examples/hia_bootstrap/core_cli/register_relay.hepta': (20645, '150661654ffafe26f56a29d24a028f599c9abdea8f7d737f9dacd74d5b1129ec')}
QUALIFICATION = {'native_production_qualified': False, 'whole_cold_qualified': False, 'whole_native_delivery_qualified': False, 'installed_worker_qualified': False, 'historical_qualification_transferred': False}
EXECUTED_SOURCE=Path(__file__).read_bytes()
require,pin,encoded=previous.require,previous.pin,previous.encoded
SERVICE,common=previous.SERVICE,previous.common
# The unchanged original publication constructor uses this retained service.
current=previous.previous.current
METADATA,CURRENT_METADATA=previous.METADATA,previous.CURRENT_METADATA
operator,RETAINED_RECEIPT=previous.operator,previous.RETAINED_RECEIPT
RECEIPT_PATH=previous.RECEIPT_PATH
metadata_predecessor,checked_receipt=previous.metadata_predecessor,previous.checked_receipt
receipt_function=previous.receipt_function
SOURCES=tuple(dict.fromkeys((*previous.SOURCES,SELF,DOCUMENT,*READER_PINS,*ADDITIONS,
 proof.OLD_METADATA,proof.RECIPE,register.TABLE_BEFORE,
 'examples/hia_bootstrap/release_stage_core.hiastd')))

def canonical(value):
    return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()

def checked_previous():
    require((ROOT/SELF).read_bytes()==EXECUTED_SOURCE,'executing final selector differs')
    require(pin(Path(previous.__file__).read_bytes())==PREVIOUS_PIN,'complete retirement reader differs')
    previous.checked_previous()
    require(ADDITIONS==tuple(sorted(set(ADDITIONS)))
            and SOURCE_COUNT==PARENT_SOURCE_COUNT+len(ADDITIONS)
            and not set(ADDITIONS)&set(RETIRED),'explicit final source domain differs')
    for name,expected in READER_PINS.items():
        require(pin((ROOT/name).read_bytes())==expected,'complete original reader differs: '+name)

def checked_document(raw=None):
    checked_previous()
    raw=(ROOT/DOCUMENT).read_bytes() if raw is None else raw
    require(type(raw)is bytes and pin(raw)==DOCUMENT_PIN,'complete composition relation differs')
    value=json.loads(raw)
    require(canonical(value)==raw and value['schema']=='hepta.hia.native-source-composition.v1'
            and value['profile']==PROFILE and value['native_source_count']==SOURCE_COUNT
            and value['native_cold_source_count']==SOURCE_COUNT-1
            and tuple(value['additions'])==ADDITIONS
            and value['qualification']==QUALIFICATION,'composition scope differs')
    return value

def _inverse(raw,*,cold):
    checked_document()
    key,expected=('files',COLD_PIN) if cold else ('paths',AUTHORITY_PIN)
    require(type(raw)is bytes and pin(raw)==expected,'complete final catalog differs')
    value=json.loads(raw)
    fields={'schema','mode','files'} if cold else {'schema','paths'}
    schema='hepta.hia.native-source-files.v1' if cold else 'hepta.hia.native-source-authority.v1'
    require(type(value)is dict and set(value)==fields and value['schema']==schema
            and (not cold or value['mode']=='native_only')
            and type(value[key])is list and len(value[key])==SOURCE_COUNT-int(cold)
            and value[key]==sorted(set(value[key])) and canonical(value)==raw
            and set(ADDITIONS)<=set(value[key]) and not set(RETIRED)&set(value[key])
            and (not cold or CONTRACT not in value[key]),'closed final source domain differs')
    parent=canonical(dict(value,**{key:[n for n in value[key] if n not in ADDITIONS]}))
    require(pin(parent)==(previous.COLD_PIN if cold else previous.AUTHORITY_PIN),
            'complete retirement catalog predecessor differs')
    (previous.inverse_cold if cold else previous.inverse_authority)(parent)
    require(canonical(dict(json.loads(parent),
            **{key:sorted([*json.loads(parent)[key],*ADDITIONS])}))==raw,
            'complete final catalog forward replay differs')
    if cold:
        authority=canonical({'schema':'hepta.hia.native-source-authority.v1',
                             'paths':sorted([*value[key],CONTRACT])})
        require(pin(authority)==AUTHORITY_PIN and inverse_authority(authority),
                'cold domain differs from authority minus contract')
    return parent

def inverse_authority(raw):
    return _inverse(raw,cold=False)

def inverse_cold(raw):
    return _inverse(raw,cold=True)

def _compose(raw,*,cold):
    checked_document()
    expected=COLD_PIN if cold else AUTHORITY_PIN
    parent_pin=previous.COLD_PIN if cold else previous.AUTHORITY_PIN
    inverse=inverse_cold if cold else inverse_authority
    require(type(raw)is bytes,'complete immutable catalog required')
    if pin(raw)==expected:
        inverse(raw)
        return raw
    require(pin(raw)==parent_pin,'complete retirement catalog required')
    (previous.inverse_cold if cold else previous.inverse_authority)(raw)
    value=json.loads(raw);key='files' if cold else 'paths'
    require(not set(ADDITIONS)&set(value[key]),'final addition already exists')
    result=canonical(dict(value,**{key:sorted([*value[key],*ADDITIONS])}))
    require(inverse(result)==raw,'complete catalog inverse differs')
    return result

def compose_authority(raw):
    return _compose(raw,cold=False)

def compose_cold(raw):
    return _compose(raw,cold=True)

def _group(raw,number):
    selected=[row for row in raw.splitlines(keepends=True)[1:]
              if int(row.split(b'\t')[1])==number]
    block=b''.join(selected)
    require(block and raw.count(block)==1,'complete stage group missing or noncontiguous')
    return block

def _replace_group(raw,number,before,after):
    old,new=_group(before,number),_group(after,number)
    require(_group(raw,number)==old and raw.count(old)==1,'complete stage group preimage differs')
    result=raw.replace(old,new,1)
    require(_group(result,number)==new,'complete stage group replacement differs')
    return result

def stage_tables(document=None):
    checked_document()
    historical=(ROOT/previous.DOCUMENT).read_bytes() if document is None else document
    require(type(historical)is bytes and pin(historical)==previous.DOCUMENT_PIN,
            'complete retirement historical relation differs')
    old=json.loads(historical)['original_source_table']['utf8'].encode('ascii')
    require(pin(old)==TABLE_PINS['retained_37'],'complete original 37-stage table differs')
    proof37=proof.source_table_forward(old)
    require(proof.source_table_predecessor(proof37)==old,'original complete proof inverse differs')
    register37=register.table_transform(old)
    require(register.table_predecessor(register37,ROOT)==old,'original complete register inverse differs')
    require(_replace_group(old,18,old,proof37)==proof37
            and _replace_group(old,3,old,register37)==register37,
            'original mutation escapes its complete stage group')
    from tools.generate_hia_release_extension_catalog import generated_table
    retired,report=generated_table(ROOT,source_table=old)
    require(previous.inverse_stage_table(retired,historical)==old
            and report['stages']==36 and report['publications']==152,
            'original complete retirement author replay differs')
    retired_proof=_replace_group(retired,18,old,proof37)
    combined=_replace_group(retired_proof,3,old,register37)
    values={'retained_37':old,'proof_37':proof37,'register_37':register37,
            'retired_36':retired,'retired_36_proof':retired_proof,
            'combined_36_proof_register':combined}
    require({name:pin(raw) for name,raw in values.items()}==TABLE_PINS,
            'complete ordered composition endpoints differ')
    return values

def inverse_stage_table(raw,document=None):
    require(type(raw)is bytes and pin(raw)==TABLE_PINS['combined_36_proof_register'],
            'complete combined source table differs')
    tables=stage_tables(document)
    # Old strict readers receive only their exact, reconstructed full endpoints.
    no_register=_replace_group(raw,3,tables['register_37'],tables['retained_37'])
    require(no_register==tables['retired_36_proof'],'whole register-to-proof inverse differs')
    retired=_replace_group(no_register,18,tables['proof_37'],tables['retained_37'])
    require(retired==tables['retired_36'],'whole proof-to-retirement inverse differs')
    historical=(ROOT/previous.DOCUMENT).read_bytes() if document is None else document
    parent=previous.inverse_stage_table(retired,historical)
    require(parent==tables['retained_37'],'complete original 37-stage inverse differs')
    return parent

def compose_stage_table(raw):
    tables=stage_tables()
    require(type(raw)is bytes and raw in (tables['retained_37'],tables['combined_36_proof_register']),
            'explicit complete stage-table endpoint required')
    result=tables['combined_36_proof_register']
    require(inverse_stage_table(result)==tables['retained_37'],'whole table round trip differs')
    return result

def checked_release_sources(root=ROOT):
    root=Path(root).resolve(strict=True)
    require(root==ROOT,'final release sources require their executing checkout')
    from tools.generate_hia_release_extension_catalog import generated_table
    from tools.hia_native_release_dependencies import release_dependencies,read_recipe,check_source_files
    raw=(root/STAGE_TABLE).read_bytes()
    inverse_stage_table(raw)
    replay,report=generated_table(root,source_table=raw)
    require(replay==raw and report['stages']==36 and report['publications']==152,
            'actual current release catalog replay differs')
    release=release_dependencies(root)
    paths=tuple(json.loads((root/AUTHORITY).read_bytes())['paths'])
    inverse_authority((root/AUTHORITY).read_bytes())
    require(len(release['required_sources'])==973
            and set(release['required_sources'])<=set(paths)
            and set(ADDITIONS)<=set(release['required_sources']),
            'actual final release dependency closure differs')
    check_source_files(root,release['required_sources'])
    core=read_recipe((root/'examples/hia_bootstrap/release_stage_core.hiastd').read_bytes())
    checked_proof=read_recipe((root/proof.RECIPE).read_bytes())
    require(register.SOURCE in core['sources'] and proof.METADATA in checked_proof['sources'],
            'actual native DAG omits a registered source capture')
    proof.metadata(lambda name:(root/name).read_bytes())
    proof.predecessor((root/proof.RECIPE).read_bytes(),lambda name:(root/name).read_bytes())
    return dict(report,required_sources=len(release['required_sources']),
                native_source_count=len(paths),whole_native_delivery_qualified=False)

@contextmanager
def custody(root=ROOT,*,sources=SOURCES):
    checked_previous()
    with common.custody(root,sources=tuple(sources)) as rows:
        require(rows.get(SELF,(EXECUTED_SOURCE,))[0]==EXECUTED_SOURCE,
                'final selector differs from actual capture')
        yield rows

def _checked_authors(rows):
    checked_document(rows[DOCUMENT][0])
    for name,expected in READER_PINS.items():
        require(pin(rows[name][0])==expected,'captured complete reader differs: '+name)
    def to_public_authority(raw):
        return previous.inverse_authority(inverse_authority(raw))
    def to_public_cold(raw):
        return previous.inverse_cold(inverse_cold(raw))
    retained=SERVICE.retained_function(previous,'_checked_authors',PREVIOUS_PIN,
        {'checked_previous':checked_previous,'inverse_authority':to_public_authority,
         'inverse_cold':to_public_cold,'inverse_stage_table':inverse_stage_table})
    retained(rows)
    checked_release_sources(ROOT)

def current_physical_sources(root=ROOT):
    # Keep the original whole descriptor capture and terminal readback body.
    # Its 64-MiB full-source ceiling and the separate 1-MiB receipt stay intact.
    capture=SERVICE.retained_function(previous,'current_physical_sources',PREVIOUS_PIN,
        {'ROOT':ROOT,'custody':custody,'_checked_authors':_checked_authors})
    rows=capture(root)
    require(len(rows)==SOURCE_COUNT and set(ADDITIONS)<=set(rows),'actual physical domain differs')
    require({name:(rows[name]['bytes'],rows[name]['sha256']) for name in ADDITIONS}==ADDITION_PINS,
            'actual native addition bytes differ')
    return rows

def graph(root=ROOT,*,entry=True):
    with custody(root) as rows:
        _checked_authors(rows)
        return common._graph_scope()['graph'](root,entry=entry)

def construction_function():
    return SERVICE.retained_function(previous,'construction_function',PREVIOUS_PIN,
        {'checked_previous':checked_previous,'graph':graph,
         'compose_authority':compose_authority})()

def generate(root=ROOT,entry=True):
    selected=SERVICE.retained_function(previous,'generate',PREVIOUS_PIN,
        {'custody':custody,'_checked_authors':_checked_authors,
         'construction_function':construction_function,'PROFILE':PROFILE,
         'SOURCE_COUNT':SOURCE_COUNT,'OPERATOR_PROFILE':OPERATOR_PROFILE})
    result=selected(root,entry=entry)
    result['native_final_source_profile']=result.pop('native_retirement_source_profile')
    result['native_final_source_count']=result.pop('native_retirement_source_count')
    return result

def main():
    checked_previous()
    return SERVICE.retained_function(common,'main',previous.previous.COMMON_SOURCE_PIN,
        {'generate':generate,'graph':graph,'PROFILE':OPERATOR_PROFILE})()

if __name__=='__main__':
    main()
