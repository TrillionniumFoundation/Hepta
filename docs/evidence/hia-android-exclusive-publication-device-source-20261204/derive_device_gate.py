from pathlib import Path
from hashlib import sha1,sha256
import ast,difflib,json
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source'
old=(SOURCE/'tools/qualify_hia_android_listener_recovery.py').read_text()
assert sha1(b'blob '+str(len(old.encode())).encode()+b'\0'+old.encode()).hexdigest()=='e6f76f0b72a8de614bbb9941b0b7f5a200a371f6'
out=old;changes=[]
def replace(a,b):
 global out
 assert out.count(a)==1,repr(a[:140])
 out=out.replace(a,b);changes.append((a,b))
replace('"""One new same-signer Android upgrade and existing-receipt recovery observation.',
        '"""Explicit v3 immutable publication and existing-receipt recovery observation.')
replace('PRODUCT = "7d8c1a077bc055b01d11e89507b6e7f0998d2487"',
        'PRODUCT = "de3cfa8693fafba5dc14f3d48ff0e49f20b28c9f"')
replace('BUILD_ARCHIVE = (754695, "27c6450fd0d596550652cee92e7bfdc38dc5a097173a3daacddbec320e3da055")',
        'BUILD_ARCHIVE = (550983, "b0ed7cfa6361a1fda60c0519fe96aed5380c167e81deb0bdc1fc6807fa21bad4")')
replace('NEW_APK = (62144, "6317ab0206d80dc253d15f328646b42160009521c81f2c3552b9004c02f1afca")',
        'NEW_APK = (66240, "8c53a3c28b7f53a428a01198286b8fc0f1085360ae0fa3a0f10d337558c30411")')
replace('SOURCE_MANIFEST = "18877c0bab14473baa8ff876099ec38498378f54d7070c4cbfba04ad2332b6b1"',
        '''SOURCE_MANIFEST = "d82b0109ea3849c1b5f9499932761250237f1073b7e7b7dcecf4c9d4c86cd2e3"
FAILED_GATE_INVENTORY = (169725,"748e7eff3394545271bae1e43b082c24240f26c804df5ad82857ce14d3df553d")
FAILED_EFFECT_INVENTORY = (29930,"58da94d86ca2b57747ae8e065435bd93b304f36b6b7af667b69455ff50611a29")
PUBLICATION_FAILURE = b'{"status":"FAIL","error":"ErrnoException: link failed: EACCES (Permission denied)"}\\n' ''')
replace(' "tools/qualify_hia_android_listener_recovery.py",\n',
        ' "tools/qualify_hia_android_listener_publication.py",\n')
replace(' "examples/hia_android_aarch64/listener_v2/RECOVERY_GATE.json")',
        ' "examples/hia_android_aarch64/listener_v3/RECOVERY_GATE.json",\n "tools/hia_android_listener_publication.py")')
replace(' "tools/hia_android_listener_recovery.py":"01532ac99a96858ff2288e94888cbd354a695ed5"}',
        ' "tools/hia_android_listener_recovery.py":"01532ac99a96858ff2288e94888cbd354a695ed5",\n "tools/hia_android_listener_publication.py":"8b70ba43ed24543ea5456c8e9c8ea5a10a8df0d6"}')
replace('set(manifest)=={"schema","apk_product_source","original_device_observer","build_archive","files"}',
        'set(manifest)=={"schema","apk_product_source","original_device_observer","build_archive","files",\n         "retained_failed_gate","retained_failed_effect"}')
replace('manifest["schema"]=="hepta.hia.android-listener-recovery-device-source.v1"',
        'manifest["schema"]=="hepta.hia.android-listener-publication-device-source.v3"')
replace('      set(manifest["files"])==set(SOURCE_PATHS),"closed exact source/profile domain")',
        '''      manifest["retained_failed_gate"]==dict(zip(("bytes","sha256"),FAILED_GATE_INVENTORY)) and
      manifest["retained_failed_effect"]==dict(zip(("bytes","sha256"),FAILED_EFFECT_INVENTORY)) and
      set(manifest["files"])==set(SOURCE_PATHS),"closed exact source/profile domain")''')
start=out.index('def build_inputs(');end=out.index('def history_inputs(',start)
replace(out[start:end],(ROOT/'publication_build_inputs.py.txt').read_text()+'\n'+(ROOT/'publication_device_additions.py.txt').read_text()+'\n')
replace('def new_origin(gate, baseline, session, observer_pin, pid, count, sequence):',
        'def new_origin(gate, baseline, session, observer_pin, pid, count, sequence, recovery):')
replace('raw=gate.file(name);value=origin_record(raw,session,observer_pin,pid,count,sequence)',
        'raw=gate.file(name);value=origin_record(recovery.record_payload(raw),session,observer_pin,pid,count,sequence)')
replace('gate=old=history=None','gate=old=history=retained_failure=None')
replace('  recovery=captured_module(texts[SOURCE_PATHS[4]],"_hia_listener_recovery_reader",root/SOURCE_PATHS[4])',
        '  recovery=publication_reader(texts,root)')
replace('schema="hepta.hia.android-listener-recovery-device-observation.v1"',
        'schema="hepta.hia.android-listener-publication-device-observation.v3"')
