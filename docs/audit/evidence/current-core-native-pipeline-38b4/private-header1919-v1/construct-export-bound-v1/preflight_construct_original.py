"""Run only fixed archive-reading functions against the real retained data.

Filesystem writes in the reader are represented by an in-memory byte store.
No project module, subprocess, product, native image or installed fixture runs.
"""
from pathlib import Path, PurePosixPath
import ast
import gzip
import hashlib
import io
import json
import stat
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parent
ORIGINAL = Path('/tmp/runtime-private-header-fresh1919-result-49846639333')
OUT = ROOT / 'construct-bound/DATA_PREFLIGHT.json'
assert not OUT.exists()
raw = (ROOT / 'construct-bound/observe_native_construct_export.py').read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == '567ba123d0462361a67eef999f3a8f386d44dd4d'
parsed = ast.parse(raw)
bindings = json.loads((ROOT / 'construct-bound/BINDINGS.json').read_bytes())
names = set(bindings['bindings']) | {'EXPECTED_SEED_SOURCES','EXPECTED_SEED_CALLS',
    'EXPECTED_PRODUCTS','ORIGINAL_ROOT_ROWS','NORMAL_CHANGED_COUNT','NORMAL_CHANGED_PATHS'}
constants = {}
for node in parsed.body:
    if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in names:
        constants[node.targets[0].id] = ast.literal_eval(node.value)
assert set(constants) == names
selected = ['pin','encoded','git_blob','check_bytes','source_tree_identity',
            'check_original_normal_physical','read_original_archives','project_construction_preseed']
functions = [node for node in parsed.body if isinstance(node,ast.FunctionDef) and node.name in selected]
assert [node.name for node in functions] == selected
assert not any(isinstance(node,(ast.Import,ast.ImportFrom)) for fn in functions for node in ast.walk(fn))
namespace = dict(constants, Path=Path,PurePosixPath=PurePosixPath,gzip=gzip,hashlib=hashlib,
    io=io,json=json,stat=stat,zipfile=zipfile)
namespace.update(SOURCE=Path('/data-only/current-source'),INPUTS=Path('/data-only/inputs'),
    SUPPLIER=Path('/data-only/inputs/public'),PREPARATION=Path('/data-only/inputs/preparation'),
    BOOTSTRAP=Path('/data-only/inputs/bootstrap'),PRESEED=Path('/data-only/inputs/preseed-locator'),report={})
archive_raw = (ORIGINAL / 'original.zip').read_bytes()
assert hashlib.sha256(archive_raw).hexdigest() == 'deda38b41346a0eb7c5e73d3ac8a0954dbba267612a8aa3f46139cffb02e5dbb'
with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
    namespace['before'] = json.loads(gzip.decompress(archive.read('SOURCE_BEFORE.json.gz')))
namespace['authority'] = json.loads((ORIGINAL / 'AUTHORITY.json').read_bytes())
memory = {namespace['SUPPLIER']/'normal/actions-original.zip':archive_raw,
          namespace['SUPPLIER']/'normal/ARTIFACT_MANIFEST.json':(ORIGINAL/'ARTIFACT_MANIFEST.json').read_bytes()}
writes = []
def retain(path, expected=None):
    value=memory[Path(path)]
    if expected is not None:namespace['check_bytes'](value,expected)
    return value
def write_input(path, value, expected, mode=0o400):
    path=Path(path)
    assert path.is_relative_to(namespace['INPUTS']) and path not in memory
    namespace['check_bytes'](value,expected)
    memory[path]=value
    writes.append(dict(path=str(path),requested_mode=mode,**namespace['pin'](value)))
namespace.update(retain=retain,write_input=write_input)
result=dict(schema='hepta.construct-original-reader-data-preflight.v1',status='RUNNING',
    observer=bindings['observer'],actual_original_archive=bindings['public_original_archive'],
    scope='Only eight exact archive/locator data functions; IO is a named in-memory byte adapter.',
    actual_physical_checkout_admission=False,new_product_execution=False,project_imported=False,
    native_execution=False,filesystem_input_locations_created=False,installed_qualification=False)
start=time.monotonic_ns()
try:
    exec(compile(ast.Module(body=functions,type_ignores=[]),'<fixed original-data reader functions>','exec'),namespace)
    namespace['read_original_archives']()
    seed_raw=retain(namespace['SUPPLIER']/'preseed-original-report.json',namespace['PRESEED_PIN'])
    namespace['project_construction_preseed'](seed_raw)
    result.update(status='PASS',actual_original_data=namespace['report'],virtual_writes=writes,
                  fixed_functions=selected,old_product_qualification_transferred=False)
except BaseException:
    result.update(status='FAIL',error=traceback.format_exc())
finally:
    result['elapsed_ns']=time.monotonic_ns()-start
    OUT.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:result.get(k) for k in ('status','elapsed_ns','error','native_execution')}))
if result['status']!='PASS':raise SystemExit(1)
