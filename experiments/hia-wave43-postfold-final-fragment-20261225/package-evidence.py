"""Publish exact compiler leaf artifacts; only local path prefixes redacted."""
from pathlib import Path
import hashlib,json,zipfile,shutil
W=Path(__file__).resolve().parent;P=W/'publication';P.mkdir(exist_ok=False)
H=lambda b:hashlib.sha256(b).hexdigest()
def gitid(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
source=['generate.py','prepare.py','qualify.py','verify-recomposition.py','package-evidence.py','postfold-final-fragment.hepta','GENERATION.json','CORPUS-SUMMARY.json','CORPUS.json.gz']
for n in source:shutil.copyfile(W/n,P/n)
files=sorted([p.relative_to(W).as_posix() for p in (W/'actual-proof').iterdir() if p.is_file()]+['ACTUAL.log','ACTUAL.stderr','CURRENT-VERIFIER.log','CURRENT-VERIFIER.stderr','PREPARE.log'])
rows=[]
rawzip=W/'EXACT-RAW.zip';publiczip=W/'PUBLIC-RAW.zip'
def item(z,n,data):
    info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data,compresslevel=9)
with zipfile.ZipFile(rawzip,'x') as original,zipfile.ZipFile(publiczip,'x') as public:
    for n in files:
        raw=(W/n).read_bytes();pub=raw
        if Path(n).suffix in {'.json','.log','.stderr'}:
            pub=raw.replace(str(W.parent).encode(),b'<workspace>').replace(b'/tmp/hia-wave43-postfold-home',b'<work-home>')
        item(original,n,raw);item(public,n,pub)
        rows.append({'path':n,'original_bytes':len(raw),'original_sha256':H(raw),'published_bytes':len(pub),'published_sha256':H(pub),'prefix_redaction_only':raw!=pub})
for zf,variant in [(rawzip,'original'),(publiczip,'published')]:
    with zipfile.ZipFile(zf) as z:
        assert z.testzip() is None and z.namelist()==files
        for row in rows:
            b=z.read(row['path']);assert len(b)==row[variant+'_bytes'] and H(b)==row[variant+'_sha256']
parts=[];b=publiczip.read_bytes()
for i,s in enumerate(range(0,len(b),360000)):
    x=b[s:s+360000];f=P/f'PUBLIC-RAW.zip.part{i:03d}';f.write_bytes(x);parts.append({'path':f.name,'bytes':len(x),'sha256':H(x),'git_blob_sha1':gitid(x)})
assert b==b''.join((P/x['path']).read_bytes() for x in parts)
manifest={'status':'ACTUAL_FIXED_NATIVE_POSTFOLD_RECOMPOSITION_PROOF','legacy_original_final_core_reference':{'pr':2229,'raw_sha256':'9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'},'original_exact_raw_archive':{'bytes':rawzip.stat().st_size,'sha256':H(rawzip.read_bytes())},'published_archive':{'bytes':len(b),'sha256':H(b),'parts':parts},'members':rows,'source_and_corpus':[{ 'path':n,'sha256':H((P/n).read_bytes()),'bytes':(P/n).stat().st_size,'git_blob_sha1':gitid((P/n).read_bytes())} for n in source],'private_path_prefix_replacements_only':True,'no_current_cold_or_default':True}
(P/'ARTIFACT-MANIFEST.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
(P/'README.md').write_text('''# HIAFBT01: native postfold final block parameters and terminals\n\nThis isolated original compiler author format leaf takes only bounded, numeric typed packets constructed from the immutable original final Core from #2229. It is **postfold**, separate from the earlier HIAENV01/HIAOPJ01 live precompact records. Its fixed literals and numeric decimal conversion emit canonical sorted JSON keys for the parameters and terminal suffix, without host punctuation or identifier strings. The packet is 12 little-endian u64 header words: magic, version, function ordinal+1, block id+1, parameter count, kind (1 ret, 2 jump, 3 branch), condition slot+1 or zero, then/jump target+1 or zero, else target+1 or zero, first vector count, second vector count, reserved zero; then parameter (slot+1, type code) pairs and numeric first/second vectors. Types 1 u64, 5 bool, 6 readbuf, 7 mutbuf. Ret is one value; edge vectors and parameters up to 16. Packet max 608 bytes, output and workspace <=4096. Format validation precedes sizing and writes. No semantic admission or universal source claim.\n\nActual historical admitted B3 (5,418 exact source inputs) produces two identical 42,893-byte images under differing workspace fill. All 1,520 original block suffixes (680 branch, 436 jump, 404 ret; 380,073 bytes total), 5 format-only positive boundaries, 68 refusal controls pass exact output and input/workspace/guard/tail checks. Recombining the actually emitted suffixes at their pinned original byte coordinates, leaving the other final Core bytes mechanically relayed, yields identical 1,170,914-byte final Core SHA256 9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e. Both historical and exact current original full verifiers accept; current original assembly parser roundtrip and original final assembly SHA256 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35 are unchanged.\n\nReconstruct PUBLIC-RAW.zip in ordered part name sequence and verify artifact-manifest exact SHA256; each member's original and published hashes listed. Only local path prefixes redacted in published raw logs/requests. The complete original exact archive remains held locally. Source and corpus outside ZIP are exact; corpus is an independent reference, actual row and output artifacts are separate. No runtime delivery, new current cold proof, arbitrary generated target execution, default activation, full postfold byte ownership or semantic verifier replacement.\n''')
print(json.dumps({'raw':manifest['original_exact_raw_archive'],'published':manifest['published_archive'],'members':len(rows),'source_files':len(source)},sort_keys=True))
