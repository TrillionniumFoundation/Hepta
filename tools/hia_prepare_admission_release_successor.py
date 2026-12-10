"""Exact five-source release successor for prepare request admission.

Current native source capture remains physical. These inverses are only for
complete historical source relationships. All 768 graph operations/edges and
the whole earlier metadata remain recoverable; no old semantic qualification
is transferred to the new library.
"""
from __future__ import annotations
import json,struct
from hashlib import sha256
from pathlib import Path
from tools import generate_hia_prepare_admission as admission
from tools import generate_hia_prepare_admission_packer as packer
from tools.hia_native_toolchain_binding import parse_graph,encode_graph

ROOT=Path(__file__).resolve().parents[1]
SELF='tools/hia_prepare_admission_release_successor.py'
METADATA='docs/HIA_NATIVE_GENERATION_PREPARE_RELEASE_BUILD.json'
GRAPH='examples/hia_bootstrap/release_stage_generation_prepare.hiastd'
NATIVE_PATHS=(admission.SOURCE,packer.SOURCE,admission.PLUMBING,METADATA,GRAPH)
CONSTANTS = {'admission_observations': {'bytes': 459135,
                            'path': 'formal-controls-v1/observations/observations.json',
                            'sha256': '54f16e0137fd1d023da253b06130d4a3d352987afd03b6bcb9331ea25dce5bb5'},
 'admission_record': {'bytes': 1940,
                      'sha256': '2ed7edfa24d1b0c6e68665d72108bee2c2f035b58c49d416816a462c975fce4f'},
 'after': {'docs/HIA_NATIVE_GENERATION_PREPARE_RELEASE_BUILD.json': {'bytes': 168312,
                                                                     'sha256': '1d8ae4a136cf069675fdbbac632decd201cbd7248552dcee5b36c9620dc0898c'},
           'examples/hia_bootstrap/generation_lease_owner_public_generation_packer.hepta': {'bytes': 201758,
                                                                                            'sha256': '457d42f96279f14857ff7a2d398e6adf4beef3660dcacc9ae08acce014fe2d71'},
           'examples/hia_bootstrap/generation_lease_owner_public_prepare.hepta': {'bytes': 172800,
                                                                                  'sha256': '27a2668a28263ad960bde16fd4981f42e483ba5708eebf6ddd2fbf093507048a'},
           'examples/hia_bootstrap/release_stage_generation_prepare.hiastd': {'bytes': 44769,
                                                                              'sha256': '5ceca91b72a24ee2e7ef7b337a11a9c5d3cf4615fa55f0fe7a8ca03235acce06'},
           'tools/hia_generation_public_prepare_plumbing.S': {'bytes': 47616,
                                                              'sha256': '5348c5b1080dec51eb404a43ae7a6af4dd1bf526cfda800804de21676cda6e35'}},
 'before': {'docs/HIA_NATIVE_GENERATION_PREPARE_RELEASE_BUILD.json': {'bytes': 46547,
                                                                      'sha256': '541c8378dfc210aa0e2c9ac16de63e7873d2fed99880c509b5b20ef93742ec68'},
            'examples/hia_bootstrap/generation_lease_owner_public_generation_packer.hepta': {'bytes': 190058,
                                                                                             'sha256': 'cccdf6df4a9394f0a578ce1203489c77dfe9d364828c553b6ceacdb8db26b301'},
            'examples/hia_bootstrap/generation_lease_owner_public_prepare.hepta': {'bytes': 157050,
                                                                                   'sha256': 'dd789894782962f006841e385b3e194e3420c88e75aba38bf25153ff96b0e0b6'},
            'examples/hia_bootstrap/release_stage_generation_prepare.hiastd': {'bytes': 44769,
                                                                               'sha256': '0c67a8e73ae78ef151be5cf50fc6356430e9b9a4f7319461e2c8a71209abc496'},
            'tools/hia_generation_public_prepare_plumbing.S': {'bytes': 47616,
                                                               'sha256': '68e6d4cd918cf7e9dc1b4abee833260091bae67d3b24eda3083a4a8e5f0aeb77'}},
 'literal_changes': [{'after': '00a3020000000000',
                      'before': '7a65020000000000',
                      'handle': 219,
                      'index': 319,
                      'label': 'owner.source.bytes'},
                     {'after': '27a2668a28263ad960bde16fd4981f42e483ba5708eebf6ddd2fbf093507048a',
                      'before': 'dd789894782962f006841e385b3e194e3420c88e75aba38bf25153ff96b0e0b6',
                      'handle': 217,
                      'index': 316,
                      'label': 'owner.source.sha256'},
                     {'after': '3dbf030000000000',
                      'before': 'bc6e030000000000',
                      'handle': 223,
                      'index': 325,
                      'label': 'owner.flat.bytes'},
                     {'after': 'a68d565d9ba4293993876f65b03e89042e8db746314cd0cb877a196a0421944a',
                      'before': '0c05084fd08344ac0b65cf3b764f839eb4f90fc46068e0803751086e70aa6c5b',
                      'handle': 221,
                      'index': 322,
                      'label': 'owner.flat.sha256'},
                     {'after': '1e14030000000000',
                      'before': '6ae6020000000000',
                      'handle': 211,
                      'index': 307,
                      'label': 'packer.source.bytes'},
                     {'after': '457d42f96279f14857ff7a2d398e6adf4beef3660dcacc9ae08acce014fe2d71',
                      'before': 'cccdf6df4a9394f0a578ce1203489c77dfe9d364828c553b6ceacdb8db26b301',
                      'handle': 209,
                      'index': 304,
                      'label': 'packer.source.sha256'},
                     {'after': 'fcfa020000000000',
                      'before': '1fca020000000000',
                      'handle': 215,
                      'index': 313,
                      'label': 'packer.flat.bytes'},
                     {'after': '456ee7662845c85a3be14887a0f67c32050ac9bb67e083dc834a13ccee7984e9',
                      'before': 'e8a2578db057d4e40451758ec420633f9cc107a68ff15881fe1e021dc4ca6715',
                      'handle': 213,
                      'index': 310,
                      'label': 'packer.flat.sha256'},
                     {'after': '5348c5b1080dec51eb404a43ae7a6af4dd1bf526cfda800804de21676cda6e35',
                      'before': '68e6d4cd918cf7e9dc1b4abee833260091bae67d3b24eda3083a4a8e5f0aeb77',
                      'handle': 463,
                      'index': 684,
                      'label': 'plumbing.source.sha256'},
                     {'after': 'e5fc020000000000',
                      'before': '08cc020000000000',
                      'handle': 487,
                      'index': 723,
                      'label': 'packer.wrapper.bytes'},
                     {'after': 'c2d04b7caa7df280042449e2e5d89162ae2ec0292195eb4165b8ac53861a5f04',
                      'before': 'f5861b744ec1eda8f165a61c639bd3a6e00ec837cc7d1bf7a074b560e00c5c29',
                      'handle': 486,
                      'index': 721,
                      'label': 'packer.wrapper.sha256'},
                     {'after': '60a1550000000000',
                      'before': 'df50550000000000',
                      'handle': 502,
                      'index': 743,
                      'label': 'object.packet.bytes'},
                     {'after': '3639614f750398f1058a62a254cda2b463af87d7a1229af0e41aabd771b963fc',
                      'before': '4c5d6d3b07e9c2a1af535017dd205c2f301084946074816fb63b3c110b70ac9c',
                      'handle': 500,
                      'index': 740,
                      'label': 'object.packet.sha256'},
                     {'after': '58c9550000000000',
                      'before': 'd878550000000000',
                      'handle': 507,
                      'index': 750,
                      'label': 'object.product.bytes'},
                     {'after': '0a3b64f98b236e79402d285800195c0e8c0ddfd65ee2ec756920960a2f9b0277',
                      'before': '9528323b12a4f9be1e68e970859df6a771dab5cbdfa99ef9cdf7626e129b5d43',
                      'handle': 505,
                      'index': 747,
                      'label': 'object.product.sha256'},
                     {'after': '10f3550000000000',
                      'before': '10a3550000000000',
                      'handle': 512,
                      'index': 757,
                      'label': 'library.product.bytes'},
                     {'after': '7cab9a6cd7f860a3cda0edc0e2c3d0a08c3ab78f7a73413c5fe88c36074ee3f7',
                      'before': '957af082da5810869c502d97a3022b0ecf1fb83d7f6d614aca86bb99916541ab',
                      'handle': 510,
                      'index': 754,
                      'label': 'library.product.sha256'},
                     {'after': '7891020000000000',
                      'before': 'd3b5000000000000',
                      'handle': 518,
                      'index': 766,
                      'label': 'metadata.bytes'},
                     {'after': '1d8ae4a136cf069675fdbbac632decd201cbd7248552dcee5b36c9620dc0898c',
                      'before': '541c8378dfc210aa0e2c9ac16de63e7873d2fed99880c509b5b20ef93742ec68',
                      'handle': 516,
                      'index': 763,
                      'label': 'metadata.sha256'}],
 'native_record': {'bytes': 99958,
                   'sha256': '502b94f7fda16fcf8549010a5d1d2245b60a32534a6f44a6c8f7e0a4b1cfbd4c'},
 'products': {'hia-generation-prepare.so': {'bytes': 5632784,
                                            'sha256': '7cab9a6cd7f860a3cda0edc0e2c3d0a08c3ab78f7a73413c5fe88c36074ee3f7'}}}

