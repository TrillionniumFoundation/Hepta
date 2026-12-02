"""Source-bound hosted custody for the four-stage native workspace filter.

This builder does not grant native-only installation or whole Core compilation.
Full primitive Core admission precedes the existing bounded native compiler.
"""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import (
    admit_cold_build, build as build_candidate, current_sources,
)
from tools.hia_component_input_custody import capture_component_custody, verify_component_custody
from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS, read_cold_build_inputs
from tools.hia_native_cold_admission import SCHEMA as NATIVE_COLD_SCHEMA, read_json
import struct
from tools.generate_hia_core_workspace_pipeline import MAGIC,BUNDLE_LIMIT
from tools.hia_selfhost_contract import PROFILE
from tools.qualify_hia_selfhost import compile_stage, release_compiler_calls
from tools.qualify_hia_selfhost_cli import inspect_executable
from hepta.hia_json_preflight_native import NativeHiaJsonImage

SCHEMA='hepta.hia.core-workspace-pipeline-build.v2'
SOURCES=('examples/hia_bootstrap/core_workspace_json.hepta',
         'examples/hia_bootstrap/core_admission.hepta',
         'examples/hia_bootstrap/core_json_frontend.hepta',
         'examples/hia_bootstrap/core_workspace_pipeline_packer.hepta',
         'examples/hia_bootstrap/selfhost.hepta')

INPUTS=(*SOURCES, 'tools/build_hia_core_workspace_pipeline.py',
        'tools/compile_hia_core_workspace.py', 'tools/hia_component_input_custody.py')


