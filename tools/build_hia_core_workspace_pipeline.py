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

from tools.build_hia_json_preflight import (admit_cold_build, current_sources,
                                           build as build_candidate)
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


def build(output,compiler,cold_report):
    paths=[compiler,cold_report,*(ROOT/name for name in SOURCES)]
    pins={p:p.read_bytes() for p in paths}
    # The common gate selects the actual release source domain and retains all
    # native-v2 phase, generation, identity and unchanged deadline checks.
    # A native source tree must never be admitted through legacy v1 checks.
    try:
        sources=admit_cold_build(pins[compiler],pins[cold_report])
    except ValueError as error:
        raise ValueError('completed matching-source cold qualification required for native workspace pipeline: '
                         + str(error)) from error
    if any(sources.get(name)!=sha256(pins[ROOT/name]).hexdigest() for name in SOURCES):
        raise ValueError('completed matching-source cold qualification required for native workspace pipeline: '
                         'native workspace pipeline source differs from admitted cold source')
    output.mkdir(mode=0o700)
    images={};manifest_inputs={}
    for name,candidate in [('workspace','core-workspace-json'),('admission','core-admission'),('frontend','core-frontend')]:
        manifest=build_candidate(output/name,compiler,cold_report,candidate=candidate)
        manifest_inputs[manifest]=manifest.read_bytes()
        metadata=json.loads(manifest_inputs[manifest]);path=manifest.parent/metadata['image_path'];raw=path.read_bytes()
        if sha256(raw).hexdigest()!=metadata['image_sha256']:
            raise ValueError('native workspace pipeline component image changed')
        images[name]=(path,raw)
    with release_compiler_calls(pins[cold_report]):
        packer,compile_receipt=compile_stage(output,'pipeline-packer',compiler,pins[ROOT/SOURCES[3]])
    images['packer']=(packer,packer.read_bytes());images['compiler']=(compiler,pins[compiler])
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
    executable=output/'hia-workspace-compile'
    with executable.open('xb') as stream:stream.write(raw)
    executable.chmod(0o700)
    record={'schema':SCHEMA,'status':'NATIVE_WORKSPACE_PIPELINE_BUILT','profile':PROFILE,
        'source_manifest':sources,'source_sha256':{name:sha256(pins[ROOT/name]).hexdigest() for name in SOURCES},
        'executable_path':executable.name,'executable_sha256':sha256(raw).hexdigest(),'executable':inspection,
        'cold_report_sha256':sha256(pins[cold_report]).hexdigest(),
        'image_sha256':{name:sha256(data).hexdigest() for name,(_,data) in images.items()},
        'native_packer_compile_receipt':compile_receipt,'frame_sha256':sha256(frame).hexdigest(),
        'bundle_profile_bytes':BUNDLE_LIMIT,'compiler_and_qualification_child_caps_unchanged':True,
        'runtime_host_payload_decoder_materializer_renderer_or_semantic_checker_required':False,
        'host_authoring_build_filesystem_custody_and_installation':True,
        'Core_profile':'primitive v6-v8; one explicit version per workspace; unchanged compiler limits; ELF object only',
        'mandatory_complete_primitive_Core_admission':True,
        'whole_native_delivery_qualified':False,'production_activated':False}
    with (output/'build.json').open('x') as stream:json.dump(record,stream,indent=2,sort_keys=True);stream.write('\n')
    return executable


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('compiler','cold-report','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();print(build(args.output.resolve(),args.compiler.resolve(),args.cold_report.resolve()))


if __name__=='__main__':main()
