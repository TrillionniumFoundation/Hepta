"""Static source-only candidate and exact prior-source fixture freeze; no candidate imports or execution."""
import ast,collections,hashlib,json,tarfile,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parent;W=R.parent.parent;S=W/'hia-wave21-native-ingress-layout-joint/source';A=R.parent/'wave21-current-cold/wave21-actual-complete.tar.gz'
def h(b):return hashlib.sha256(b).hexdigest()
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
original=(S/'hepta/hia_agent_assembly.py').read_bytes();assert h(original)=='1c118aa592b7381949e212ba2225885660c5c9c08b9a5f5ce9ad5ac81cb8f7c6'
text=original.decode();anchor='_OPCODE = r"[A-Za-z_][A-Za-z_0-9.]{0,127}"\n'
addition='_NAME_RE = re.compile(_NAME)\n_PARAMETER_RE = re.compile(rf"({_NAME})\\s*:\\s*({_NAME})")\n'
old1='re.fullmatch(_NAME, part)';new1='_NAME_RE.fullmatch(part)';old2='re.fullmatch(rf"({_NAME})\\s*:\\s*({_NAME})", part)';new2='_PARAMETER_RE.fullmatch(part)'
assert all(text.count(x)==1 for x in (anchor,old1,old2))
candidate=text.replace(anchor,anchor+addition,1).replace(old1,new1,1).replace(old2,new2,1)
assert candidate.replace(addition,'',1).replace(new1,old1,1).replace(new2,old2,1)==text
a=ast.parse(text);b=ast.parse(candidate);old_defs={n.name:ast.dump(n) for n in a.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))};new_defs={n.name:ast.dump(n) for n in b.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
assert old_defs.keys()==new_defs.keys() and {k for k in old_defs if old_defs[k]!=new_defs[k]}=={'_names','_parameters'}
(D/'candidate_assembly.py').write_text(candidate)
# Actual prior independent reference payloads of complete original run, exact archive custody.
assert h(A.read_bytes())=='55bd9d77f811914f0a24f85d173072cbb393371a46891906b8294273124e0742'
references={};sources={}
with tarfile.open(A) as t:
 for family,leaf in [('scalar-casts','independent-scalar-cast-reference.json'),('signed','independent-signed-reference.json'),('names','independent-names-reference.json')]:
  member='classic.cold/qualification.evidence/'+leaf;b=t.extractfile(member).read();references[family]={'sha256':h(b),'bytes':len(b),'original_archive_member':member}
  (D/(family+'-prior-reference.json')).write_bytes(b)
  def walk(value,path):
   if type(value) is dict:
    for k,v in value.items():
     if type(v) is str and v.lstrip().startswith('hia-asm.'):
      b=v.encode('utf-8');key=h(b);row=sources.setdefault(key,{'bytes':b,'origins':[]});assert row['bytes']==b;row['origins'].append({'family':family,'json_path':path+'/'+k})
     else:walk(v,path+'/'+k)
   elif type(value) is list:
    for i,x in enumerate(value):walk(x,path+'/'+str(i))
  walk(json.loads(b),'')
# Closed hand-written parser/position/refusal boundary controls, not generated target execution.
base='''hia-asm.v1 hepta.hia.program.v6 lexical
exports(total)
fn total(a:u32,b:u32) -> (u32) effects() entry(entry)
block entry(a:u32,b:u32)
  answer:u32 = int.add.wrap(a,b)
  ret(answer)
end
'''
controls={'valid-v1':base,'valid-v2':base.replace('hia-asm.v1','hia-asm.v2',1),'crlf':base.replace('\n','\r\n'),'unterminated-final':base.rstrip('\n'),'unicode-separator':base.replace('a:u32,b:u32','a\u00a0:\u2003u32,b:u32'),'ascii-name-128':base.replace('answer','a'*128),'ascii-name-129':base.replace('answer','a'*129),'digit-first':base.replace('answer','1bad'),'nonascii-name':base.replace('answer','ébad'),'hyphen-name':base.replace('answer','bad-name'),'empty-item':base.replace('int.add.wrap(a,b)','int.add.wrap(a,,b)'),'trailing-comma':base.replace('int.add.wrap(a,b)','int.add.wrap(a,b,)'),'parameter-no-colon':base.replace('a:u32','au32',1),'parameter-duplicate-colon':base.replace('a:u32','a::u32',1),'parameter-invalid-type':base.replace('a:u32','a:something',1),'unknown-value':base.replace('ret(answer)','ret(unknown)'),'bad-cr':base.replace('fn total','fn\r total'),'embedded-nul':base.replace('answer','an\0swer'),'duplicate-attrs':base.replace('int.add.wrap(a,b)','int.add.wrap(a,b) {"x":1,"x":2}'),'semantic-trap-mode':base.replace('int.add.wrap(a,b)','int.add.checked(a,b)'),'max-list-256':base.replace('int.add.wrap(a,b)','int.add.wrap('+','.join(['a']*256)+')'),'max-list-257':base.replace('int.add.wrap(a,b)','int.add.wrap('+','.join(['a']*257)+')'),'source-map-v2-comment':base.replace('hia-asm.v1','hia-asm.v2',1).replace('  answer','  # comment\n  answer')}
for name,v in controls.items():
 b=v.encode();key=h(b);row=sources.setdefault(key,{'bytes':b,'origins':[]});assert row['bytes']==b;row['origins'].append({'family':'closed-control','json_path':name})
# Include exact original source/bytesum and all unique actual prior source strings.
for name in ('selfhost','bytesum'):
 b=(S/'examples/hia_bootstrap'/f'{name}.hepta').read_bytes();key=h(b);row=sources.setdefault(key,{'bytes':b,'origins':[]});row['origins'].append({'family':'original-source','json_path':name})
rows=[];zpath=D/'frozen-sources.zip'
with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED) as z:
 for i,(key,row) in enumerate(sorted(sources.items())):
  name=f'case-{i:04d}.hepta';z.writestr(name,row['bytes']);rows.append({'file':name,'sha256':key,'bytes':len(row['bytes']),'origins':row['origins']})
