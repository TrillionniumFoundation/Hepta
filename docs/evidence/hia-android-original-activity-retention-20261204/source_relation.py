from pathlib import Path
import ast,difflib,hashlib,json
ROOT=Path(__file__).resolve().parent
OLD=Path('/home/hia-android-finite-recovery-20261204-b1359-v1/source')
NEW=ROOT/'source'
paths=['tools/qualify_hia_android_aarch64_device.py','tests/test_hia_android_aarch64_device.py',
       'examples/hia_android_aarch64/DEVICE_SOURCE_PINS.json']
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
    'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
old=(OLD/paths[0]).read_text();new=(NEW/paths[0]).read_text()
restored=new
start=restored.index('RETAINED_ACTIVITY_RESULT = ');end=restored.index('\ndef server_identity(',start)
restored=restored[:start]+restored[end+1:]
# The insertion occupied one extra empty line ahead of the original definition.
while '\n\n\n\ndef server_identity' in restored:restored=restored.replace('\n\n\n\ndef server_identity','\n\n\ndef server_identity',1)
replacements=[
("self.adb('activity-' + operation, ['exec-out', 'am', 'start', '-W', '-n', PACKAGE + '/.MainActivity',",
 "self.adb('activity-' + operation, ['shell', 'am', 'start', '-W', '-n', PACKAGE + '/.MainActivity',"),
("gate.adb('stop-own-app', ['exec-out', 'am', 'force-stop', PACKAGE], mutation=True)",
 "gate.adb('stop-own-app', ['shell', 'am', 'force-stop', PACKAGE], mutation=True)"),
("""    activity_inputs = (args.retained_activity, args.retained_activity_owner,
                       args.activity_effect, args.activity_effect_owner)
    need(all(p is None for p in activity_inputs) or (all(p is not None for p in activity_inputs)
         and args.retained_finite is not None), 'complete observed-activity continuation inputs')
""",''),
("""        retained_activity_receipt = None
        if args.retained_activity is not None:
            retained_activity_receipt = retained_activity(args, gate, built, reader,
                retained_installation_receipt, retained_finite_receipt, serial_pin, gate.report['input_files'])
            gate.report['retained_activity'] = retained_activity_receipt; gate.save()
            latest = current_retained_activity(gate, retained_activity_receipt, reader)
        else:
            gate.activity('status'); latest, _ = gate.latest('status', 'READY', reader)
""","        gate.activity('status'); latest, _ = gate.latest('status', 'READY', reader)\n"),
("""        if retained_activity_receipt is not None:
            need(retained_activity(args, gate, built, reader, retained_installation_receipt,
                 retained_finite_receipt, serial_pin, gate.report['input_files']) == retained_activity_receipt,
                 'terminal complete original UNKNOWN and separately observed READY custody')
""",''),
]
for name in ('--retained-activity','--retained-activity-owner','--activity-effect','--activity-effect-owner'):
    replacements.append(("    parser.add_argument('"+name+"', type=Path)\n",''))
for a,b in replacements:
    assert restored.count(a)==1,(a[:80],restored.count(a));restored=restored.replace(a,b,1)
assert restored==old,'whole runner inverse'
assert ast.dump(ast.parse(restored),include_attributes=False)==ast.dump(ast.parse(old),include_attributes=False)
oldtest=(OLD/paths[1]).read_text();newtest=(NEW/paths[1]).read_text()
first=newtest.index('class RetainedActivityControls(');last=newtest.index("if __name__ == '__main__':",first)
assert newtest[:first]+newtest[last:]==oldtest,'all old test bytes retained'
def methods(s):
    return {(c.name,f.name):ast.dump(f,include_attributes=False) for c in ast.parse(s).body if isinstance(c,ast.ClassDef)
            for f in c.body if isinstance(f,ast.FunctionDef) and f.name.startswith('test_')}
om,nm=methods(oldtest),methods(newtest);assert len(om)==47 and len(nm)==59 and all(nm[k]==v for k,v in om.items())
olddefs={n.name:ast.get_source_segment(old,n) for n in ast.parse(old).body if isinstance(n,ast.FunctionDef)}
newdefs={n.name:ast.get_source_segment(new,n) for n in ast.parse(new).body if isinstance(n,ast.FunctionDef)}
unchanged=[]
for name,value in olddefs.items():
    if name in ('run','main'):continue
    assert newdefs[name]==value,name;unchanged.append(name)
oc=next(n for n in ast.parse(old).body if isinstance(n,ast.ClassDef) and n.name=='Gate')
nc=next(n for n in ast.parse(new).body if isinstance(n,ast.ClassDef) and n.name=='Gate')
gate_unchanged=[]
for f in oc.body:
    if not isinstance(f,ast.FunctionDef) or f.name=='activity':continue
    g=next(n for n in nc.body if isinstance(n,ast.FunctionDef) and n.name==f.name)
    assert ast.get_source_segment(old,f)==ast.get_source_segment(new,g),f.name;gate_unchanged.append(f.name)
retained=[]
for name in ('tools/hia_android_aarch64_bridge.py','tools/hia_android_lan_client.py','tools/hia_android_aarch64_device_receipts.py'):
    a=(OLD/name).read_bytes();b=(NEW/name).read_bytes();assert a==b;retained.append({'path':name,**pin(b)})
before=json.loads((OLD/paths[2]).read_text());after=json.loads((NEW/paths[2]).read_text())
assert set(before)==set(after) and set(before['files'])==set(after['files'])
for name in before['files']:
    if name!=paths[0]:assert before['files'][name]==after['files'][name]
records=[];patch=[]
for name in paths:
    a=(OLD/name).read_text();b=(NEW/name).read_text();nd=list(difflib.ndiff(a.splitlines(True),b.splitlines(True)))
    assert ''.join(difflib.restore(nd,1))==a and ''.join(difflib.restore(nd,2))==b
    records.append({'path':name,'before':pin(a.encode()),'after':pin(b.encode()),'whole_forward_inverse':True})
    patch.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='18ac13/'+name,tofile='candidate/'+name))
report={'schema':'hepta.android.activity-source-relation.v1','parent_commit':'18ac13a2d6f7e2a5238de2694dfa118c4446f7c5',
    'files':records,'runner_complete_byte_and_ast_inverse':True,'old_test_count':47,'new_test_count':59,
    'all_47_old_test_bodies_unchanged':True,'unchanged_top_functions':unchanged,'unchanged_gate_methods':gate_unchanged,
    'retained_helpers':retained,'transport_changes':['Gate.activity shell to exec-out','own app force-stop shell to exec-out'],
    'nproc_zero_and_cleanup_unchanged':True,'new_business_scope':'only never-started LAN portion under new explicit observer; old UNKNOWN and all prior costs preserved',
    'source_analysis_only':True,'device_dispatch':0,'native_dispatch':0}
out=ROOT/'source-controls-v1';(out/'SOURCE.patch').write_text(''.join(patch));(out/'SOURCE-RELATION.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({'report':pin((out/'SOURCE-RELATION.json').read_bytes()),'patch':pin((out/'SOURCE.patch').read_bytes())}))
