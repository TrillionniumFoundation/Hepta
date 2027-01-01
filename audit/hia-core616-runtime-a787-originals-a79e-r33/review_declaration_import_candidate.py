"""Independent byte, AST, process-receipt and ABBA review; runs no product code."""
import ast
import copy
import hashlib
import json
import re
import statistics
from pathlib import Path

BASE = Path('/tmp/hia-core-cost-r34/declarations-r3')
OUT = Path('/tmp/hia-root-current-blockers-a79e-r33')
DONOR = Path('/tmp/hia-core-b931-root-r32')

def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}

def tree(text):
    return ast.parse(text)

def dump(node):
    return ast.dump(node, include_attributes=False)

def definitions(text):
    return {n.name:n for n in tree(text).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}

def declared_values(text, names):
    values = {}
    def value(n):
        if isinstance(n,ast.Constant) and isinstance(n.value,str): return n.value
        if isinstance(n,ast.Name): return values[n.id]
        if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Add): return value(n.left)+value(n.right)
        if isinstance(n,ast.Set): return set(map(value,n.elts))
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='frozenset' and len(n.args)==1 and not n.keywords:
            return frozenset(value(n.args[0]))
        raise AssertionError(ast.dump(n))
    for n in tree(text).body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in names:
            values[n.targets[0].id]=value(n.value)
    assert set(values)==set(names)
    assert all(type(v) in (str,frozenset) for v in values.values())
    return values

