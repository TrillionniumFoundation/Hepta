"""Build an explicitly selected, source-bound native filesystem publisher.

Build/install/code custody are hosted; runtime policy, exact byte verification,
receipt and SHA are HIA behind a fixed Linux syscall adapter. Not default Agent
persistence, a transaction journal or native-only release. The explicitly
selected Agent byte layer adds file/directory fsync, not SQLite replacement.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json,struct
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_selfhost_contract import PROFILE
from tools.qualify_hia_selfhost import compile_stage,invoke
from tools.qualify_hia_selfhost_cli import inspect_executable
from tools.generate_hia_artifact_publication import MAGIC
from hepta.artifact_publication_native import NATIVE_PUBLICATION_OPERATIONS,NATIVE_PUBLICATION_SOURCES
OPERATIONS=list(NATIVE_PUBLICATION_OPERATIONS)
SOURCES=NATIVE_PUBLICATION_SOURCES


def build(output: Path, compiler: Path, cold_report: Path, *,
          source_builder_manifest=None, source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('native source-builder manifest and SHA256 must be selected together')
    paths = [compiler, cold_report, *(ROOT / name for name in SOURCES)]
    pins = {path: path.read_bytes() for path in paths}
    try:
        sources = admit_cold_build(pins[compiler], pins[cold_report])
    except ValueError as exc:
        raise ValueError('completed matching-source cold qualification required for native publication') from exc
    if any(name not in sources or sha256(pins[ROOT / name]).hexdigest() != sources[name] for name in SOURCES):
        raise ValueError('native publication input differs from admitted cold source')
    native = None
    if source_builder_manifest is not None:
        from tools.hia_publication_native_build import PublisherBuild
        native = PublisherBuild(source_builder_manifest, source_builder_manifest_sha256,
                                pins[compiler], pins[cold_report], sources)
    output.mkdir(mode=0o700)
    try:
        return _build(output, compiler, cold_report, pins, sources, native)
    except BaseException as error:
        if native is not None:
            native.failure(output, error)
        raise


def _build(output, compiler, cold_report, pins, sources, native):
    images, receipts = {}, {}
    if native is None:
        for label, name in zip(('policy', 'packer', 'sha256'), SOURCES[:3], strict=True):
            image, receipts[label] = compile_stage(output, label, compiler, pins[ROOT / name])
            images[label] = (image, image.read_bytes())
        policy, sha = images['policy'][1], images['sha256'][1]
        frame = struct.pack('<3Q', MAGIC, len(policy), len(sha)) + policy + sha
        result, packed = invoke(output, 'publication-pack', images['packer'][0], frame)
        count = result.get('core_u32')
        if result.get('status') != 'returned' or type(count) is not int or not 0 < count <= len(packed):
            raise ValueError('native publication packer refused component images')
        executable = packed[:count]
    else:
        bodies, receipts, result, frame, executable = native.construct(
            output, tuple(pins[ROOT / name] for name in SOURCES[:3]))
        images = {name: (output / (name + '.image.bin'), raw) for name, raw in bodies.items()}
    inspection = inspect_executable(executable)

    def recheck():
        if (any(path.read_bytes() != raw for path, raw in pins.items()) or current_sources() != sources
                or (native is None and any(path.read_bytes() != raw for path, raw in images.values()))):
            raise ValueError('native publication build custody changed')

    recheck()
    path = output / 'hia-artifact'
    report={'schema':'hepta.hia.artifact-publication-build.v1','status':'NATIVE_ARTIFACT_PUBLICATION_BUILT',
        'profile':PROFILE,'source_manifest':sources,'source_sha256':{name:sha256(pins[ROOT/name]).hexdigest() for name in SOURCES},
        'compiler_sha256':sha256(pins[compiler]).hexdigest(),'cold_report_sha256':sha256(pins[cold_report]).hexdigest(),
        'executable_path':path.name,'executable_sha256':sha256(executable).hexdigest(),'executable':inspection,
        'image_sha256':{label:sha256(raw).hexdigest() for label,(_,raw) in images.items()},
        'compile_receipts':receipts,'native_packer_receipt':result,'frame_sha256':sha256(frame).hexdigest(),
        'operations':OPERATIONS,'artifact_payload_fixed_size_limit':None,
        'Agent_artifact_file_limit_bytes':64<<20,'Agent_artifact_empty_supported':True,
        'Agent_artifact_put_file_and_directory_fsync':True,'SQLite_journal_replaced':False,
        'runtime_Python_or_libc_or_child_required':False,'host_build_and_code_custody':True,
        'point_in_time_consistency_only':True,'generic_publication_directory_fsync':False,'crash_recovery_provided':False,
        'full_Agent_persistence_replaced':False,'default_changed':False,'whole_native_delivery_qualified':False}
    if native is None:
        with path.open('xb') as stream:
            stream.write(executable)
        path.chmod(0o700)
        with (output / 'build.json').open('x') as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write('\n')
    else:
        report.update(source_builder_manifest_sha256=result['source_builder_manifest_sha256'],
                      source_builder_image_sha256=result['source_builder_image_sha256'],
                      python_compiler_children_started=0, host_pack_child_retained=False)
        native.publish(path, executable, report, recheck)
    return path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('compiler','cold-report','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('native source-builder manifest and SHA256 must be selected together')
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))

if __name__=='__main__':main()