def pin(raw):
    if type(raw) is not bytes:raise ValueError('complete immutable bytes required')
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def need(condition,message):
    if not condition:raise ValueError(message)

def metadata(raw):
    need(pin(raw)==CONSTANTS['after'][METADATA],'complete current prepare metadata differs')
    record=json.loads(raw)
    need(record['schema']=='hepta.hia.prepare-admission-release-successor.v1'
         and record['native_construction_passed'] is True
         and record['first_admission_qualified'] is True
         and record['later_compiler_admission_migrated'] is False
         and record['complete_generation_semantics_qualified'] is False
         and record['whole_native_release_qualified'] is False,
         'prepare component qualification scope differs')
    historical=record['historical']['utf8'].encode('utf-8')
    need(pin(historical)==CONSTANTS['before'][METADATA]
         and record['historical']['path']==METADATA
         and record['historical']['identity']==pin(historical),
         'complete historical prepare metadata differs')
    actual=record['native_construction']['report']
    encoded=(json.dumps(actual,sort_keys=True,indent=2)+'\n').encode('utf-8')
    need(pin(encoded)==CONSTANTS['native_record']
         and record['native_construction']['identity']==pin(encoded),
         'complete actual native construction record differs')
    need(actual['schema']=='hepta.hia.prepare-admission-construction.v1'
         and actual['status']=='PASS'
         and actual['native_call_count']==85 and len(actual['native_calls'])==85
         and len(actual['modules'])==36 and len(actual['source_files'])==43
         and actual['all_36_modules_double_compile_identical'] is True
         and actual['old_complete_products_reproduced'] is True
         and actual['old_and_new_same_images_differ_only_in_fixed_admission_interval'] is True
         and actual['source_and_seed_unchanged'] is True
         and actual['whole_native_release_qualified'] is False,
         'actual native prepare construction scope differs')
    need(actual['current_products']==CONSTANTS['products'],
         'actual native library identities differ')
    control=record['admission_control']['report']
    control_raw=(json.dumps(control,sort_keys=True,indent=2)+'\n').encode('utf-8')
    need(pin(control_raw)==CONSTANTS['admission_record']
         and record['admission_control']['identity']==pin(control_raw)
         and record['admission_control']['methods']==20
         and record['admission_control']['skipped']==0
         and control['status']=='PASS' and control['exit_code']==0
         and control['source_unchanged'] is True and control['native_observations']==1267
         and control['full_release_qualified'] is False,
         'actual first-admission controls differ')
    need(record['admission_control']['observations']==CONSTANTS['admission_observations'],
         'complete native admission observation descriptor differs')
    return record

