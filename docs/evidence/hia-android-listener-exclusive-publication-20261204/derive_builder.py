from pathlib import Path
from hashlib import sha1,sha256
import ast,json

root=Path(__file__).parent
source=root/'source'
old=(source/'tools/build_hia_android_listener_recovery.py').read_bytes()
assert sha1(b'blob '+str(len(old)).encode()+b'\0'+old).hexdigest()=='8a275834e229465d34df0acf2ff9a33003f0c292'
changes=[
 (b'Build listener recovery v2 as a real upgrade',b'Build exclusive listener publication v3 as a real upgrade'),
 (b'"tools/build_hia_android_listener_recovery.py","tools/hia_android_listener_recovery.py",',
  b'"tools/build_hia_android_listener_publication.py","tools/hia_android_listener_recovery.py",\n              "tools/hia_android_listener_publication.py",'),
 (b'"examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json")',
  b'"examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json",\n              "examples/hia_android_aarch64/listener_v3/HiaListenerPublication.java")'),
 (b'"hepta.hia.android-listener-recovery-source.v2"',b'"hepta.hia.android-listener-publication-source.v3"'),
 (b'"old_unknown_preserved","files"} and',b'"old_unknown_preserved","parent_listener_source","files"} and'),
 (b'         manifest["recovery_only"] is True and manifest["old_unknown_preserved"] is True and',
  b'         manifest["parent_listener_source"]=="7d8c1a077bc055b01d11e89507b6e7f0998d2487" and\n         manifest["recovery_only"] is True and manifest["old_unknown_preserved"] is True and'),
 (b'"hepta.hia.android-listener-recovery-apk-build.v2"',b'"hepta.hia.android-listener-publication-apk-build.v3"'),
 (b'("hia_android_aarch64_bridge","hia_android_aarch64_sources","hia_android_listener_recovery"):',
  b'("hia_android_aarch64_bridge","hia_android_aarch64_sources","hia_android_listener_recovery","hia_android_listener_publication"):'),
 (b'recovery=captured["hia_android_listener_recovery"]',b'recovery=captured["hia_android_listener_publication"]'),
 (b'        key=args.reuse_debug_keystore\n',
  b'        publication_path=ROOT/"examples/hia_android_aarch64/listener_v3/HiaListenerPublication.java"\n        publication_raw,publication_pin=read_file(publication_path,1<<20)\n        need(publication_pin==source["files"][str(publication_path.relative_to(ROOT))],"admitted immutable publication source")\n        key=args.reuse_debug_keystore\n'),
 (b'        generated["HiaListenerState.java"]=helper_raw\n',
  b'        generated["HiaListenerState.java"]=helper_raw\n        generated["HiaListenerPublication.java"]=publication_raw\n'),
 (b'                                          args.source_manifest_sha256)',
  b'                                          args.source_manifest_sha256,publication_raw)'),
 (b'"-d",classes,output/"MainActivity.java",output/"HiaListenerState.java"]',
  b'"-d",classes,output/"MainActivity.java",output/"HiaListenerState.java",output/"HiaListenerPublication.java"]'),
 (b'"hia-android-listener-recovery-v2.apk"',b'"hia-android-listener-recovery-v3.apk"'),
 (b'"new_key_created":False,"version_code":2',b'"new_key_created":False,"version_code":3'),
]
raw=old
for a,b in changes:
 assert raw.count(a)==1 and a!=b
 raw=raw.replace(a,b)
reverse=raw
for a,b in reversed(changes):
 assert reverse.count(b)==1
 reverse=reverse.replace(b,a)
assert reverse==old
ast.parse(raw)
path=source/'tools/build_hia_android_listener_publication.py'
if path.exists():
 old_derived=path.read_bytes()
 assert old_derived==raw or sha256(old_derived).hexdigest()=='01d0f5284e986e3a8f4bc11df059bfdf3b02090129846d352308b9ef5d8d294e'
 path.write_bytes(raw)
else:
 with path.open('xb') as stream:stream.write(raw)
def block(data,method):
 text=data.decode();tree=ast.parse(text)
 klass=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Gate')
 return ast.get_source_segment(text,next(n for n in klass.body if isinstance(n,ast.FunctionDef) and n.name==method))
assert block(raw,'run')==block(old,'run') and block(raw,'save')==block(old,'save')
assert block(raw,'__init__').replace('hepta.hia.android-listener-publication-apk-build.v3',
 'hepta.hia.android-listener-recovery-apk-build.v2')==block(old,'__init__')
report={'old':{'bytes':len(old),'sha256':sha256(old).hexdigest()},'new':{'bytes':len(raw),'sha256':sha256(raw).hexdigest()},
 'changes':len(changes),'full_forward_inverse':True,'Gate_run_save_whole_text_unchanged':True,
 'Gate_constructor_only_explicit_profile_schema_changed':True,
 'native_compile_link_commands_unchanged':True,'new_compiler_executions':0,'device_execution':False}
(root/'BUILDER-RELATIONS.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
