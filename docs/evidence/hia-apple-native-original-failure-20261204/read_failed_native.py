"""Independently read the complete original dyld-failed finite Apple run.
This pure file reader executes no HIA program or native target image.
"""
from pathlib import Path
import argparse,ast,hashlib,importlib.util,io,json,stat,struct,zipfile
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--archive',required=True)
parser.add_argument('--inventory',required=True)
parser.add_argument('--observer',required=True)
parser.add_argument('--output',required=True)
args=parser.parse_args()
archive=Path(args.archive).read_bytes()
inventory_raw=Path(args.inventory).read_bytes()
assert len(archive)==385003
assert hashlib.sha256(archive).hexdigest()=='f8c803d91442896d9a96134d1d1f89eba468800b70985b418fcf105456f54b8c'
assert len(inventory_raw)==9514
assert hashlib.sha256(inventory_raw).hexdigest()=='a36cf0362e3348d722493eab40d079196d71aa2ae3deadfbde4d055f4d47443a'
inventory_framing='standard-json'
try:
    inventory=json.loads(inventory_raw)
except json.JSONDecodeError:
    assert inventory_raw.endswith(b'\\n')
    inventory=json.loads(inventory_raw[:-2])
    inventory_framing='original collector appended a literal backslash-n; original bytes retained, body parsed explicitly without that two-byte suffix'
originals={}
with zipfile.ZipFile(io.BytesIO(archive)) as z:
    entries=z.infolist()
    assert len(entries)==27 and len({x.filename for x in entries})==27 and z.testzip() is None
    wanted={x['path']:x for x in inventory['files']}
    assert set(wanted)=={x.filename for x in entries}
    for entry in entries:
        path=Path(entry.filename)
        assert not path.is_absolute() and '..' not in path.parts
        row=wanted[entry.filename];raw=z.read(entry)
        assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
        assert stat.S_ISREG(entry.external_attr>>16)
        assert stat.S_IMODE(entry.external_attr>>16)==row['mode']
        originals[entry.filename]=raw
report_raw=originals['REPORT.json']
assert len(report_raw)==2473712 and hashlib.sha256(report_raw).hexdigest()=='4d53545524b260d78f9128984695c0c71bc0a4fd6094d7de1c2d7cc386c98b19'
report=json.loads(report_raw)
assert report['status']=='failed' and report['passed'] is False and report['results']==[]
assert len(report['commands'])==6 and all(x['terminal_echild'] and x['complete'] for x in report['commands'])
assert [x['returncode'] for x in report['commands']]==[0,0,0,0,0,-6]
program=originals['00-abi-matrix-single/program']
assert len(program)==94040 and hashlib.sha256(program).hexdigest()=='98657d6ba6f8548b2bcc7a5b72e0ed7d38546d495a650a70a92ef5f34ec7a70d'
header=struct.unpack_from('<8I',program)
assert header[:4]==(0xfeedfacf,0x100000c,0,2)
commands=[];at=32
for _ in range(header[4]):
    cmd,size=struct.unpack_from('<II',program,at)
    assert size>=8 and size%8==0 and at+size<=32+header[5]
    commands.append(cmd);at+=size
assert at==32+header[5] and 0x1b not in commands
errors=[(name,raw) for name,raw in originals.items() if b'missing LC_UUID load command' in raw]
assert errors and any(len(raw)==180 for _,raw in errors)
observer=Path(args.observer)
source=observer.read_bytes();ast.parse(source)
spec=importlib.util.spec_from_file_location('root_independent_apple_uuid_reader',observer)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
try:
    module.inspect_executable(program)
except ValueError as error:
    assert str(error)=='exactly one LC_UUID is required before target execution'
    rejection=str(error)
else:
    raise AssertionError('revised inspector accepted original actual dyld-failed image')
assert b'"-Wl,-no_uuid"' not in source
result={
 'schema':'hepta.hia.apple-original-native-failure-independent-readback.v1',
 'product_commit':'cc2a72a4e8f91c1330ed2e67a2398b52f16309b5',
 'original_native_job':'1a24138d1b6-e37d-9c4b',
 'original_archive':{'bytes':len(archive),'sha256':hashlib.sha256(archive).hexdigest()},
 'inventory':{'bytes':len(inventory_raw),'sha256':hashlib.sha256(inventory_raw).hexdigest(),'framing':inventory_framing},
 'all_original_files':len(originals),'all_original_bytes':sum(map(len,originals.values())),
 'all_full_bytes_hashes_modes_crc_checked':True,
 'original_report':{'bytes':len(report_raw),'sha256':hashlib.sha256(report_raw).hexdigest()},
 'commands':6,'all_commands_terminal_echild':True,'returncodes':[0,0,0,0,0,-6],
 'original_successful_scenarios':0,'original_hia_call_observations':0,
 'original_final_image':{'bytes':len(program),'sha256':hashlib.sha256(program).hexdigest(),'uuid_commands':0},
 'revised_observer':{'bytes':len(source),'sha256':hashlib.sha256(source).hexdigest()},
 'revised_inspector_rejected_original_failed_image_before_execution':rejection,
 'revised_native_execution':False,'qualified':False
}
with Path(args.output).open('x') as stream:
    stream.write(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True))