def metadata_predecessor(raw):
    if pin(raw)==CONSTANTS['before'][METADATA]:return raw
    record=metadata(raw)
    return record['historical']['utf8'].encode('utf-8')

def graph_forward(raw):
    need(pin(raw)==CONSTANTS['before'][GRAPH],'complete 768-node prepare predecessor differs')
    publications,nodes=parse_graph(raw)
    need(publications==1 and len(nodes)==768 and max(n[1] for n in nodes)==521,
         'complete original prepare graph domain differs')
    result=list(nodes)
    need(len(CONSTANTS['literal_changes'])==19,'exact prepare literal replacement domain differs')
    seen=set()
    for row in CONSTANTS['literal_changes']:
        index,handle=row['index'],row['handle']
        old,new=bytes.fromhex(row['before']),bytes.fromhex(row['after'])
        need(index not in seen and nodes[index]==(12,handle,(),old),
             'complete old prepare literal differs: '+row['label'])
        need(len(old)==len(new) and old!=new,'prepare literal replacement width differs')
        seen.add(index);result[index]=(12,handle,(),new)
    out=encode_graph(publications,result)
    need(pin(out)==CONSTANTS['after'][GRAPH]
         and len(out)==len(raw)<=1<<20,'complete current prepare graph differs')
    return out

