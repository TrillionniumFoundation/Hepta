#!/usr/bin/env python3
"""Verify the complete retained evidence without executing any retained code."""
import gzip,hashlib,io,json,lzma,struct,tarfile
from pathlib import Path

ROOT=Path(__file__).absolute().parent

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\x00'+raw).hexdigest()}

def archive(name,expected):
    raw=(ROOT/name).read_bytes()
    assert pin(raw)==expected['archive']
    members={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:xz')as stream:
        for entry in stream:
            assert entry.isfile() and entry.name not in members
            assert not entry.name.startswith('/') and '..' not in entry.name.split('/')
            assert 0<=entry.size<=20000000 and len(members)<300
            payload=stream.extractfile(entry).read();assert len(payload)==entry.size
            members[entry.name]=payload
    assert len(members)==expected['members']
    if 'ARCHIVE-CONTENTS.json' in members:
        index=json.loads(members['ARCHIVE-CONTENTS.json'])
        assert set(members)==set(index)|{'ARCHIVE-CONTENTS.json'}
        for name,expected_pin in index.items():assert pin(members[name])==expected_pin
    else:
        index=json.loads(members['EVIDENCE-INDEX.json'])
        assert index['all_sources_read_twice_unchanged'] is True
        assert set(members)=={row['member']for row in index['files']}|{'EVIDENCE-INDEX.json'}
        for row in index['files']:
            actual=pin(members[row['member']])
            assert actual['bytes']==row['bytes'] and actual['sha256']==row['sha256']
    return members

manifest=json.loads((ROOT/'MANIFEST.json').read_bytes())
assert manifest['claims']=={'whole_default_installation_passed':False,'mcp_acceptance_passed':False,
 'fresh_agent_passed':False,'original_failures_preserved':True,'qualification_inputs_modified':False}
data={name:archive(name,expected)for name,expected in manifest['archives'].items()}
kits=data['actual-kit-calls-and-inputs.tar.xz']
for version,calls,passed in (('v1',9,False),('v2',12,True)):
    base='filter-kits-'+version
    result=json.loads(kits[base+'/result.json']);owner=json.loads(kits[base+'/owner-terminal-report.json'])
    assert result['passed'] is owner['passed'] is passed
    assert result['installation_qualified'] is False and result['whole_common_qualification'] is False
    assert len(result['calls'])==calls
    for n,call in enumerate(result['calls']):
        assert call['returncode']==0 and call['stderr']['bytes']==0
        for name,key in (('stdin','input'),('stdout','stdout'),('stderr','stderr')):
            raw=kits[base+'/calls/%02d-'%n+call['label']+'/'+name]
            assert {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}==call[key]
    assert owner['final_cleanup']['observed_echild'] and owner['final_cleanup']['remaining']==[]
    assert owner['work_seconds']==600 and owner['outer_seconds']==620
    terminal=json.loads(kits[base+'/outer/exit.json'])
    assert terminal['exit_code']==(0 if passed else 1) and not terminal['timed_out']
    assert terminal['output_complete'] and terminal['output_durable']
    witness=json.loads(kits[base+'/outer/exit.witness.json'])
    assert witness['exit_sha256']==hashlib.sha256(kits[base+'/outer/exit.json']).hexdigest()
result=json.loads(kits['filter-kits-v2/result.json'])
assert len(result['negative_controls'])==16 and all(x['rejected'] is True for x in result['negative_controls'])
assert result['cold_admission']['complete_source_count']==1910 and result['all_inputs_unchanged']
for kind,packer_size in (('small',17097),('wide',15355)):
    base='filter-kits-v2/'+kind
    body,objects=kits[base+'/body.elf'],kits[base+'/objects.elf']
    assert objects==kits[base+'/second-objects.elf'] and body==kits[base+'/independent-body.elf']
    assert objects==body+kits[base+'/footer.bin']
    assert struct.unpack('<7Q8s',objects[-64:])==(len(body),39267,645560,packer_size,358,586,708,b'HIAKIMG1')
    role_names=('source_build_policy.hepta','selfhost.hepta','source_build_packer.hepta')
    prefix=kits['filter-kits-v2/independent-unbound-prefix.bin'];assert len(prefix)==905
    expected=bytearray(prefix);starts={}
    for role in role_names:
        starts[role]=len(expected);expected+=kits[base+'/'+role+'.bin']
    assert kits[base+'/selfhost.hepta.bin']==kits['actual-capabilities/B3.flat']
    for site,role in ((358,role_names[0]),(867,role_names[0]),(586,role_names[1]),(708,role_names[2])):
        assert expected[site-1]==0xe8;struct.pack_into('<i',expected,site,starts[role]-site-4)
    struct.pack_into('<2Q',expected,96,len(expected),len(expected))
    assert bytes(expected)==body
value=data['value-node348-original-diagnostic.tar.xz']
diagnostic=json.loads(value['actual/10-result.json'])
assert diagnostic['diagnostic_completed'] and not diagnostic['component_gate_passed'] and diagnostic['returncode']==65
assert diagnostic['current_original_node']['index']==348 and diagnostic['current_original_node']['op']==8
assert diagnostic['comparison']['left_hex']==manifest['value_checkpoint']['actual_source_sha256']
assert diagnostic['comparison']['right_hex']==manifest['value_checkpoint']['historical_literal_sha256']
state=value['actual/13-terminal-state.bin']
assert len(state)==diagnostic['terminal_state']['bytes'] and hashlib.sha256(state).hexdigest()==diagnostic['terminal_state']['sha256']
assert diagnostic['terminal']['published']==0 and diagnostic['last_child_receipt']['exit_code']==0
original=data['original-default-installation-failure.tar.xz']
assert json.loads(original['07-owner-terminal-report.json'])['passed'] is False
assert json.loads(original['03-exit.json'])['exit_code']==1
assert len(original['13-03-ordinary-release.stderr'])==len(original['14-03-ordinary-release.stdout'])==0
print(json.dumps({'complete_archive_verification':'PASS','original_whole_installation':'FAIL',
 'value_native_result':'REJECTED_AT_ORIGINAL_NODE_348','kit_v1':'FAIL','kit_v2':'PASS_COMPONENT_ONLY',
 'native_calls_v2':12,'negative_controls_v2':16,'archived_code_executed':False,'installation_qualified':False},sort_keys=True))
