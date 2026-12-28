"""Validate redacted catalogs, selectors, original gate results and reviewed evidence hashes."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parent
BASE = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'
RUNTIME = '38390c14a411840473924fc1e4f115adc921e4ca'
TREE = 'bbc319055b711f569106284406e083f36961cca1'
HEPTA = 'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e'
BINARY = 'd261922517ce9639795906e47fa20fcd8ed71ab8e30f25a89a08c449cb9147f7'
CATALOG = '3e97237b1cecfcee2d9cb512fcbb34cc2b386909772f8dbf90dbfcb40af1932a'
CONTRACT = '2879afddda15215f420ad8085ddfcc5d55d4a8152d2398c6c97b5150d12779f1'
HIA = 'e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9'
WORKER = 'b1c73a93644d074c186c790aa8d18690ed2b343f741a434e42d1ad84779e6a02'
MANIFEST = 'ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e'
IMAGE = 'b684aaa4de74f6f2661b2454807f1601fb6156a1880c86d5d35e5220512c0445'
CASES = {
    'word': ('borrowed-word', 1249287, '903784f98b6929a2f36f928b360b07ee45c0f7ae4e9482ba33a282f40808a8e0',
             '8d9dfe6ad35368767ce99f43927e1fb8c58825ea82dc38d75a0d80ffff693b85'),
    'ranges': ('borrowed-ranges', 1249713, '0e309994711f2073b98de256641b41e1bcd4cdc218fda5608286a354d816c1fa',
               'ab4abf53a499c3a80c814127dcff5d3dbfa1a72187320c75b3cada0aa643d6fa'),
    'depth4': ('scalar-call', 1250713, '682204c7d59971401c5cdc040db6b1322c0f37d57789bdc0f9b5016244805c94',
               '5ccc3626cded7644a68fa3003344f75ad8f64b5efe25f6f3e73c5137b1bb0385')}
PINS = {
    'word':'14f940f34d90a310b918dccb18f1464f6e426befd9852ef10a18c06df04a63cd',
    'ranges':'7e64100a4b916ed0963fc614354c5dfe2d3ffb04d357327062170a6401f9cc3e',
    'depth4':'17bef6cc78a8d8edeeb20c7e82d3243f4472095986dd7c6bee940ebfd00eff48',
    'ordinary':'f488abd733172b1961f74a990cd0f43060b82281ee9eada506d0f96420b5f7cd',
    'reference':'bf4683f53773926925ba4c4886cd399e239b60da03c3eb53b89b5f127bb91dc8'}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def canonical(value):
    return json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':')).encode()


def compare(row, expected, dynamic=()):
    require(set(row) == set(expected) | set(dynamic), 'member set')
    for name in dynamic:
        require(type(row[name]) is str and re.fullmatch('[0-9a-f]{64}',row[name]) and
                len(set(row[name])) >= 8, name)
    require(canonical({k:row[k] for k in expected}) == canonical(expected), 'recorded identity')


def validate(rows):
    ref = rows['reference']
    tools = ref['tool_digests']
    require(len(tools) == 126 and sum(k.startswith('hia_') for k in tools) == 12 and
            sha256(canonical(tools)).hexdigest() == 'c3c1244da45f9a45bdba15d07a3fe18e981e117b874a64697c2b6d934e12c8a6',
            'original complete native tool schema map')
    compare(ref,dict(schema='hepta.audit.native-stdio-reference.v1',hepta=HEPTA,runtime=BASE,
        base_binary_sha256='93e3a2b93181f7ecfbb97867c9b47abeca1bbce42bd510198e44e829a5a2bd95',
        catalog_sha256=CATALOG,file_sha256='4042b0e06e2600b0ae5828779a97e5b1ca57c5b7b601c66e663fcdab3b98d016',
        count=126,hia_count=12,repeated_list_equal=True,production=False,tool_digests=tools))
    compare(rows['ordinary'],dict(schema='hepta.hia.candidate-preflight.v1',status='passed',
        checks=dict(tool_count=126,hia_tool_count=12,whole_server_catalog_sha256=CATALOG,hia_catalog_sha256=HIA),
        entrypoint_observed=True,captures_equal=True,production_deployed=False,runtime=RUNTIME,hepta=HEPTA,
        binary_sha256=BINARY,full_contract_file_sha256=CONTRACT,reference_count=42,resource_count=42,
        total_pages=55,total_bytes=1254641),
        ['candidate_sha256','configuration_sha256','cleanup_sha256','probe_sha256','verify_sha256',
         'resources_sha256','source_pair_sha256'])
    require(rows['ordinary']['probe_sha256'] != rows['ordinary']['verify_sha256'],'probe and replay')
    unique = ('cleanup_sha256','pages_sha256','terminal_set_sha256','manifest_sha256',
              'protocol_sha256','profile_sha256','config_sha256')
    for case,(profile,size,backend,release) in CASES.items():
        compare(rows[case],dict(schema='hepta.audit.checked-discovery.v1',base=BASE,revision=RUNTIME,
            tree=TREE,hepta=HEPTA,profile=profile+'-loaded-execution-v1',binary_sha256=BINARY,
            complete_native_tools=126,hia_tools=12,reference_file_sha256=CONTRACT,reference_catalog_sha256=CATALOG,
            encoder_image_sha256=IMAGE,encoder_manifest_sha256=MANIFEST,production=False,
            checked_release=dict(id='hia-checked-release-v1',sha256=release),
            pins=dict(worker_sha256=WORKER,backend_sha256=backend,catalog_sha256=HIA),
            reference_count=42,registered_names=42,resource_count=41,total_pages=54,total_bytes=size,
            tool_listing_sha256='abeb3713b2f79a8a78a8c6d7a2305c93110b383d328abc2d53b12df0bb72c399',
            execution_granted_by_discovery=False,restart_replays=2,terminal_jobs=56),unique)
    for name in unique:
        require(len({rows[case][name] for case in CASES}) == 3, 'reused '+name)


def git_pair(r):
    actual = subprocess.check_output(['git','--no-replace-objects','-C',str(r),'rev-parse',
        RUNTIME+'^{commit}',RUNTIME+'^',RUNTIME+'^{tree}'],text=True).splitlines()
    require(actual == [RUNTIME,BASE,TREE], 'published Runtime and parent')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--runtime-checkout',type=Path)
    p.add_argument('--rerun',type=Path)
    args = p.parse_args()
    rows = {}
    for key,pin in PINS.items():
        raw = ((args.rerun or ROOT)/(key+'.json')).read_bytes()
        if args.rerun is None:
            require(sha256(raw).hexdigest() == pin,'reviewed '+key)
        rows[key] = json.loads(raw)
    validate(rows)
    if args.runtime_checkout:
        git_pair(args.runtime_checkout)
    refused = 0
    for case,values in rows.items():
        for field,old in values.items():
            changed = deepcopy(rows)
            changed[case][field] = None
            try:
                validate(changed)
            except (ValueError,TypeError):
                refused += 1
            else:
                raise AssertionError((case,field))
    print('PASS 126 native tools, 12 HIA, 217 discovery pages, 168 checked jobs, 6 restart replays,',
          refused,'rejected variants')


if __name__ == '__main__':
    main()
