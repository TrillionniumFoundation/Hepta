"""Build five explicitly selected current native Worker Core products.

Source-backed emission, nominal query/object linking and the original native
codec are retained. Read admission replays complete construction receipts;
no historical executable or ordinary CLI backend registration is inherited.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import struct
from tools import hia_current_worker_producer_prelude as c
from tools import hia_current_worker_native_build as construction
from tools import hia_current_worker_nominal as nominal_api
from tools import hia_current_worker_safe_proof as safe_api
from tools import hia_current_worker_core_layout as core
from tools import hia_current_worker_core_static as static
from tools import hia_current_worker_core_kits as kits
from tools.hia_native_store_build_support import verify_executable

DRIVER='tools/hia_current_worker_core_products.py'
BOOT='examples/hia_bootstrap/'
PRODUCTS=('hia-emit-object','hia-build-object','hia-import-assembly','hia-prepare-edit-query','hia-worker-scalar-implementation')
PREPARED_PATH=BOOT+'release_stage_prepared_current_core.hiastd'
RECIPE_PATH=BOOT+'release_stage_current_worker_core.hiastd'
STATIC_KINDS=('emit_object','import_assembly')
LINK_KINDS=('query','build_object')
LINK_POLICY='source_core_edit_link.hepta'
PACKED_POLICY='source_core_packed_assets.hepta'
LINKER_PACKER=BOOT+'elf_linker_filter_packer.hepta'
LINKER_SOURCE=BOOT+'elf_static_linker.hepta'
POLICIES=(BOOT+'source_core_application.hepta',BOOT+'source_core_codec.hepta',BOOT+LINK_POLICY,
          BOOT+PACKED_POLICY,BOOT+'source_filter_member.hepta')
LINK_ADAPTERS=('tools/hia_core_edit_query.S','tools/hia_core_edit_build_object.S',core.NOMINAL_ADAPTER,core.EDIT_ENVELOPE)
LINK_TEMPLATES=tuple(dict.fromkeys(core.NOMINAL_ADAPTER_ROLES[p][0] for p in LINK_ADAPTERS))
STATIC_TEMPLATES=tuple(dict.fromkeys(core.STATIC_ADAPTER_ROLES[p][0]
  for p in ('tools/hia_core_edit_emit_object.S','tools/hia_core_edit_import_assembly.S',core.EXEC_LAUNCHER)))

def payloads(kind):
    c.require(kind in LINK_KINDS,'only two explicitly selected nominal Core roles are supported')
    labels={**core.NOMINAL_IMAGE_LABELS,**core.NOMINAL_BUILD_IMAGES}
    bases=core.NOMINAL_BUILD_SOURCES if kind=='build_object' else core.NOMINAL_COMPONENTS
    return {**{bases[key]:label for key,label in labels.items()},**core.NOMINAL_CLI_IMAGES[kind]}

SOURCE_INPUTS=tuple(sorted(set((DRIVER,'tools/hia_current_worker_core_layout.py',
  'tools/hia_current_worker_core_static.py','tools/hia_native_store_build_support.py',
  *kits.SOURCE_INPUTS,*POLICIES,*LINK_ADAPTERS,*LINK_TEMPLATES,*STATIC_TEMPLATES,
  core.REGISTER_RELAY,core.EXEC_LAUNCHER,'tools/hia_core_edit_emit_object.S','tools/hia_core_edit_import_assembly.S',
  core.PACKER,BOOT+'core_edit/source_codec_packer.hepta',core.RELEASE_DEFLATE,core.ARGUMENT_PAYLOAD,
  LINKER_PACKER,LINKER_SOURCE,
  *(path for kind in STATIC_KINDS for path in static.source_paths(kind,core.PROGRAMS[kind][1])),
  *(path for kind in LINK_KINDS for path in payloads(kind))))))

def source_linker(tools):
    author=tools.kit('source_filter_member.hepta',LINKER_PACKER.removeprefix(BOOT))
    packet,_,_=tools.compile_sources({'hia-elf-link.hepta':LINKER_SOURCE.removeprefix(BOOT)})
    return tools.call(author,'build',packet)

def linked_implementations(tools,codec,prover):
    c.require(type(prover) is bytes and 176<=len(prover)<=8<<20,'complete admitted Safe Core executable required')
    linker=source_linker(tools)
    selected={kind:payloads(kind) for kind in LINK_KINDS}
    images={path:tools.compile(path)[1] for path in sorted({path for group in selected.values() for path in group})}
    originals={path:tools.source(path) for path in images}
    templates,objects={},{}
    for path in LINK_ADAPTERS:
        template,role=core.NOMINAL_ADAPTER_ROLES[path]
        if template not in templates: templates[template]=tools.kit(LINK_POLICY,template.removeprefix(BOOT))
        source=tools.source(path)
        if role==0:
            relay=tools.source(core.REGISTER_RELAY)
            frame=struct.pack('<8s3Q',b'HIACERL1',role,len(source),len(relay))+source+relay
        else: frame=struct.pack('<8sQQ',b'HIACEAD1',role,len(source))+source
        objects[path]=tools.call(templates[template],'build',frame)
        c.require(objects[path].startswith(b'\x7fELF\x02\x01\x01') and 64<=len(objects[path])<=1<<20,
                  'native nominal Core adapter did not return a bounded complete object')
    result={}
    for kind in LINK_KINDS:
        path='tools/hia_core_edit_'+kind+'.S';template,role=core.NOMINAL_ADAPTER_ROLES[path]
        adapters=[path,core.NOMINAL_ADAPTER]
        if kind=='query':adapters.append(core.EDIT_ENVELOPE)
        parts=[*(objects[p] for p in adapters),*(originals[p] for p in selected[kind])]
        if kind=='build_object':parts.append(prover)
        request=struct.pack('<8sQQ',b'HIACELK1',role,len(parts))
        request+=struct.pack('<'+'Q'*len(parts),*map(len,parts))+b''.join(parts)
        wire=tools.call(templates[template],'build',request)
        packed={}
        if kind=='build_object':
            for source in core.PACKED_BUILD_IMAGES:
                image=images[source];compressed=codec.compress(image,1<<20)
                packed[source]=struct.pack('<QQ32s',len(image),len(compressed),sha256(image).digest())+compressed
            author=tools.kit(PACKED_POLICY,core.PACKER.removeprefix(BOOT))
            frame=struct.pack('<8sQ',b'HIACPA01',len(wire))+wire+b''.join(packed.values())
            wire=tools.call(author,'build',frame)
        binary=tools.call(linker,None,wire)
        for source in selected[kind]:verify_executable(binary,packed.get(source,images[source]))
        if kind=='build_object':
            for label in ('build_shared_linker','build_verified_linker'):
                name=next(p for p,l in selected[kind].items() if l==label)
                verify_executable(binary,sha256(images[name]).digest())
            verify_executable(binary,struct.pack('<Q',len(prover))+sha256(prover).digest())
        c.require(len(binary)>=232,'linked Core ELF header is incomplete')
        writable=struct.unpack_from('<Q',binary,128)[0]
        c.require(232<=writable<=len(binary) and not any(memoryview(binary)[writable:]),
                  'linked nominal Core writable data is not wholly zero')
        result[kind]=(binary,{'adapter_sha256':{a:c.digest(objects[a]) for a in adapters},
          'link_input_sha256':c.digest(wire),'linked_bytes':len(binary),
          'source_sha256':{p:c.digest(originals[p]) for p in selected[kind]},
          'image_sha256':{p:c.digest(images[p]) for p in selected[kind]}})
    return result

def _safe_prover(safe):
    reference=c.modules()[1].checked_pin(safe.report['product'])
    return safe.capture.read(reference['path'], expected=reference,
                             limit=max(c.CAPACITY,reference['bytes']))

def construct(session,nominal,safe):
    tools=kits.NativeKits(session);codec=static.ReleaseCodec(tools)
    products={}
    for kind in STATIC_KINDS:
        name,roles=core.PROGRAMS[kind]
        paths=static.source_paths(kind,roles)
        named={Path(p).name:p.removeprefix(BOOT) for p in paths}
        c.require(len(named)==len(paths),'selected Core source aliases collide')
        _,images,sources=tools.compile_sources(named)
        inputs=[Path(p).name for p in paths];sections=[images[n] for n in inputs]
        if kind=='import_assembly':sections=[*sections[:3],static.indexed_images(sections[3:])]
        products[name]=static.product(tools,session.sources,codec,kind,inputs,sources,images,b'',sections)
    prover=_safe_prover(safe);safe.recheck();nominal.recheck()
    for kind,(implementation,details) in linked_implementations(tools,codec,prover).items():
        attached=prover if kind=='build_object' else None
        binary,packed=static.pack_implementation(tools,session.sources,codec,implementation,prover=attached)
        c.require(packed['implementation_sha256']==c.digest(implementation),'packed Core implementation differs')
        if attached is not None:
            c.require(packed['attached_prover_sha256']==c.digest(prover),'packed Core Safe verifier differs')
            products['hia-worker-scalar-implementation']=(implementation,details)
        products[core.PROGRAMS[kind][0]]=(binary,{**details,**packed})
    c.require(set(products)==set(PRODUCTS),'current Worker Core product closure differs')
    records={}
    for name in PRODUCTS:
        raw,_=products[name];path=session.publish(name,raw);records[name]=c.pin(path,raw)
    safe.recheck();nominal.recheck()
    return records,{'nominal':nominal.report,'safe':safe.report,'products':{n:products[n][1] for n in PRODUCTS},
      'fixed_static_roles':list(STATIC_KINDS),'fixed_link_roles':list(LINK_KINDS),
      'original_flat_seconds':20,'original_elf_seconds':120,'elf_observer_seconds':180,
      'cleanup_seconds':3,'whole_cli_backend_registered':False}

@dataclass(frozen=True)
class CoreProducts:
    folder:Path
    context:dict
    compiler:dict
    cold_report:dict
    capture:object
    sources:dict
    report:dict
    records:dict
    session:object
    nominal:object
    safe:object
    def recheck(self):
        self.nominal.recheck();self.safe.recheck();self.session.recheck()
    def prelude(self):
        self.recheck();r=construction.prelude(self.records);self.recheck();return r

def _open(output,context,compiler,cold_report,nominal_root,safe_root,*,execute):
    nominal=nominal_api.admit(nominal_root,context,compiler,cold_report)
    safe=safe_api.admit(safe_root,context,compiler,cold_report)
    session=construction.Session(output,context,compiler,cold_report,SOURCE_INPUTS,execute=execute)
    try:
        records,details=construct(session,nominal,safe);report=session.finish('core',details)
        result=CoreProducts(session.folder,context,compiler,cold_report,session.capture,session.sources,
                            report,records,session,nominal,safe)
        result.recheck();return result
    except BaseException as error:
        session.failure(error);raise

def build(output,context,compiler,cold_report,nominal_root,safe_root):
    return _open(output,context,compiler,cold_report,nominal_root,safe_root,execute=True)

def admit(output,context,compiler,cold_report,nominal_root,safe_root):
    return _open(output,context,compiler,cold_report,nominal_root,safe_root,execute=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--action',choices=('build','admit'),required=True)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(argv);cfg=c.document(a.input.read_bytes())
    c.require(type(cfg) is dict and set(cfg)=={'context','compiler','cold_report','nominal_root','safe_root'},
              'complete current Core and both original dependency reports required')
    selected=(build if a.action=='build' else admit)(a.output,**cfg)
    print(c.encoded(selected.report).decode(),end='')

if __name__=='__main__':main()
