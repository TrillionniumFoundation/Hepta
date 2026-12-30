"""Known packer frames. The components have the right ABI, never a live service."""
from functools import lru_cache
from hashlib import sha256
import struct

# Inputs for packing only. Do not run a packaged image.
FIXTURES = [
    'f6a2b1635aa22b21671f81dd8d0774d91a421f432be0482a51d48b4faccea2b8',
    '883cc72656c9023b4ca0b1299ea35cc275f6cb072aaea14cf4fbabce9c1196ee',
    '8a61940f2fa451057f3d5dd80c60090d5ed7a7c20acac9c2731ec9c658c866b6',
    '756ef6d5aca7f23dadbb40bead1492331ea3de33421941cb8f0be40a2d980e82',
]
FORMATS={
    'agent_snapshot_json_packer': ('HIAJSN01',1),
    'agent_stdio_packer': ('HIAAGNT2',4,0),
    'agent_store/bundle_packer': ('HIAUBPK1',4),
    'agent_store/namespace_init_packer': ('HIALPK01',1),
    'agent_store/packer': ('HIA4PK01',4),
    'agent_transaction_stager_packer': ('HIA3PK01',3),
    'agent_transaction_writer_packer': ('HIAWPK01',1),
    'artifact_publication_packer': ('HIAPUB01',2),
    'continuation_inprocess_packer': ('HIACTPK1',3),
    'continuation_packer': ('HIACTPK1',3),
    'controller_install_packer': ('HIACTIK1',3),
    'controller_stdio_packer': ('HIAMCPK1',1),
    'core_admission_cli_packer': ('HIACV001',1),
    'core_json_cli_packer': ('HIAJCLI1',2,0),
    'core_patch_cli_packer': ('HIAPCLI1',2),
    'core_patch_result_cli_packer': ('HIARCLI1',2),
    'core_workspace_cli_packer': ('HIAWCLI1',2,1),
    'core_workspace_facts_packer': ('HIAWJS01',1),
    'core_workspace_json_packer': ('HIAWJS01',1),
    'core_workspace_pipeline_packer': ('HIAWCP02',4,1),
    'job_cancel_packer': ('HIAJCK02',3),
    'job_entry_packer': ('HIAJEK01',2),
    'job_launch_packer': ('HIAJLNK1',3),
    'job_observation_packer': ('HIAJOK01',2),
    'job_receipt_packer': ('HIAJPK01',1),
    'job_submit_packer': ('HIAJSBK1',4),
    'job_supervisor_packer': ('HIAJOPK1',2),
    'mcp_job_bridge_packer': ('HIAJBP01',18),
    'mcp_request_audit_packer': ('HIARAU05',21),
    'mcp_service_packer': ('HIAMSP03',24),
    'native_filter_packer': ('HIAFLT01',1),
    'release_directory_packer': ('HIAINS01',2),
    'release_install_packer': ('HIAINS01',2),
    'release_selection_packer': ('HIASPK01',3),
    'selfhost_keyword_bundle_packer': ('HIAKWB01',2,(2<<32)|1),
    'source_build_packer': ('HIASBL01',3),
    'subprocess_packer': ('HIASUPK1',1)
}


@lru_cache
def components():
    from replay_entries import build,COMPILER_PATH
    from hepta.hia_agent_assembly import assemble_program
    from samples import ARM,TINY,need
    programs=[TINY]+[ARM.replace(b'":6',b'":%d'%n) for n in range(3)]
    bodies=[]
    for source,sha in zip(programs,FIXTURES,strict=True):
        assemble_program(source)
        blob=build(COMPILER_PATH,source)
        need(sha256(blob).hexdigest()==sha,'changed package component')
        bodies.append(blob)
    return bodies


def key(path):
    return path.removeprefix('examples/hia_bootstrap/').removesuffix('.hepta')


