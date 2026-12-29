"""Append the independent Service installation stage to the native Worker owner.

The caller is the original WorkerRecipe instance. All identity and release
inputs come from its native import/retain registry; this author is not an
installer or a runtime dependency.
"""
from pathlib import Path
import struct
from tools.hia_worker_installation_declarations import protocol as selected_protocol
from tools.generate_hia_worker_install_owner import STAGES
from tools.hia_native_worker_capsule_roles import BOOTSTRAP_FILES

def recipe_path(number,kind):
    selected=selected_protocol(number)
    if type(kind) is not str or kind not in STAGES:
        raise ValueError('unknown current Worker installation stage')
    return f'examples/hia_bootstrap/{selected.install_stem}_{kind}.hiastd'

ROOT=Path(__file__).resolve().parents[1]
RECIPE_PATH='examples/hia_bootstrap/worker_install_service_slot_lease.hiastd'
ROLES=["hia-worker-admit","hia-worker-journal-call","hia-agent-worker-arguments","hia-agent-mcp-input-schema","hia-agent-rollback-journal","hia-agent-journal","hia-agent-store","hia-agent-store-ready","hia-service-slot-lease-store-unique","hia-agent-rollback-journal-records","hia-agent-rollback-journal-observation","hia-agent-artifact-capture","hia-agent-artifact-authority","hia-artifact","hia-agent-context-request","hia-agent-discovery-carrier","hia-agent-discovery-artifact","hia-agent-discovery-effect","hia-worker-response","hia-agent-mcp-response-schema","hia-agent-journal-cost","hia-worker-terminal","hia-agent-rollback-diagnostic","hia-agent-context-control-launcher","hia-agent-context-effect","hia-agent-context-store","hia-agent-context-record","hia-agent-context-payload","hia-agent-context-workload","hia-agent-context-cost","hia-nominal-constructor","hia-service-slot-lease-filter","hia-agent-native-artifact-metadata","hia-agent-borrowed-export-wire","hia-service-slot-lease-invoke-filter","hia-service-slot-lease-call","hia-direct-call","hia-service-slot-lease-buffer-filter","hia-service-slot-lease-worker-carrier","hia-agent-discovery-bootstrap-plan","hia-agent-discovery","hia-agent-discovery-bootstrap-assemble","hia-agent-store-init","hia-agent-store-unique","hia-agent-discovery-bootstrap-carrier"]
PRODUCTS=('hia-service-slot-lease-launcher','hia-service-slot-lease-install-bind',
          'hia-service-slot-lease-capsule-check','hia-service-slot-lease-entry-pack',
          'service-slot-lease-entry.image.bin')

def service_slot_lease(r,m=None):
    binder=r.import_product('hia-service-slot-lease-install-bind')
    checker=r.import_product('hia-service-slot-lease-capsule-check')
    launcher=r.import_product('hia-service-slot-lease-launcher')
    entry_packer=r.import_product('hia-service-slot-lease-entry-pack')
    entry_body=r.import_product('service-slot-lease-entry.image.bin')
    def bind(mode,kind,*parts):
        return r.run(binder,r.wire(b'HIASIB01',(mode,kind,len(parts)),parts),operation=0)
    def authority(body,mode,ordinal):
        pin=r.digest(body)
        wire=r.concat(r.literal(struct.pack('<8s2Q',b'HIASCC01',mode,ordinal)),
                      r.length(body),pin,body)
        reply=r.run(checker,wire,operation=0)
        r.node(8,(reply,r.concat(r.literal(b'HIASCO01'),pin)))
        return pin
    rows=[]
    for ordinal,name in enumerate(ROLES,1):
        body=r.import_product(name)
        rows.append(r.concat(r.q(ordinal),r.length(body),authority(body,2,ordinal)))
    pins=r.import_product('worker-identity-pins.bin')
    roots=r.import_product('worker-roots.bin')
    package=r.import_product('worker-package-pin.bin')
    profile=r.import_product('worker.json')
    catalog=r.source('docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json')
    docparts=[r.literal(struct.pack('<8sQ',b'HIADBF01',len(BOOTSTRAP_FILES)))]
    for _,name in BOOTSTRAP_FILES:
        source=r.source('docs/'+name)
        docparts.extend((r.q(len(name)),r.length(source),r.literal(name.encode()),source))
    documents=r.concat(*docparts)
    # Native owner supplies the sealed request FD required by Discovery.
    discovery=r.run(r.import_product('hia-agent-discovery'),bind(6,0,pins,roots),operation=0)
    capsule=bind(5,1,pins,catalog,roots,r.empty,documents,discovery,r.concat(*rows))
    authority(capsule,1,0)
    r.publish('service-slot-lease-capsule.bin',capsule,0o400,r.digest(capsule))
    manifest=bind(7,1,capsule,launcher,package)
    r.publish('service-slot-lease.json',manifest,0o400,r.digest(manifest))
    config=bind(3,0,profile,capsule,launcher,pins,roots,package)
    code=r.concat(entry_body,config,r.length(config))
    executable=r.run(entry_packer,r.concat(r.literal(b'HIASSE01'),r.length(code),code),operation=0)
    packer_source=r.source('examples/hia_bootstrap/service_slot_lease_entry_packer.hepta')
    adapter_source=r.source('tools/hia_service_slot_lease_entry.S')
    instructions=r.literal((struct.pack('<Q',1)+b'\xe8')*3)
    r.node(10,(2,3,executable,code,packer_source,adapter_source,r.q(0,0,0),instructions))
    r.publish('hia-service-slot-lease',executable,0o500,r.digest(executable))

def build_recipe(model,*,protocol='03'):
    selected=selected_protocol(protocol)
    from tools.generate_hia_worker_install_recipes import WorkerRecipe
    r=WorkerRecipe(model,protocol=selected.number)
    service_slot_lease(r,model)
    r.release_dead_views()
    assert len(r.nodes)<=8192 and r.next_handle<=2049 and len(r.binary())<=1048576
    assert r.published==['service-slot-lease-capsule.bin','service-slot-lease.json','hia-service-slot-lease']
    return r

def outputs(model,*,protocol='03'):
    r=build_recipe(model,protocol=protocol)
    return {recipe_path(protocol,'service_slot_lease'):r.binary()}
