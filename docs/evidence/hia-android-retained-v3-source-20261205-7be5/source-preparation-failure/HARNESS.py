import ast,hashlib,json,os,pathlib,sys
base=pathlib.Path('/home/qq/hia-mobile-retained-v3-7be5-20261205')
base.mkdir(mode=0o700,exist_ok=False);os.chdir(base)
data=json.load(sys.stdin)
for name,text in data['files'].items():
 p=base/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);p.chmod(0o644)
(base/'AUTHOR-original.py').write_text(data['author'])
exec(compile(data['author'],str(base/'AUTHOR-original.py'),'exec'))
p=base/'source/tools/qualify_hia_android_listener_retained_v3.py';text=p.read_text()
assert len(text.encode())==24982 and hashlib.sha256(text.encode()).hexdigest()=='bcb9a4aa8a4f87f3131b2e1230932fad897a517788d584918d679724c59a760c'
(base/'entry-before-prefix-admission-order.py.txt').write_text(text)
text=text.replace('  selected_device(gate,history,reader)\n','')
text=text.replace('  gate.report["retained_v3_failure"]=retained_v3["binding"];gate.save()','  gate.report["retained_v3_failure"]=retained_v3["binding"];gate.save()\n  selected_device(gate,history,reader)')
text=text.replace(' os.umask(0o077);args.output.mkdir(mode=0o700,parents=False,exist_ok=False)',' for fixed in (root,args.failed_gate,args.failed_owner,args.source_manifest.parent,args.build_archive.parent):\n  need(not args.output.is_relative_to(fixed) and not fixed.is_relative_to(args.output),\n       "new output cannot alter any original input namespace")\n os.umask(0o077);args.output.mkdir(mode=0o700,parents=False,exist_ok=False)')
ast.parse(text);p.write_text(text);p.chmod(0o644)
for p in sorted((base/'source').rglob('*')):
 if p.is_file():
  p.chmod(0o644)
  if p.suffix=='.py':ast.parse(p.read_bytes())
rows={str(p.relative_to(base/'source')):{'bytes':len(p.read_bytes()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((base/'source').rglob('*')) if p.is_file()}
(base/'RECOVERED-SOURCE-PINS.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
print(json.dumps({'root':str(base),'files':rows,'device_calls':0,'local_author_entry_exactly_reproduced_before_order_fix':True},sort_keys=True))