def request(name):
    from samples import q
    magic,count,*trailer=FORMATS[name]
    parts=[components()[n%4] for n in range(count)]
    if magic=='HIA4PK01':
        import json
        from replay_entries import ROOT,pin
        plan=json.loads(pin(ROOT/'examples/hia_bootstrap/agent_store/build-plan.json',
                            '1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d'))
        manifest=b'HIAMSI01'+q(1,4,0)
        for record in plan['modules']:
            role=record['role']
            size=136
            for unit in record['units']:
                size+=(-size)%8+plan['units'][unit]['image_bytes']
            manifest+=(f'module-{role}.bin'.encode().ljust(64,b'\0') + q(size) + bytes.fromhex(record['sha256'])
                       + q(record['workspace'],record['output'],role))
        parts[2]=manifest
    if magic=='HIAMSP03':
        # Use static test ELFs as inert nested images, never call them from a package.
        from replay_entries import SCRATCH,pin,OBSERVER,PACKER
        parts[-2:]=[pin(SCRATCH/'observer',OBSERVER),pin(SCRATCH/'packer',PACKER)]
    head=magic.encode()+q(*map(len,parts),*trailer)
    if magic=='HIAUBPK1':
        head=magic.encode()+q(1,4,0,*map(len,parts),0,0,0,0)
    if magic=='HIAMCPK1':
        head=magic.encode()+q(0)
    if magic=='HIACTPK1':
        head=magic.encode()+q(len(parts[0]),1,1024,128,64,3,1,len(parts[1]),len(parts[2]),1,0)
    if magic=='HIAMSP03':
        head+=sha256(parts[-2]).digest()+sha256(parts[-1]).digest()
    return head,parts


def trial(path):
    from samples import Case
    name=key(path)
    head,parts=request(name)
    return Case(name,'pack',head+b''.join(parts),8<<20,16<<20,a=65536)


def check(test,status,out):
    from samples import need,q
    head,parts=request(test.label)
    payload=b''.join(parts)
    bundle=test.label=='agent_store/bundle_packer'
    indirect=test.label in ('continuation_packer','continuation_inprocess_packer')
    aligned=bundle or test.label in ('agent_store/packer','agent_transaction_stager_packer')
    if aligned:
        buf=bytearray()
        for part in parts:
            buf.extend(bytes(-len(buf)%8))
            buf.extend(part)
        payload=bytes(buf)
    need(len(payload)+128<=status<=len(out),(test.label,status,'no image'))
    data=out[:status]
    need(data.endswith(payload),'component bytes')
    if bundle:
        need(data[8:16]==b'HIAUNIT1','bundle magic')
    else:
        if test.label=='continuation_inprocess_packer':
            need(data[:24]==b'HIAINP01'+q(1,176),'in-process header')
        else:
            need(data.startswith(b'\x7fELF\2\1\1') and struct.unpack_from('<HHI',data,16)==(2,62,1),
                 (test.label,'wrong ELF',status,data[:24]))
        need(struct.unpack_from('<QQ',data,96)==(status,status),'ELF length')
    if indirect:
        base=status-len(payload)-112
        pool=base+112+len(parts[0])-176
        expect=b'HIACTN01'+q(1,1024,128,64,3,1,0,pool,len(parts[1]),pool+len(parts[1]),len(parts[2]),1,0)
        need(data[base:base+112]==expect,'continuation metadata')
    pos=status-len(payload)
    destinations=set()
    for part in parts:
        if aligned:
            pos+=(-pos)%8
        destinations.add(pos)
        pos+=len(part)
    # Match fixed branch encodings only, with each destination independently derived.
    seen=set()
    for at in range(0 if bundle else 176,min(destinations)-4):
        if data[at]==(0xe9 if bundle else 0xe8):
            target=at+5+struct.unpack_from('<i',data,at+1)[0]
            if target in destinations:
                seen.add(target)
    if test.label=='mcp_service_packer':
        need(all(sha256(p).digest() in data[:min(destinations)] for p in parts[-2:]),'missing pins')
    if test.label=='agent_store/packer':
        target=sorted(destinations)[2]
        need(any(data[i:i+3]==bytes.fromhex('488d35') and
                 i+7+struct.unpack_from('<i',data,i+3)[0]==target for i in range(176,min(destinations)-6)),
             'missing RIP-relative manifest')
        seen.add(target)
    want=1 if indirect else len(parts)-2 if test.label=='mcp_service_packer' else len(parts)
    need(len(seen)==want,(test.label,'component targets',seen,destinations))
    return dict(parts=len(parts),relative_targets=len(seen),image=sha256(data).hexdigest())