replace('recovery.RECOVERY,"frozen recovery"','recovery.prior.RECOVERY,"frozen recovery"')
replace('  need(plan["transport_attempts"]==24 and plan["target_native_executions_permitted"]==0 and',
        '''  need(plan["schema"]=="hepta.hia.android-listener-publication-gate-plan.v3" and
       plan["new_listener_product"]==PRODUCT and plan["record_publication_profile"]==recovery.PROFILE and
       plan["record_readbacks"]==["first-origin","restarted-origin","controlled-stop","controlled-terminal"] and
       plan["transport_attempts"]==24 and plan["target_native_executions_permitted"]==0 and''')
replace('  gate.report["retained_originals"]=history["binding"];gate.save()\n  selected_device(gate,history,reader)',
        '''  gate.report["retained_originals"]=history["binding"];gate.save()
  retained_failure=retained_publication_failure(texts[SOURCE_PATHS[5]],root/SOURCE_PATHS[5],gate,recovery,history["originals"])
  gate.report["retained_publication_failure"]=retained_failure["binding"];gate.save()
  selected_device(gate,history,reader)''')
replace('  original_apk=recovery.original_build(prefix.DATA["inputs/original-builds-a0fc.zip"])[0]["hia-android-v9.apk"]',
        '  original_apk=retained_failure["apk"]')
replace('''  need(original_session["session"]==prefix.doc("gate/lan-session-private.json")["session"] and
       original_session["deadline_elapsed_ns"]==prefix.doc("gate/lan-session-private.json")["deadline_elapsed_ns"],
       "preserve the old actual expired session, never renew it")''',
        '''  need(original_private==retained_failure["private_raw"] and stable==retained_failure["state"],
       "preserve the actual failed v2 session and whole old state; never renew it")''')
replace('first_pid,0,-1)\n  gate.report["listener_origins"]',
        'first_pid,0,-1,recovery)\n  gate.report["listener_origins"]')
replace('  gate.report["listener_origins"]=[{"record":pin(raw_origin1),"value":origin1}];gate.save()',
        '''  gate.report["listener_origins"]=[{"record":pin(raw_origin1),"value":origin1}];gate.save()
  record_observation(gate,old,recovery,"lan-listener-"+origin1["instance"]+"-origin.json",raw_origin1,
                     pin(built["observer_raw"]),first_pid,session["boot_count"])''')
replace('next_pid,3,2)\n  need(origin2',
        'next_pid,3,2,recovery)\n  need(origin2')
replace('  gate.report["listener_origins"].append({"record":pin(raw_origin2),"value":origin2});gate.save()',
        '''  gate.report["listener_origins"].append({"record":pin(raw_origin2),"value":origin2});gate.save()
  record_observation(gate,old,recovery,"lan-listener-"+origin2["instance"]+"-origin.json",raw_origin2,
                     pin(built["observer_raw"]),next_pid,session["boot_count"])''')
replace('  terminal=stopped_record(gate,old,recovery,origin2,raw_origin2)',
        '''  terminal=stopped_record(gate,old,recovery,origin2,raw_origin2)
  for suffix in ("stop","terminal"):
   name="lan-listener-"+origin2["instance"]+"-"+suffix+".json";frame=gate.file(name)
   need(pin(frame)==terminal[suffix],"same original stopped record frame")
   record_observation(gate,old,recovery,name,frame,pin(built["observer_raw"]),next_pid,session["boot_count"])
  need(len(gate.report["listener_record_readbacks"])==4,"all four distinct same-inode sync observations")''')
replace('  gate.report["historical_terminal_read"]=check_history(history,gate.deadline)',
        '''  gate.report["historical_terminal_read"]=check_history(history,gate.deadline)
  gate.report["failed_publication_terminal_read"]=check_predecessor(retained_failure,gate.deadline)''')
replace('"status"]="PASS_NEW_ANDROID_RECOVERY_GATE"',
        '"status"]="PASS_NEW_ANDROID_PUBLICATION_RECOVERY_GATE"')
# Each preexisting function outside these four changed entry/readers is kept
# literally intact. No substitution is made in the retained ADB owner.
assert all(out.count(b)==1 for a,b in changes)
inverse=out
for a,b in reversed(changes):
 assert inverse.count(b)==1
 inverse=inverse.replace(b,a)
assert inverse==old
compiled=compile(out,'qualify_hia_android_listener_publication.py','exec')
old_defs={n.name:ast.get_source_segment(old,n) for n in ast.parse(old).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
new_defs={n.name:ast.get_source_segment(out,n) for n in ast.parse(out).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
changed={n for n in old_defs if new_defs[n]!=old_defs[n]}
assert changed=={'source_inputs','build_inputs','new_origin','run'},changed
target=SOURCE/'tools/qualify_hia_android_listener_publication.py';target.write_text(out);target.chmod(0o644)
(ROOT/'SOURCE.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),out.splitlines(True),fromfile='original-v2-gate',tofile='explicit-v3-gate')))
result={'schema':'hepta.android.publication-device-source-relations.v1','changes':len(changes),
        'old':{'bytes':len(old.encode()),'sha256':sha256(old.encode()).hexdigest()},
        'new':{'bytes':len(out.encode()),'sha256':sha256(out.encode()).hexdigest()},
        'whole_forward_inverse':True,'old_functions':len(old_defs),'changed_old_functions':sorted(changed),
        'unchanged_old_functions':sorted(set(old_defs)-changed),'original_24_commands_function_unchanged':True,
        'original_adb_owner_source_not_modified':True,'native_or_device_execution':False}
(ROOT/'SOURCE-RELATIONS.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True))
