"""Freeze all synthetic native qualification members before any execution."""
from pathlib import Path
import base64, copy, gzip, hashlib, json, random, sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.qualify_hia_core_admission_result import fixture_context,digest,save_record,source_snapshot
context=fixture_context()
BASE,SOURCE=context["base"],context["source"]
save=lambda name,value:save_record(context,name,value)
snapshot=lambda:source_snapshot(context["expected_commit"])

sys.path.insert(0, str(SOURCE))
from tests.test_hia_core_admission_result import VALID, cases, wire, reference
from tools.generate_hia_function_shape import TYPES

groups = {}
def add(group, label, value, flags=0, raw=False):
    payload = value if raw else wire(value)
    result = reference(payload, flags)
    expected = None if result is None else {
        'type': result[0].__module__+'.'+result[0].__qualname__,
        'code': result[1], 'message': result[2], 'location': result[3],
        'related_values': list(result[4])}
    groups.setdefault(group, []).append({'label':label,'flags':flags,
        'input_bytes':len(payload),'input_sha256':digest(payload),
        'input_base64':base64.b64encode(payload).decode(), 'expected':expected})

before=snapshot()
for label,raw,flags in cases():add('fixed',label,raw,flags,True)
json_rows=(b'',b'{',b'\xff',b'"\\x"',b'"\\ud800"',b'[0 0]',
           b'{"x":0,"x":"\\x"}',b'{"x" 0}',b'0 0',b'['*65+b'0'+b']'*65)
for i,raw in enumerate(json_rows):add('json','original-json-'+str(i),raw,raw=True)
for i,value in enumerate((None,False,0,[],{},'x')):add('json','wrong-root-'+str(i),value)
escaped=wire(VALID).replace(b'"name"',b'"na\\u006de"').replace(b'"identity"',b'"ident\\u0069ty"')
add('json','escaped-keys-and-identifiers',escaped,raw=True)

for typ in TYPES:
    for flags in range(4):
        fn=copy.deepcopy(VALID)
        fn['params'][0]['type']=fn['blocks'][0]['params'][0]['type']=typ
        fn['returns']=[typ]
        if flags&2:fn['return_loans']=['x' if typ in ('readbuf','mutbuf') else None]
        add('features','vm-'+typ+'-'+str(flags),fn,flags)
        fn.pop('return_loans',None)
        add('features','old-without-origin-'+typ+'-'+str(flags),fn,flags)
        fn['return_loans']=['x']
        add('features','old-explicit-origin-'+typ+'-'+str(flags),fn,flags)
for i,name in enumerate(('','x'*128,'x'*129,'__hia_private','__hia_','__hi','á','a.b','0a','malloc','free','_')):
    fn=copy.deepcopy(VALID);fn['name']=name;add('features','identifier-'+str(i),fn)
for i,effect in enumerate(([],['read'],['read','write','alloc','trap'],['read','read'],['x'],[True],None)):
    fn=copy.deepcopy(VALID);fn['effects']=effect;add('features','effect-'+str(i),fn)

values=(None,False,0,'x',[],{},['x'])
for field in VALID:
    for i,value in enumerate(values):
        fn=copy.deepcopy(VALID);fn[field]=copy.deepcopy(value);add('structure','function-'+field+'-'+str(i),fn)
    fn=copy.deepcopy(VALID);del fn[field];add('structure','missing-'+field,fn)
for field in VALID['blocks'][0]:
    for i,value in enumerate(values):
        fn=copy.deepcopy(VALID);fn['blocks'][0][field]=copy.deepcopy(value);add('structure','block-'+field+'-'+str(i),fn)
for field in ('name','type'):
    for i,value in enumerate(values):
        fn=copy.deepcopy(VALID);fn['params'][0][field]=copy.deepcopy(value);add('structure','parameter-'+field+'-'+str(i),fn)
for size in (2,3,9):
    fn=copy.deepcopy(VALID)
    for index in range(size-1):
        name='block'+str(index)
        fn['blocks'].append({'id':name,'params':[],'ops':[],'term':{'op':'jump','target':name,'args':[]}})
    fn['blocks'][0]['term']={'op':'jump','target':'block0','args':[]}
    add('structure','cfg-'+str(size)+'-base',fn)
    fn['blocks'][1]['term']={'op':'branch','cond':'x','then':{'target':'block0','args':[]},
                           'else':{'target':fn['blocks'][-1]['id'],'args':[]}}
    add('structure','cfg-'+str(size)+'-branch',fn)
    random.Random(331).shuffle(fn['blocks']);add('structure','cfg-'+str(size)+'-shuffle',fn)
for i,term in enumerate(({'op':'ret','values':[]},{'op':'trap','code':'user'},
 {'op':'trap','code':'not_a_trap'},{'op':'jump','target':'entry','args':['x']},
 {'op':'jump','target':'missing','args':[]},{'op':'branch','cond':'bad-name','then':{},'else':{}},
 {'op':'unknown'},{},None)):
    fn=copy.deepcopy(VALID);fn['blocks'][0]['term']=term;add('structure','terminator-'+str(i),fn)

rng=random.Random(495900)
for i in range(40):
    fn=copy.deepcopy(VALID)
    for _ in range(rng.randint(2,4)):
        targets=[fn];blocks=fn.get('blocks')
        if type(blocks) is list and blocks and type(blocks[0]) is dict and blocks[0]:targets.append(blocks[0])
        target=rng.choice(targets)
        target[rng.choice(tuple(target))]=rng.choice((None,False,0,'bad-name',[],{}))
    add('multifault','vm-random-'+str(i),fn)
