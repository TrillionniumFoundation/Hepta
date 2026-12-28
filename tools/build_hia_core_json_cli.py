"""Build an explicitly selected, syscall-only JSON Core compiler filter.

The trusted build driver binds a completed cold compiler and frontend bytes.
ELF layout/call relocation/image packing are done by the compiled HIA packer.
The delivered executable parses/verifies/compiles stdin without Python or ld.
This does not activate or replace the full production command surface.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.generate_hia_core_json_cli import MAGIC, LIMIT
from tools.build_hia_json_preflight import (admit_cold_build, current_sources,
                                           build as build_frontend)
from tools.qualify_hia_selfhost import compile_stage, invoke
from tools.qualify_hia_selfhost_cli import inspect_executable

SOURCE = ROOT/'examples/hia_bootstrap/core_json_cli_packer.hepta'


def build_record(output_profile, inspection, compiler_raw, frontend_raw, frontend_source, packer_source,
                 packer_raw, cold_raw, frame, compile_receipt, result):
    return {'schema':'hepta.hia.core-json-cli-build.v1', 'status':'NATIVE_JSON_CLI_BUILT',
        'output_profile':output_profile, 'executable':inspection,
        'compiler_sha256':sha256(compiler_raw).hexdigest(),
        'frontend_sha256':sha256(frontend_raw).hexdigest(),
        'frontend_source_sha256':sha256(frontend_source).hexdigest(),
        'packer_source_sha256':sha256(packer_source).hexdigest(),
        'packer_sha256':sha256(packer_raw).hexdigest(),
        'cold_report_sha256':sha256(cold_raw).hexdigest(),
        'frame_sha256':sha256(frame).hexdigest(),
        'native_compile_receipt':compile_receipt, 'native_pack_receipt':result,
        'runtime_Python_or_host_payload_parser_required':False,
        'host_filesystem_build_and_evidence_driver':True,
        'production_activated':False, 'whole_production_cli_replaced':False,
        'whole_stack_rewritten_in_hia':False}


def build(output: Path, compiler: Path, cold_report: Path, *, output_profile='flat',
          keyword_qualification: Path | None = None, source_builder_manifest=None,
          source_builder_manifest_sha256=None) -> Path:
    if type(output_profile) is not str or output_profile not in ('flat','elf','exec'):
        raise ValueError('unknown native JSON CLI output profile')
    if keyword_qualification is not None and output_profile != 'elf':
        raise ValueError('keyword compiler selection requires the explicit elf output profile')
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('native source-builder manifest and SHA256 must be selected together')
    if source_builder_manifest is not None and keyword_qualification is not None:
        raise ValueError('keyword compiler and source-builder selections are mutually exclusive')
    compiler_raw, cold_raw, packer_source = compiler.read_bytes(), cold_report.read_bytes(), SOURCE.read_bytes()
    frontend_source = (ROOT/'examples/hia_bootstrap/core_json_frontend.hepta').read_bytes()
    keyword = None
    if keyword_qualification is None:
        admitted_sources = admit_cold_build(compiler_raw, cold_raw)
    else:
        from tools.hia_keyword_compiler_admission import KeywordCompilerAdmission
        keyword = KeywordCompilerAdmission(compiler, cold_report, keyword_qualification)
        admitted_sources = keyword.sources
    if (admitted_sources.get(SOURCE.relative_to(ROOT).as_posix()) != sha256(packer_source).hexdigest()
            or admitted_sources.get('examples/hia_bootstrap/core_json_frontend.hepta') != sha256(frontend_source).hexdigest()):
        raise ValueError('native JSON CLI source differs from admitted cold source')
    if source_builder_manifest is not None:
        from tools.hia_core_json_native_build import CoreJsonBuild
        native = CoreJsonBuild(output_profile, source_builder_manifest, source_builder_manifest_sha256,
                               compiler_raw, cold_raw, admitted_sources)
        return native.build(output, compiler, cold_report, packer_source, frontend_source,
                            build_frontend, build_record)
    output.mkdir(mode=0o700)
    frontend_options = {} if keyword is None else {'keyword_qualification': keyword_qualification}
    frontend_manifest = build_frontend(output/'frontend', compiler, cold_report,
                                       candidate='core-frontend', **frontend_options)
    frontend_manifest_raw = frontend_manifest.read_bytes()
    metadata = json.loads(frontend_manifest_raw)
    frontend = frontend_manifest.parent/metadata['image_path']
    frontend_raw = frontend.read_bytes()
    packer, compile_receipt = compile_stage(output, 'native-packer', compiler, packer_source)
    packer_raw = packer.read_bytes()
    frame = struct.pack('<4Q', MAGIC, len(frontend_raw), len(compiler_raw),
                        ('flat','elf','exec').index(output_profile))
    frame += frontend_raw + compiler_raw
    if len(frame) > LIMIT:
        raise ValueError('qualified images exceed unchanged packer source capacity')
    result, packed = invoke(output, 'native-pack', packer, frame)
    if (result.get('status') != 'returned'
            or type(result.get('abi_status')) is not int or result['abi_status'] != 0
            or type(result.get('core_u32')) is not int
            or not 0 < result['core_u32'] <= LIMIT
            or result['core_u32'] != len(packed[:result['core_u32']])
            or result.get('image_sha256') != sha256(packer_raw).hexdigest()
            or result.get('source_sha256') != sha256(frame).hexdigest()
            or result.get('source_unchanged') is not True):
        raise ValueError('native HIA packer rejected image frame')
    executable_bytes = packed[:result['core_u32']]
    inspection = inspect_executable(executable_bytes)
    if keyword is not None:
        # The native packer owns emission. This independently checks the complete
        # delivered composition, including the selected initialized compiler.
        from tools.generate_hia_core_json_cli import template
        prefix, holes = template()
        expected = bytearray(prefix)
        struct.pack_into('<Q', expected, 96, len(executable_bytes))
        struct.pack_into('<Q', expected, 104, len(executable_bytes))
        struct.pack_into('<I', expected, holes['profile'], 1)
        struct.pack_into('<i', expected, holes['frontend'], len(prefix) - holes['frontend'] - 4)
        struct.pack_into('<i', expected, holes['compiler'],
                         len(prefix) + len(frontend_raw) - holes['compiler'] - 4)
        if executable_bytes != bytes(expected) + frontend_raw + compiler_raw:
            raise ValueError('native JSON CLI output differs from complete keyword composition')
        if metadata.get('compiler_sha256') != sha256(compiler_raw).hexdigest():
            raise ValueError('native JSON frontend used a different compiler family')
        keyword.check()
    if (compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw
            or SOURCE.read_bytes() != packer_source or frontend.read_bytes() != frontend_raw
            or packer.read_bytes() != packer_raw or frontend_manifest.read_bytes() != frontend_manifest_raw
            or (ROOT/'examples/hia_bootstrap/core_json_frontend.hepta').read_bytes() != frontend_source
            or sha256(frontend_raw).hexdigest() != metadata['image_sha256']
            or current_sources() != admitted_sources):
        raise ValueError('native JSON CLI build inputs changed')
    executable = output/'hia-core-json'
    executable.write_bytes(executable_bytes)
    executable.chmod(0o700)
    report = build_record(output_profile, inspection, compiler_raw, frontend_raw, frontend_source,
                          packer_source, packer_raw, cold_raw, frame, compile_receipt, result)
    if keyword is not None:
        from tools.hia_keyword_compiler_admission import FAMILY
        report.update(compiler_family=FAMILY, keyword_bundle=keyword.provenance())
    (output/'build.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    if output_profile == 'elf':
        from hepta.hia_program_selfhost import SOURCE_FILES, KEYWORD_SOURCE_FILES, manifest_value
        source_files = SOURCE_FILES if keyword is None else KEYWORD_SOURCE_FILES
        selection_options = {} if keyword is None else {'keyword_bundle': keyword.provenance()}
        selection = manifest_value(executable,
            compiler_sha256=report['compiler_sha256'], frontend_sha256=report['frontend_sha256'],
            packer_sha256=report['packer_sha256'], cold_report_sha256=report['cold_report_sha256'],
            source_sha256={name: admitted_sources[name] for name in source_files},
            **selection_options)
        if (executable.read_bytes() != executable_bytes
                or current_sources() != admitted_sources):
            raise ValueError('native JSON compiler selection changed before publication')
        if keyword is not None:
            keyword.check()
        with (output/'compiler-manifest.json').open('x') as stream:
            stream.write(json.dumps(selection, indent=2, sort_keys=True)+'\n')
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--cold-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--keyword-qualification', type=Path,
                        help='explicit completed matching-source keyword bundle qualification')
    parser.add_argument('--output-profile', choices=('flat','elf','exec'), default='flat')
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error('native source-builder manifest and SHA256 must be selected together')
    if args.source_builder_manifest is not None and args.keyword_qualification is not None:
        parser.error('keyword compiler and source-builder selections are mutually exclusive')
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                output_profile=args.output_profile, source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256,
                keyword_qualification=args.keyword_qualification.resolve() if args.keyword_qualification else None))


if __name__ == '__main__':
    main()