def graph_predecessor(raw):
    if pin(raw)==CONSTANTS['before'][GRAPH]:return raw
    need(pin(raw)==CONSTANTS['after'][GRAPH],'unregistered complete prepare graph')
    publications,nodes=parse_graph(raw)
    need(publications==1 and len(nodes)==768 and max(n[1] for n in nodes)==521,
         'current prepare graph domain differs')
    result=list(nodes)
    for row in CONSTANTS['literal_changes']:
        i,h=row['index'],row['handle']
        old,new=bytes.fromhex(row['before']),bytes.fromhex(row['after'])
        need(nodes[i]==(12,h,(),new),'complete current prepare literal differs: '+row['label'])
        result[i]=(12,h,(),old)
    old=encode_graph(publications,result)
    need(pin(old)==CONSTANTS['before'][GRAPH] and graph_forward(old)==raw,
         'complete prepare graph inverse or replay differs')
    return old

def predecessor(path,raw):
    need(path in NATIVE_PATHS,'path is outside the exact prepare relationship')
    if pin(raw)==CONSTANTS['before'][path]:return raw
    need(pin(raw)==CONSTANTS['after'][path],'unregistered current prepare source: '+path)
    if path==admission.SOURCE:before=admission.source_predecessor(raw)
    elif path==packer.SOURCE:before=packer.predecessor(raw)
    elif path==admission.PLUMBING:before=admission.plumbing_predecessor(raw)
    elif path==METADATA:before=metadata_predecessor(raw)
    else:before=graph_predecessor(raw)
    need(pin(before)==CONSTANTS['before'][path],'complete prepare source predecessor differs: '+path)
    return before

def retained_reader(read):
    def previous(path):
        raw=read(path)
        return predecessor(path,raw) if path in NATIVE_PATHS else raw
    return previous

def checked_relations(root=ROOT,read=None):
    read=read or (lambda p:(Path(root)/p).read_bytes())
    rows={}
    for p in NATIVE_PATHS:
        raw=read(p)
        need(pin(raw)==CONSTANTS['after'][p],'current physical prepare endpoint differs: '+p)
        old=predecessor(p,raw);rows[p]={'before':pin(old),'after':pin(raw)}
    record=metadata(read(METADATA))
    # The original construction captured metadata/graph before this explicit
    # evidence binding. The other 41 actual source buffers remain current.
    for p,expected in record['native_construction']['report']['source_files'].items():
        raw=read(p)
        if p in (METADATA,GRAPH):raw=predecessor(p,raw)
        need(pin(raw)=={k:expected[k] for k in ('bytes','sha256')},
             'complete actual native construction input differs: '+p)
    return {'component_only':True,'whole_native_release_qualified':False,
            'native_paths':len(rows),'graph_nodes':768,'literal_changes':19,'relations':rows}

def generated(root=ROOT):
    root=Path(root)
    result=admission.generated(root)
    result.update(packer.generated(root))
    current_metadata=(root/METADATA).read_bytes();metadata(current_metadata)
    result[METADATA]=current_metadata
    result[GRAPH]=graph_forward(graph_predecessor((root/GRAPH).read_bytes()))
    need(set(result)==set(NATIVE_PATHS),'complete prepare output domain differs')
    for p,raw in result.items():
        need(pin(raw)==CONSTANTS['after'][p],'complete generated prepare endpoint differs: '+p)
    return result
