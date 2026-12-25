"""Exact local/remote package for actual native postfold envelope proof."""
from pathlib import Path
import hashlib,json,zipfile,shutil
W=Path(__file__).resolve().parent;P=W/'publication';P.mkdir(exist_ok=False)
H=lambda b:hashlib.sha256(b).hexdigest()
def gitid(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
source=['generate.py','prepare.py','qualify.py','verify-original-roundtrip.py','package-evidence.py','postfold-envelope-fragment.hepta','GENERATION.json','CORPUS-SUMMARY.json']
for n in source:shutil.copyfile(W/n,P/n)
files=sorted([p.relative_to(W).as_posix() for p in (W/'actual-proof').iterdir() if p.is_file()]+['ACTUAL.log','ACTUAL.stderr','CURRENT-VERIFIER.log','CURRENT-VERIFIER.stderr','PREPARE.log'])
rows=[];rawzip=W/'EXACT-RAW.zip';publiczip=W/'PUBLIC-RAW.zip'
def item(z,n,data):
    info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data,compresslevel=9)
with zipfile.ZipFile(rawzip,'x') as original,zipfile.ZipFile(publiczip,'x') as public:
    for n in files:
        raw=(W/n).read_bytes();pub=raw
        if Path(n).suffix in {'.json','.log','.stderr'}:pub=raw.replace(str(W.parent).encode(),b'<workspace>').replace(b'/tmp/hia-wave44-envelope-home',b'<work-home>')
        item(original,n,raw);item(public,n,pub)
        rows.append({'path':n,'original_bytes':len(raw),'original_sha256':H(raw),'published_bytes':len(pub),'published_sha256':H(pub),'prefix_redaction_only':raw!=pub})
for zf,variant in [(rawzip,'original'),(publiczip,'published')]:
    with zipfile.ZipFile(zf) as z:
        assert z.testzip() is None and z.namelist()==files
        for row in rows:
            b=z.read(row['path']);assert len(b)==row[variant+'_bytes'] and H(b)==row[variant+'_sha256']
def split(path):
    b=path.read_bytes();parts=[]
    for i,s in enumerate(range(0,len(b),360000)):
        x=b[s:s+360000];f=P/f'{path.name}.part{i:03d}';f.write_bytes(x);parts.append({'path':f.name,'bytes':len(x),'sha256':H(x),'git_blob_sha1':gitid(x)})
    assert b==b''.join((P/x['path']).read_bytes() for x in parts)
    return {'bytes':len(b),'sha256':H(b),'parts':parts}
manifest={'status':'ACTUAL_NATIVE_FINAL_CANONICAL_GRAPH_ENVELOPE','legacy_original_final_core_reference':{'pr':2229,'raw_sha256':'9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'},'prior_actual_fbt_reference':{'pr':2251,'concat_sha256':'eaf5ef293a5db87fdc4e76636cd8857ee1b0d02e4d85160d4541c4f5e102a347'},'original_exact_raw_archive':{'bytes':rawzip.stat().st_size,'sha256':H(rawzip.read_bytes())},'published_archive':split(publiczip),'envelope_corpus':split(W/'ENVELOPE-CORPUS.json.gz'),'disjoint_partition':split(W/'DISJOINT-PARTITION.json.gz'),'members':rows,'source_files':[{ 'path':n,'sha256':H((P/n).read_bytes()),'bytes':(P/n).stat().st_size,'git_blob_sha1':gitid((P/n).read_bytes())} for n in source],'private_path_prefix_replacements_only':True,'no_current_cold_or_default':True,'three_owner_final_recomposition_performed':False}
(P/'ARTIFACT-MANIFEST.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
(P/'README.md').write_text('''# HIAFEN01: native postfold final canonical graph envelope\n\nIsolated format leaf for the immutable original final Core #2229. Exact disjoint partition of the original 1,170,914 bytes: HIAFEN01 11,456 extents / 65,238 bytes, HIAFOP01 8,057 op-object extents / 725,603 bytes, HIAFBT01 1,520 final parameter/term suffix extents / 380,073 bytes (actual native #2251 reused here only to bind the prior partition). Each original offset, extent, owner, owner row, owner concatenation offset, label and SHA256 are recorded independently. This PR executes only HIAFEN01; separate three-owner assembly must consume actual native bytes from all three leaves, not a reference or original fallback.\n\nHIAFEN01 consumes bounded little-endian numeric packets: 12 u64 header words (magic, version, kind, function ID+1, block ID+1, actual ordinal+1, parameter count, result type, effects mask, entry block+1, two reserved zeros). Only function end carries additional parameter slot/type pairs. Module begin/end, function begin/end, block begin, ops closing array, block end and each original op comma are emitted natively. Supported closed final author function types are u64, u32 return, bool/readbuf/mutbuf parameter; effects mask14 and entry b0 fixed original. Module/schema fixed. No op or term syntax overlaps other owners. Packet bound352 bytes, output/workspace4096; no host string or punctuation input. Two-pass sizing before writes. Existing full verifier remains separate.\n\nHistorical admitted B3/observer, two independently identical 37,732-byte images under differing workspace fill; 11,456 actual original envelope rows / 65,238 native bytes, 13 format-positive and 100 refusal controls pass exact statuses, bytes, guards and untouched input/workspace/output tail. Actual concatenated native output and each exact coordinate+offset+extent+SHA retained in raw archive. Independent current original verifier/parser roundtrip confirms the original immutable final Core and final assembly after exact native row comparison, without claiming a three-owner recomposition.\n\nReconstruct each split public raw archive/corpus/partition in ordered part name sequence; manifest lists ordered parts and exact SHA256, raw member original/published hashes. Only local path prefixes redacted in published raw logs/requests. Original exact archive retained locally. No source integration, runtime execution, default changes, new current cold qualification, arbitrary generated target execution, or semantic proof bypass.\n''')
print(json.dumps({k:manifest[k] for k in ('original_exact_raw_archive','published_archive','envelope_corpus','disjoint_partition')},sort_keys=True))