craw=(BASE/'CANDIDATE.json').read_bytes()
rraw=(BASE/'RESULT_R2.json').read_bytes()
c=json.loads(craw); r=json.loads(rraw)
assert c['base_commit']==r['base']=='b9319740f37d115735655490a5f3a89a5132cd19'
assert len(c['files'])==7
files={f['path']:f for f in c['files']}
review=[]
for f in c['files']:
    before=f['before'].encode(); after=f['after'].encode()
    assert pin(before)==f['before_pin'] and pin(after)==f['after_pin']
    assert (DONOR/f['path']).read_bytes()==before
    transformed=f['before']
    for span in f['spans']:
        assert transformed.count(span['before'])==1
        transformed=transformed.replace(span['before'],span['after'],1)
    assert transformed==f['after']
    for span in reversed(f['spans']):
        assert transformed.count(span['after'])==1
        transformed=transformed.replace(span['after'],span['before'],1)
    assert transformed==f['before']
    bd,ad=definitions(f['before']),definitions(f['after'])
    changed=[]
    for name,node in bd.items():
        assert name in ad
        if dump(node)!=dump(ad[name]): changed.append(name)
    if f['path']=='hepta/hia_agent_service.py':
        assert changed==['HIAAgentService']
        bc,ac=copy.deepcopy(bd['HIAAgentService']),copy.deepcopy(ad['HIAAgentService'])
        bm={n.name:n for n in bc.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
        am={n.name:n for n in ac.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
        assert set(bm)==set(am)
        assert [n for n in bm if dump(bm[n])!=dump(am[n])]==['_profiles']
        class RemoveImport(ast.NodeTransformer):
            def __init__(self,module,names): self.module=module; self.names=names; self.count=0
            def visit_ImportFrom(self,node):
                if node.level==1 and node.module==self.module and [(n.name,n.asname) for n in node.names]==self.names:
                    self.count+=1
                    return None
                return node
        rb=RemoveImport('hia_scalar_call_equivalence',[('METHOD','CORE_EQ_METHOD'),('DOMAIN','CORE_EQ_DOMAIN')])
        ra=RemoveImport('hia_scalar_proof_contract',[('SCALAR_CORE_METHOD','CORE_EQ_METHOD'),('SCALAR_CORE_DOMAIN','CORE_EQ_DOMAIN')])
        rb.visit(bc); ra.visit(ac)
        assert rb.count==ra.count==1 and dump(bc)==dump(ac)
    else:
        assert changed==[],(f['path'],changed)
    review.append({'path':f['path'],'before':f['before_pin'],'after':f['after_pin'],
                   'exact_reversible_spans':len(f['spans']),'existing_definitions':len(bd),
                   'changed_existing_definitions':changed})
scalar=('METHOD','PROFILE','CHECKER','DOMAIN','PROPERTY')
sv=declared_values(files['hepta/hia_scalar_call_equivalence.py']['before'],scalar)
sd=declared_values(files['hepta/hia_scalar_proof_contract.py']['after'],['SCALAR_CORE_'+n for n in scalar])
assert all(sv[n]==sd['SCALAR_CORE_'+n] for n in scalar)
macro=('STATE_SCHEMA','COMPARISON_SCHEMA','PHASES','ACTIONS')
assert declared_values(files['hepta/hia_agent_macro_policy.py']['before'],macro)==declared_values(files['hepta/hia_agent_macro_discovery.py']['after'],macro)
originals=[]
for name,item in r['complete_text_originals'].items():
    data=item['utf8'].encode()
    assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256']
    originals.append({'name':name,**pin(data)})
assert len(originals)==23
report=json.loads(r['complete_text_originals']['REPORT.json']['utf8'])
assert report['status']=='PASS' and report['closure']==[]
assert report['native_arm_qualification'] is False and report['product_qualification'] is False
assert r['original_limits']=={'owner_seconds':[180,180,180],'cleanup_seconds':3,'whole_seconds':570,'H_seconds':630}
assert report['elapsed_seconds']<570
owner_rows=[]
for owner in report['owners']:
    rec=owner['receipt']; clean=rec['cleanup']; phase=owner['phase']
    assert rec['qualification_seconds']==180 and rec['cleanup_seconds']==3
    assert not rec['timed_out'] and rec['exit_observed_before_deadline']
    assert rec['returncode']==(1 if phase=='before' else 0)
    assert rec['supervisor_returncode']==rec['returncode']
    assert clean['complete'] and clean['leader_reaped'] and clean['observed_echild']
    assert not clean['deadline_exceeded'] and clean['errors']==[] and clean['remaining_direct_children']==[]
    owner_rows.append({'phase':phase,'returncode':rec['returncode'],'reaped':True,'observed_echild':True})
assert [x['phase'] for x in owner_rows]==['prepare','before','candidate']
t=r['terminal']
assert t['state']=='succeeded' and t['exit_code']==0 and not t['timed_out'] and not t['automatic_retry'] and not t['cancelled']
assert t['output_complete'] and t['output_durable'] and t['terminal_publication_confirmed']
assert not any(t['log_truncated'].values()) and not any(t['log_errors'].values())
controls=r['controls']
assert controls['original_methods']==82 and controls['new_methods']==5 and controls['complete_methods']==87
assert controls['before']=={'testsRun':87,'failures':1,'errors':5,'skips':0,'original82_pass':True}
assert controls['candidate']=={'testsRun':87,'failures':0,'errors':0,'skips':0}
assert set(controls['expected_ids'])==set(c['expected_ids']) and len(set(c['expected_ids']))==87
# The source packet enumerates declarations in AST order. The actual runner
# uses unittest's ordinary discovery order; bind both original stderr streams.
executed={}
for name in ('before.stderr','candidate.stderr'):
    executed[name]=re.findall(r'^test\w+ \(([^)]+)\) \.\.\.([^\n]*)$',r['complete_text_originals'][name]['utf8'],re.M)
    assert [method for method,result in executed[name]]==controls['expected_ids']
assert all(result.strip()=='ok' for method,result in executed['candidate.stderr'])
assert all(result.strip()=='ok' for method,result in executed['before.stderr'] if '.EquivalenceDeclarationTests.' not in method)
a=json.loads(r['complete_text_originals']['ORDINARY_READ_ABBA.json']['utf8'])
rows=a['rows']; assert len(rows)==20
assert [x['label'] for x in rows]==['before','candidate','candidate','before']*5
assert all(x['returncode']==0 and x['stderr']['bytes']==0 for x in rows)
identities={label:next(x['identities'] for x in rows if x['label']==label) for label in ('before','candidate')}
assert all(x['identities']==identities[x['label']] for x in rows)
assert identities['before']['backend_sha256']==identities['candidate']['backend_sha256']
assert identities['before']['catalog_sha256']==identities['candidate']['catalog_sha256']
assert identities['before']['worker_sha256']!=identities['candidate']['worker_sha256']
for row in rows:
    for key in ('worker','backend','catalog'):
        flag='--expected-'+key+'-sha256'
        assert row['argv'][row['argv'].index(flag)+1]==row['identities'][key+'_sha256']
b=[x['elapsed_seconds'] for x in rows if x['label']=='before']
v=[x['elapsed_seconds'] for x in rows if x['label']=='candidate']
groups=[]
for i in range(5):
    q=rows[i*4:(i+1)*4]; mb=(q[0]['elapsed_seconds']+q[3]['elapsed_seconds'])/2; mv=(q[1]['elapsed_seconds']+q[2]['elapsed_seconds'])/2
    groups.append({'before':mb,'candidate':mv,'improvement':(mb-mv)/mb})
assert all(g['improvement']>0 for g in groups)
assert abs(statistics.mean(b)-r['abba']['mean_before'])<1e-12
assert abs(statistics.mean(v)-r['abba']['mean_after'])<1e-12
out={'schema':'hepta.audit.root-declaration-import-review.v1','candidate':pin(craw),'result':pin(rraw),
     'base':c['base_commit'],'job':r['job'],'files':review,'immutable_declarations_equal':9,
     'all_original_model_and_controller_functions_unchanged':True,'service_change':'only _profiles declaration import',
     'controls':{k:v for k,v in controls.items() if k!='expected_ids'},'originals':originals,'owners':owner_rows,
     'source_packet_domain_equals_executed_domain':True,'both_actual_natural_test_sequences_equal':True,
     'terminal_complete_durable':True,'budgets':r['original_limits'],'elapsed_seconds':report['elapsed_seconds'],
     'abba':{'calls':20,'order':'ABBA x 5','identities_by_source':identities,'before_mean_seconds':statistics.mean(b),'candidate_mean_seconds':statistics.mean(v),
             'relative_mean_improvement':1-statistics.mean(v)/statistics.mean(b),'groups':groups},
     'native_arm_producer_qualified':False,'new_combined_source_qualified':False,'whole_product_qualified':False}
p=OUT/'declaration-import-root-review.json'; p.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'review':pin(p.read_bytes()),'nine_declarations_equal':True,'seven_leaves_reviewed':True,'controls':out['controls'],
                  'mean_improvement':out['abba']['relative_mean_improvement'],'all_five_groups_improved':True,'whole_product_qualified':False}))