rng=random.Random(830492)
candidates=(None,False,0,'bad-name',[],{},['x'],['u32'])
for i in range(500):
    fn=copy.deepcopy(VALID);fn['return_loans']=[rng.choice((None,'x','missing',True))]
    for _ in range(rng.randrange(1,5)):
        key=rng.choice(tuple(fn));fn[key]=copy.deepcopy(rng.choice(candidates))
    flags=int(bool(rng.randrange(2)))+2*int(bool(rng.randrange(2)))
    add('multifault','original-random-'+str(i),fn,flags)

fn={'name':'full','params':[],'returns':[],'effects':[],'entry':'b0','blocks':[]}
for i in range(4096):
    term={'op':'jump','target':'b'+str(i+1),'args':[]} if i<4095 else {'op':'ret','values':[]}
    fn['blocks'].append({'id':'b'+str(i),'params':[],'ops':[],'term':term})
add('limits','4096-blocks',fn)
fn['blocks'].append({'id':'extra','params':[],'ops':[],'term':{'op':'ret','values':[]}})
add('limits','4097-blocks',fn)
fn=copy.deepcopy(VALID);fn['blocks'][0]['ops']=[{'op':'opaque','args':[],'out':[],'attrs':{'payload':[]}}]
def nodes(value):
    pending=[value];count=0
    while pending:
        value=pending.pop();count+=1
        if type(value) is dict:pending.extend(value.values())
        if type(value) is list:pending.extend(value)
    return count
payload=fn['blocks'][0]['ops'][0]['attrs']['payload'];payload.extend([None]*(262144-nodes(fn)))
assert nodes(fn)==262144
add('limits','262144-nodes',fn)
payload.append(None);add('limits','262145-nodes',fn)
nested=None
for _ in range(58):nested=[nested]
fn['blocks'][0]['ops'][0]['attrs']['payload']=nested
add('limits','64-depth',fn)
fn['blocks'][0]['ops'][0]['attrs']['payload']=[nested]
add('limits','65-depth',fn)
attrs=fn['blocks'][0]['ops'][0]['attrs'];attrs['payload']=''
attrs['payload']='x'*(8388608-len(wire(fn)))
assert len(wire(fn))==8388608
add('limits','8388608-bytes',fn)

inventory=[]
for group,rows in groups.items():
    target=BASE/'fixtures'/('group-'+group+'.jsonl.gz');target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as file:
        with gzip.GzipFile(filename='',mode='wb',fileobj=file,mtime=0) as stream:
            for row in rows:stream.write(json.dumps(row,separators=(',',':'),sort_keys=True).encode()+b'\n')
    raw=target.read_bytes()
    inventory.append({'group':group,'path':str(target.relative_to(BASE)),
        'cases':len(rows),'bytes':len(raw),'sha256':digest(raw),
        'members':[{'label':r['label'],'flags':r['flags'],'input_bytes':r['input_bytes'],
                    'input_sha256':r['input_sha256'],'expected':r['expected']} for r in rows]})
after=snapshot();assert before==after
save('fixture-preparation.json',{'status':'FIXTURES_ONLY_NO_NATIVE','source_before':before,'source_after':after,'groups':inventory})
plan={'status':'FIXED_BEFORE_NATIVE_EXECUTION','base_commit':before['base_commit'],
      'native_build_route':['original build_seed','original compile_stage B1 seed-shared','original compile_stage B2 flat',
                            'B1 and B2 byte equality','original compile_stage core-admission-result'],
      'compiler_limits':{'wall_seconds':20,'cpu_seconds':10,'address_bytes':256<<20,'stack_bytes':8<<20,
                         'file_bytes':16<<20,'descriptors':32,'input_output_workspace_bytes_each':1<<20},
      'seed_linker_limits':{'identity_wall_seconds':10,'link_wall_seconds':60,'existing_cleanup_seconds':3},
      'diagnostic_groups':[{k:r[k] for k in ('group','path','cases','bytes','sha256')} for r in inventory],
      'diagnostic_calls_per_fixture':2,
      'additional_group':'protocol-and-custody',
      'additional_checks':['native packet 25 word mutations','3 cross-invocation bindings','3 malformed packet types/lengths',
                           '8 arena header mutations','2 one-byte-short scratch buffers','invalid flags',
                           'public over-byte guard before image','raw-ABI HIA BYTE_LIMIT',
                           'real source, manifest and image drift during call','wrong manifest hash',
                           'loaded bytes equal exact compiled image and mapping is RX before/after every group'],
      'diagnostic_supervision':{'wall_seconds_per_group':20,'existing_run_bounded_cleanup_seconds':3,
          'cpu_seconds':10,'address_bytes':256<<20,'stack_bytes':8<<20,'file_bytes':16<<20,'descriptors':32,
          'stdout_stderr_bytes_each':1<<20,
          'distinction':'The retained FunctionShapeNativeTests FFI calls have no independent per-call owner wall limit. These are new finite group guards using existing run_bounded, not a claim of an existing FFI/MCP owner.'},
      'policy':{'no_timeout_retries':True,'no_budget_increase':True,'no_default_selector_changes':True,
                'no_execute_or_adopt':True,'nonce_is_invocation_tag_not_transferable_proof':True,
                'native_timings_are_not_performance_comparisons':True},
      'limitations':['function-shape unit only','not whole Core/body/exports or outer function_index',
                     'public over-byte diagnose is ValueError; separate raw-ABI branch is not public admission'],
      'total_fixtures':sum(r['cases'] for r in inventory)}
save('plan.json',plan)
print(json.dumps({k:v for k,v in plan.items() if k!='policy'}))