def build(output,compiler,cold_report):
    paths=[compiler,cold_report,*(ROOT/name for name in INPUTS)]
    pins={p:p.read_bytes() for p in paths}
    native_inputs=None
    try:
        report=read_json(pins[cold_report])
        if type(report) is dict and report.get('schema')==NATIVE_COLD_SCHEMA:
            native_inputs=read_cold_build_inputs(cold_report)
            if (native_inputs.report_bytes!=pins[cold_report]
                    or native_inputs.compiler_bytes!=pins[compiler]):
                raise ValueError('selected compiler or report differs from the original native cold campaign')
            sources=native_inputs.sources
        else:
            sources=admit_cold_build(pins[compiler],pins[cold_report])
    except ValueError as exc:
        raise ValueError('completed matching-source cold qualification required for native workspace pipeline: '+str(exc)) from exc
    captured={name:pins[ROOT/name] for name in INPUTS}
    development={}
    if native_inputs is not None:
        development={name:pins[ROOT/name] if ROOT/name in pins else (ROOT/name).read_bytes()
                     for name in NATIVE_CUSTODY_INPUTS}
        pins.update({ROOT/name:raw for name,raw in development.items()})
        custody=native_inputs.capture_custody({**captured,**development},root=ROOT)
    else:
        custody=capture_component_custody(pins[compiler],pins[cold_report],sources,captured,root=ROOT)
    output.mkdir(mode=0o700)
    # All native calls consume this frozen compiler, so temporary replacement
    # of the selected original cannot change the bytes that those calls load.
    pinned_compiler=output/'captured-compiler.image.bin'
    pinned_compiler.write_bytes(pins[compiler]);pinned_compiler.chmod(0o400)
    images={};manifest_inputs={}
    for name,candidate in [('workspace','core-workspace-json'),('admission','core-admission'),('frontend','core-frontend')]:
        manifest=build_candidate(output/name,pinned_compiler,cold_report,candidate=candidate)
        manifest_inputs[manifest]=manifest.read_bytes()
        metadata=json.loads(manifest_inputs[manifest]);path=manifest.parent/metadata['image_path'];raw=path.read_bytes()
        if sha256(raw).hexdigest()!=metadata['image_sha256']:
            raise ValueError('native workspace pipeline component image changed')
        images[name]=(path,raw)
    with release_compiler_calls(pins[cold_report]):
        packer,compile_receipt=compile_stage(output,'pipeline-packer',pinned_compiler,pins[ROOT/SOURCES[3]])
    images['packer']=(packer,packer.read_bytes());images['compiler']=(pinned_compiler,pins[compiler])
    parts=[images[name][1] for name in ('workspace','admission','frontend','compiler')]
    if any(not 0<len(raw)<=1<<20 for raw in parts):raise ValueError('component exceeds unchanged 1-MiB image profile')
    frame=struct.pack('<6Q',MAGIC,*(len(raw) for raw in parts),1)+b''.join(parts)
    if len(frame)>BUNDLE_LIMIT:raise ValueError('native application bundle exceeds explicit packer profile')
    native=NativeHiaJsonImage(images['packer'][1],sha256(images['packer'][1]).hexdigest())
    source=ctypes.create_string_buffer(frame,len(frame));arena=ctypes.create_string_buffer(BUNDLE_LIMIT)
    scratch=ctypes.create_string_buffer(1);size=native._entry(source,len(frame),arena,BUNDLE_LIMIT,scratch,0)
    if not 0<size<=BUNDLE_LIMIT:raise ValueError('native workspace pipeline packer refused frame')
    raw=ctypes.string_at(arena,size);inspection=inspect_executable(raw)
    if (any(path.read_bytes()!=before for path,before in pins.items()) or current_sources()!=sources
            or any(path.read_bytes()!=before for path,before in manifest_inputs.items())
            or any(path.read_bytes()!=before for path,before in images.values())):
        raise ValueError('native workspace pipeline build custody changed')
    verify_component_custody(custody,pins[compiler],pins[cold_report],sources,{**captured,**development},root=ROOT)
    if native_inputs is not None:native_inputs.unchanged()
    executable=output/'hia-workspace-compile'
    with executable.open('xb') as stream:stream.write(raw)
    executable.chmod(0o700)
    record={'schema':SCHEMA,'status':'NATIVE_WORKSPACE_PIPELINE_BUILT','profile':PROFILE,
        'source_manifest':sources,'source_sha256':{name:sha256(pins[ROOT/name]).hexdigest() for name in SOURCES},
        'component_inputs':{name:sha256(raw).hexdigest() for name,raw in captured.items()},
        'component_input_custody':custody,'compiler_sha256':sha256(pins[compiler]).hexdigest(),
        'executable_path':executable.name,'executable_sha256':sha256(raw).hexdigest(),'executable':inspection,
        'cold_report_sha256':sha256(pins[cold_report]).hexdigest(),
        'image_sha256':{name:sha256(data).hexdigest() for name,(_,data) in images.items()},
        'native_packer_compile_receipt':compile_receipt,'frame_sha256':sha256(frame).hexdigest(),
        'bundle_profile_bytes':BUNDLE_LIMIT,'compiler_and_qualification_child_caps_unchanged':True,
        'runtime_host_payload_decoder_materializer_renderer_or_semantic_checker_required':False,
        'host_authoring_build_filesystem_custody_and_installation':True,
        'Core_profile':'primitive v6-v9; one explicit version per workspace; unchanged compiler limits; ELF object only',
        'mandatory_complete_primitive_Core_admission':True,
        'whole_native_delivery_qualified':False,'production_activated':False}
    if native_inputs is not None:
        record.update(development_inputs={name:sha256(raw).hexdigest() for name,raw in development.items()},
            cold_generation_index_sha256=sha256(native_inputs.location_bytes).hexdigest(),
            cold_source_head=native_inputs.source_head)
    with (output/'build.json').open('x') as stream:json.dump(record,stream,indent=2,sort_keys=True);stream.write('\n')
    return executable


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('compiler','cold-report','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();print(build(args.output.resolve(),args.compiler.resolve(),args.cold_report.resolve()))


if __name__=='__main__':main()
