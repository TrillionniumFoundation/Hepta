"""Build an operator-selected HIA Agent scalar identity guard from matching cold B3."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))


def build(output: Path, compiler: Path, cold_report: Path, *, source_builder_manifest=None,
          source_builder_manifest_sha256=None) -> Path:
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('source builder manifest and SHA256 must be selected together')
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    from tools.qualify_hia_selfhost import compile_stage
    cold=cold_report.read_bytes();compiler_bytes=compiler.read_bytes();compiler_sha=sha256(compiler_bytes).hexdigest()
    admitted_sources=admit_cold_build(compiler_bytes,cold)
    source_name='examples/hia_bootstrap/agent_identity.hepta'
    source_path=ROOT/source_name;source=source_path.read_bytes()
    if sha256(source).hexdigest()!=admitted_sources.get(source_name):
        raise ValueError('Agent identity source differs from the admitted cold qualification')

    def build_record(manifest, receipt):
        return {'schema':'hepta.hia.agent-identity-build.v1',
            'status':'NATIVE_CANDIDATE_BUILT','manifest':manifest,'source_manifest':admitted_sources,
            'cold_report_sha256':sha256(cold).hexdigest(),
            'native_compile_receipt':receipt,'production_activated':False,'agent_scalar_identity_application_built':True,
            'whole_agent_protocol_and_persistence_replaced':False,'all_input_equivalence_proved':False,
            'whole_stack_rewritten_in_hia':False}

    if source_builder_manifest is not None:
        from tools.hia_worker_native_build import build_worker
        return build_worker('agent_identity', output, compiler, cold_report,
                            compiler_bytes, cold, admitted_sources, {source_name: source},
                            build_record, source_builder_manifest, source_builder_manifest_sha256)
    output.mkdir(mode=0o700)
    image,receipt=compile_stage(output,'agent-identity',compiler,source)
    if (source_path.read_bytes()!=source or compiler.read_bytes()!=compiler_bytes or cold_report.read_bytes()!=cold
            or current_sources()!=admitted_sources):
        raise ValueError('HIA Agent identity build inputs changed')
    manifest={'schema':'hepta.hia.agent-identity-native.v1','source_sha256':sha256(source).hexdigest(),
        'image_path':image.name,'image_sha256':sha256(image.read_bytes()).hexdigest(),'compiler_sha256':compiler_sha}
    path=output/'manifest.json';path.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    (output/'build.json').write_text(json.dumps(build_record(manifest, receipt),indent=2,sort_keys=True)+'\n')
    return path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler',required=True,type=Path);parser.add_argument('--cold-report',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('source builder manifest and SHA256 must be selected together')
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__=='__main__':main()
