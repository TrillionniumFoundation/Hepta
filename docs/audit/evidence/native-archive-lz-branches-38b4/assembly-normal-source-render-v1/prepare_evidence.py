"""Package source-only assembly observations without executing project code."""
import hashlib
import json
import stat
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
SOURCE = BASE / 'assembly-scalar-edge-candidate-001'
OUT = BASE / 'assembly-source-render-evidence-001'
OUT.mkdir(exist_ok=True)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


paths = sorted(p for p in SOURCE.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
assert paths
rows = []
archive = OUT / 'SOURCE_RENDER_ORIGINALS.zip'
assert not archive.exists()
with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for path in paths:
        before = path.stat()
        raw = path.read_bytes()
        after = path.stat()
        assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns,before.st_mode)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns,after.st_mode)
        name = path.relative_to(SOURCE).as_posix()
        row = {'path': name, **pin(raw)}
        item = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
        item.external_attr = (stat.S_IFREG | 0o600) << 16
        item.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(item, raw)
        rows.append(row)
with zipfile.ZipFile(archive) as z:
    assert z.namelist() == [r['path'] for r in rows] and z.testzip() is None
    for row in rows:
        raw = z.read(row['path'])
        assert raw == (SOURCE / row['path']).read_bytes()
        assert pin(raw) == {k:row[k] for k in ('bytes','sha256','git_blob')}
manifest = {'schema':'hepta.scalar-edge-source-render-custody.v1',
    'frozen_source':'27cf72205df9af0c740f13c1f54acc078ee2b0df',
    'member_count':len(rows), 'expanded_bytes':sum(r['bytes'] for r in rows),
    'zip':pin(archive.read_bytes()), 'members':rows,
    'full_zip_crc_and_every_member_bytes_rechecked':True,
    'source_closure_included':True,
    'retained_attempts':['attempt001','attempt002','attempt003','attempt004','attempt005'],
    'only_attempt005_is_final_normal_source_render_pass':True,
    'native_product_executed':False, 'whole_cold_qualification_added':False,
    'derived_pycache_excluded':True}
(OUT/'MANIFEST.json').write_bytes((json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode())
summary = {
    'schema':'hepta.scalar-edge-source-render-summary.v1',
    'status':'NORMAL_SOURCE_RENDER_AND_COMPLETE_PORTABLE_CORE_PASS',
    'original_source_head':manifest['frozen_source'],
    'baseline_bulk_hia_exact':pin((SOURCE/'render-data-001/attempt005/original-bulk.hepta').read_bytes()),
    'baseline_bulk_core_exact':pin((SOURCE/'render-data-001/attempt005/original-bulk.core.json').read_bytes()),
    'candidate_bulk_hia':pin((SOURCE/'render-data-001/attempt005/candidate-bulk.hepta').read_bytes()),
    'candidate_bulk_core':pin((SOURCE/'render-data-001/attempt005/candidate-bulk.core.json').read_bytes()),
    'source_change_layers':[
        'Recognize two complete current eight-byte get/put source forms using the existing guarded-word replacements; all nine old patterns and all KEY_PINS retained.',
        'Synchronize four existing transfer cursor passes with their already-frozen bulk form: end at NONE, remove four counters, reuse the expired availability cursor arg.',
        'Only after exact bulk reproduction, track resource types during the existing full type pass and guard the three capability-only passes; availability and owner-omission checks remain unconditional.'
    ],
    'candidate_only_changed_function':'f70', 'unchanged_bulk_functions':95,
    'functions':96,'blocks':1505,'operations_before':7494,'operations_after':7505,
    'native_capacity':{'functions':128,'blocks':1536,'operations':8192},
    'base_author_sync_is_explicit':True,'frozen_base_hia_not_relabelled':True,
    'native_execution_or_performance_claimed':False,'whole_cold_qualification_added':False,
    'failed_source_attempts_preserved':True,'all_original_hot_pins_retained':True,
    'manifest':pin((OUT/'MANIFEST.json').read_bytes()),'originals_zip':manifest['zip']}
(OUT/'SUMMARY.json').write_bytes((json.dumps(summary,indent=2,sort_keys=True)+'\n').encode())
print(json.dumps({'members':len(rows),'expanded_bytes':manifest['expanded_bytes'],
    'zip':manifest['zip'],'manifest':pin((OUT/'MANIFEST.json').read_bytes()),
    'summary':pin((OUT/'SUMMARY.json').read_bytes())}))