with zipfile.ZipFile(zpath) as z:
 assert z.testzip() is None
 for row in rows:b=z.read(row['file']);assert len(b)==row['bytes'] and h(b)==row['sha256']
suites=['test_hia_agent_assembly.py','test_hia_assembly_v2.py','test_hia_assembly_source_positions.py','test_hia_rejection_diagnostics.py']
prereg={'status':'STATIC_FROZEN_BEFORE_CANDIDATE_EXECUTION','original_module_sha256':h(original),'candidate_module_sha256':h(candidate.encode()),'changed_defs':[' _names'.strip(),'_parameters'],'source_reverse_exact':True,'original_default_file_unchanged':True,'old_pattern_expression':['_NAME',r'f"({_NAME})\s*:\s*({_NAME})"'],'new_compiled_pattern_flags':'exact original re.compile default flags; fullmatch on every element; no result caching','prior_archive_sha256':h(A.read_bytes()),'prior_exact_reference_payloads':references,'unique_source_count':len(rows),'source_roster':rows,'frozen_source_zip_sha256':h(zpath.read_bytes()),'frozen_source_zip_bytes':zpath.stat().st_size,'original_unit_suites':{n:h((S/'tests'/n).read_bytes()) for n in suites},'quality_plan':'fresh original and explicit candidate parser in isolated process; all unique source bytes compare syntax document, full original semantic verifier canonical Core or exact diagnostic code/message/line/column/source span/phase/related locations; same original source map positions for every source; exact original 4 unit suites both variants; fresh signed and scalar-casts and names original reference builders under unchanged full verifier, output payload bytes exact prior; original source manifest 5497 before/after, separate candidate source pin and explicit module only, no current admission. Per-owner180+3, no retries or silent scope reduction. No arbitrary generated target execution; only original existing finite reference/test controls.','performance_plan':'after all quality exact, separate full original signed and scalar-casts reference production workloads, fresh original/candidate isolated processes, exact payload/source snapshots, same-host/boot, ABBA+BAAB each 8 arms, original owner180+3 each; actual wall/childCPU separate from cProfile, no reduced checks, no comparison to previous native screen; each four within-family A/B pairs >=0.25s wall and geometric wall+CPU ratios<=.95 per family, all quality exact; any incomplete/host change or threshold fail retains baseline; no pooling or retune, no adoption/cold/default claim from profile. Names quality only.', 'no_execution_or_authority_change':True}
j(D/'prereg.json',prereg);print(len(rows),sum(x['bytes'] for x in rows),zpath.stat().st_size,h(zpath.read_bytes()),h((D/'prereg.json').read_bytes()),h(candidate.encode()))
