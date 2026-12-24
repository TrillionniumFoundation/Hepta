#!/usr/bin/env python3
"""Retain both catalog-dependent authored sources after the original CI loop.

The journal and slot-status result are captured together as complete raw data.
This helper neither invokes an author nor imports any Hepta module. It observes
the support-declared Python inputs after generation; it is not an import trace,
a Core check, a native qualification, or permission to adopt either source.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

SCHEMA = 'hepta.hia.catalog-dependent-source-capture.v1'
SUPPORT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
CATALOG = 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
SOURCES = (
    'examples/hia_bootstrap/agent_journal.hepta',
    'examples/hia_bootstrap/slot_status_result.hepta',
)
AUTHORS = {
    SOURCES[0]: 'tools/generate_hia_agent_journal.py',
    SOURCES[1]: 'tools/generate_hia_slot_result.py',
}
OUTPUT_NAMES = {
    SOURCES[0]: 'agent_journal.hepta',
    SOURCES[1]: 'slot_status_result.hepta',
}
SUCCESS_NAME = 'CATALOG_DEPENDENT_GENERATION.json'
FAILURE_NAME = 'CATALOG_DEPENDENT_GENERATION_FAILURE.json'
SELF = 'tools/capture_hia_agent_journal_generation.py'
WORKFLOW = '.github/workflows/hia-core.yml'
PROFILE = 'selfhost-core-linux-x86_64-v95-core-json-v9-word-memory64-owned-buffer-exec'
SOURCE_LIMIT = 8 << 20
INPUT_TOTAL_LIMIT = 64 << 20
MEMBER_LIMIT = 1 << 20
RETAINED_TOTAL_LIMIT = 2 << 20
MEMBER_COUNT_LIMIT = 4096
REQUIRED_INPUTS = frozenset((
    CATALOG, *SOURCES, *AUTHORS.values(), SELF, WORKFLOW,
    'tools/hia_selfhost_contract.py',
    'tools/generate_hia_selfhost.py',
    'tools/generate_hia_worker_request.py',
    'tools/generate_hia_agent_data_json.py',
    'tools/generate_hia_agent_binary64.py',
    'tools/generate_hia_agent_binary64_format.py',
    'tools/generate_hia_json_canonical.py',
    'tools/generate_hia_json_decode.py',
    'tools/generate_hia_json_preflight.py',
    'tools/generate_hia_sha256.py',
    'hepta/hia_agent_assembly.py',
    'hepta/hia_program.py',
    'hepta/hia_program_tools.py',
    'hepta/hia_json_preflight.py',
    'hepta/hia_schema.py',
))
ASSEMBLY_SCHEMA = 'hepta.hia.assembly-core-source-capture.v1'
ASSEMBLY_SOURCES = ('examples/hia_bootstrap/assembly_core_frontend.hepta',)
ASSEMBLY_AUTHORS = {
    ASSEMBLY_SOURCES[0]: 'tools/generate_hia_assembly_core_frontend.py',
}
ASSEMBLY_OUTPUT_NAMES = {ASSEMBLY_SOURCES[0]: 'assembly_core_frontend.hepta'}
ASSEMBLY_SUCCESS_NAME = 'ASSEMBLY_CORE_GENERATION.json'
ASSEMBLY_FAILURE_NAME = 'ASSEMBLY_CORE_GENERATION_FAILURE.json'
ASSEMBLY_REQUIRED_INPUTS = frozenset((
    *ASSEMBLY_SOURCES, *ASSEMBLY_AUTHORS.values(), SELF, WORKFLOW,
    'tools/generate_hia_assembly_v2_frontend.py',
    'tools/generate_hia_json_preflight.py',
    'tools/generate_hia_selfhost.py',
    'hepta/hia_agent_assembly.py', 'hepta/hia_program.py',
))


STAMP_FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid',
                'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def unique(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'duplicate source metadata key: ' + key)
        value[key] = item
    return value


def reject_constant(value):
    raise ValueError('non-finite source metadata: ' + value)


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def relative_path(name):
    require(type(name) is str and name and '\\' not in name
            and '\x00' not in name and len(name.encode('utf-8')) <= 4096,
            'invalid source member')
    path = Path(name)
    require(path.parts and not path.is_absolute() and '..' not in path.parts
            and path.as_posix() == name, 'invalid source member')
    return path


def unaliased(path):
    require(not any(part.is_symlink() for part in (path, *path.parents)),
            'source or evidence path traverses a symlink')


def stamp(info):
    return tuple(getattr(info, name) for name in STAMP_FIELDS)


def stamp_document(value):
    return {name: str(item) for name, item in zip(STAMP_FIELDS, value, strict=True)}


def capture_regular(path, limit, expected=None):
    unaliased(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 <= before.st_size <= limit, 'regular source exceeds custody or byte bound')
    initial = stamp(before)
    require(expected is None or initial == expected,
            'source changed after complete group admission')
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(stamp(os.fstat(descriptor)) == initial, 'source changed before complete read')
        remaining, pieces = before.st_size + 1, []
        while remaining:
            piece = os.read(descriptor, min(remaining, 1 << 20))
            if not piece:
                break
            pieces.append(piece)
            remaining -= len(piece)
        raw = b''.join(pieces)
        unaliased(path)
        require(len(raw) == before.st_size
                and stamp(os.fstat(descriptor)) == initial
                and stamp(path.lstat()) == initial,
                'source changed during complete read')
        return raw, initial
    finally:
        os.close(descriptor)


def write_new(path, raw):
    require(type(raw) is bytes and 0 < len(raw) <= MEMBER_LIMIT,
            'complete evidence member exceeds its bound')
    unaliased(path)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        view = memoryview(raw)
        while view:
            written = os.write(descriptor, view)
            require(written > 0, 'evidence write made no progress')
            view = view[written:]
        os.fsync(descriptor)
        os.fchmod(descriptor, 0o400)
        os.fsync(descriptor)
        written_stamp = stamp(os.fstat(descriptor))
    finally:
        os.close(descriptor)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    observed, identity = capture_regular(path, MEMBER_LIMIT, written_stamp)
    require(observed == raw and stat.S_IMODE(int(identity[2])) == 0o400,
            'complete retained evidence differs')
    return identity


def source_domain(support_raw):
    support = json.loads(support_raw, object_pairs_hook=unique, parse_constant=reject_constant)
    require(type(support) is dict
            and support.get('schema') == 'hepta.hia.selfhost-core-support.v1'
            and support.get('profile') == PROFILE,
            'original support schema or profile differs')
    identity = support.get('source_identity')
    require(type(identity) is dict and type(identity.get('files')) is dict,
            'original support source inventory is absent')
    files = identity['files']
    require(0 < len(files) <= MEMBER_COUNT_LIMIT and REQUIRED_INPUTS <= set(files),
            'original support omits a required journal source or exceeds its member bound')
    for name, digest in files.items():
        relative_path(name)
        require(type(digest) is str and re.fullmatch(r'[0-9a-f]{64}', digest),
                'original support source digest differs')
    inputs = tuple(sorted({name for name in files if name.endswith('.py')
                           and name.startswith(('hepta/', 'tools/'))} | {CATALOG, WORKFLOW}))
    require(REQUIRED_INPUTS - set(SOURCES) <= set(inputs),
            'required catalog-dependent input is outside the declared Python/catalog/workflow domain')
    return files, inputs


def observed_context(environment):
    names = ('GITHUB_REPOSITORY', 'GITHUB_SHA', 'GITHUB_WORKFLOW', 'GITHUB_JOB',
             'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_REF')
    result = {}
    for name in names:
        value = environment.get(name)
        if value is not None:
            require(type(value) is str and len(value.encode('utf-8')) <= 4096,
                    'CI observation field exceeds its bound')
            result[name] = value
    return result


def recheck_inputs(root, observations):
    for name, original in observations.items():
        raw, identity = capture_regular(root / name, original['limit'], original['stamp'])
        require(pin(raw) == original['pin'] and identity == original['stamp'],
                'original input changed after journal capture: ' + name)


def recheck_retained(output, retained, identities):
    for name, expected in retained.items():
        raw, identity = capture_regular(output / name, MEMBER_LIMIT, identities[name])
        require(raw == expected and stat.S_IMODE(int(identity[2])) == 0o400,
                'complete original evidence changed before readiness')


def capture(root, output, context):
    require(type(context) is dict and set(context) <= {
        'GITHUB_REPOSITORY', 'GITHUB_SHA', 'GITHUB_WORKFLOW', 'GITHUB_JOB',
        'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_REF'},
        'unknown CI observation field')
    context = observed_context(context)
    root = Path(os.path.abspath(root))
    output = Path(os.path.abspath(output))
    unaliased(root)
    unaliased(output)
    require(root.is_dir() and not output.is_relative_to(root),
            'journal evidence must be outside the original source tree')
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    report = {
        'schema': SCHEMA, 'status': 'STARTED', 'ci_environment_observation': context,
        'scope': {
            'diagnostic_only': True, 'qualification_granted': False,
            'author_invoked_by_capture': False, 'compiler_invoked_by_capture': False,
            'project_imported_by_capture': False, 'assembly_parsed_by_capture': False,
            'input_observation_is_after_original_author_loop': True,
            'runtime_import_trace_claimed': False, 'original_source_rewritten': False,
            'six_schema_capture_changed': False,
            'original_ci_log_required_for_author_invocation': True,
        },
    }
    observations, retained, retained_identities = {}, {}, {}
    try:
        support_raw, support_stamp = capture_regular(root / SUPPORT, MEMBER_LIMIT)
        require(support_raw, 'empty original support')
        files, inputs = source_domain(support_raw)
        # Admit the complete input group by declared physical sizes before
        # reading any of its Python/catalog/workflow bodies.
        total, admitted = len(support_raw), {}
        for name in inputs:
            path = root / name
            unaliased(path)
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and 0 <= info.st_size <= SOURCE_LIMIT,
                    'original journal input exceeds custody or individual bound')
            total += info.st_size
            admitted[name] = stamp(info)
        generated_admitted = {}
        for name in SOURCES:
            path = root / name
            unaliased(path)
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and 0 < info.st_size <= MEMBER_LIMIT,
                    'complete catalog-dependent original exceeds its source bound')
            generated_admitted[name] = stamp(info)
            total += info.st_size
        require(total <= INPUT_TOTAL_LIMIT,
                'complete catalog-dependent input observation exceeds its bound')
        observations[SUPPORT] = {
            'pin': pin(support_raw), 'stamp': support_stamp, 'limit': MEMBER_LIMIT}
        input_pins = {}
        for name in inputs:
            raw, identity = capture_regular(root / name, SOURCE_LIMIT, admitted[name])
            require(hashlib.sha256(raw).hexdigest() == files[name],
                    'original support-bound input differs: ' + name)
            observations[name] = {'pin': pin(raw), 'stamp': identity, 'limit': SOURCE_LIMIT}
            input_pins[name] = {**pin(raw), 'stamp': stamp_document(identity)}
        generated_raw, generated_sources, generated_pins = {}, {}, {}
        for name in SOURCES:
            raw, identity = capture_regular(root / name, MEMBER_LIMIT, generated_admitted[name])
            require(raw, 'empty catalog-dependent authored source')
            raw_pin = pin(raw)
            observations[name] = {'pin': raw_pin, 'stamp': identity, 'limit': MEMBER_LIMIT}
            generated_raw[OUTPUT_NAMES[name]] = raw
            generated_sources[name] = {
                'retained_path': OUTPUT_NAMES[name], 'author_path': AUTHORS[name],
                **raw_pin, 'stamp': stamp_document(identity),
                'declared_tracked_sha256': files[name],
                'same_as_declared_tracked_source': raw_pin['sha256'] == files[name],
            }
            generated_pins[OUTPUT_NAMES[name]] = {
                'source_path': name, 'author_path': AUTHORS[name], **raw_pin}
        manifest = {
            'schema': 'hepta.hia.catalog-dependent-post-generation-inputs.v1',
            'support': pin(support_raw), 'support_declared_member_count': len(files),
            'observation_domain': 'all support-declared hepta/tools Python plus catalog and workflow',
            'observed_input_count': len(input_pins), 'files': input_pins,
            'catalog': input_pins[CATALOG],
            'authors': {name: input_pins[name] for name in AUTHORS.values()},
            'generated_sources': generated_sources,
            'ci_environment_observation': context,
            'runtime_import_trace_claimed': False,
        }
        manifest_raw = encoded(manifest)
        report.update(
            input_manifest={'path': 'INPUT_SOURCE_MANIFEST.json', **pin(manifest_raw)},
            generated=generated_pins, required_original_count=len(SOURCES),
            catalog=observations[CATALOG]['pin'],
            authors={name: observations[name]['pin'] for name in AUTHORS.values()},
            support=pin(support_raw),
            source_declared_sha256={name: files[name] for name in SOURCES},
            same_as_declared_tracked_sources={
                name: generated_sources[name]['same_as_declared_tracked_source'] for name in SOURCES},
            original_support_inputs_rechecked=True, complete_originals_rechecked=True,
            status='CAPTURED_COMPLETE_ORIGINALS')
        report_raw = encoded(report)
        group = {**generated_raw, 'INPUT_SOURCE_MANIFEST.json': manifest_raw,
                 SUCCESS_NAME: report_raw}
        require(all(0 < len(raw) <= MEMBER_LIMIT for raw in group.values())
                and sum(map(len, group.values())) <= RETAINED_TOTAL_LIMIT,
                'complete catalog-dependent evidence group exceeds its existing retention bounds')
        recheck_inputs(root, observations)
        for name in (*OUTPUT_NAMES.values(), 'INPUT_SOURCE_MANIFEST.json'):
            retained_identities[name] = write_new(output / name, group[name])
            retained[name] = group[name]
        recheck_inputs(root, observations)
        recheck_retained(output, retained, retained_identities)
        retained_identities[SUCCESS_NAME] = write_new(output / SUCCESS_NAME, report_raw)
        retained[SUCCESS_NAME] = report_raw
        recheck_retained(output, retained, retained_identities)
        recheck_inputs(root, observations)
        return report
    except BaseException as error:
        failure = {
            'schema': SCHEMA, 'status': 'FAILED', 'diagnostic_only': True,
            'qualification_granted': False, 'diagnostic_ready': False,
            'error': {'type': type(error).__name__, 'message': str(error)},
            'retained': {name: pin(raw) for name, raw in retained.items()},
            'ci_environment_observation': context,
        }
        failure_raw = encoded(failure)
        if len(failure_raw) <= MEMBER_LIMIT:
            write_new(output / FAILURE_NAME, failure_raw)
        raise


def capture_assembly_core(root, output, context):
    require(type(context) is dict and set(context) <= {
        'GITHUB_REPOSITORY', 'GITHUB_SHA', 'GITHUB_WORKFLOW', 'GITHUB_JOB',
        'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_REF'},
        'unknown CI observation field')
    context = observed_context(context)
    root = Path(os.path.abspath(root))
    output = Path(os.path.abspath(output))
    unaliased(root)
    unaliased(output)
    require(root.is_dir() and not output.is_relative_to(root),
            'assembly Core evidence must be outside the original source tree')
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    report = {
        'schema': ASSEMBLY_SCHEMA, 'status': 'STARTED', 'ci_environment_observation': context,
        'scope': {
            'diagnostic_only': True, 'qualification_granted': False,
            'author_invoked_by_capture': False, 'compiler_invoked_by_capture': False,
            'project_imported_by_capture': False, 'assembly_parsed_by_capture': False,
            'input_observation_is_after_original_author_loop': True,
            'runtime_import_trace_claimed': False, 'original_source_rewritten': False,
            'six_schema_capture_changed': False,
            'catalog_capture_changed': False, 'sourcekit_capture_changed': False,
            'original_ci_log_required_for_author_invocation': True,
        },
    }
    observations, retained, retained_identities = {}, {}, {}
    try:
        support_raw, support_stamp = capture_regular(root / SUPPORT, MEMBER_LIMIT)
        require(support_raw, 'empty original support')
        files, inputs = source_domain(support_raw)
        require(ASSEMBLY_REQUIRED_INPUTS <= set(files)
                and ASSEMBLY_REQUIRED_INPUTS - set(ASSEMBLY_SOURCES) <= set(inputs),
                'original support omits a required assembly Core author input')
        # Admit the complete input group by declared physical sizes before
        # reading any of its Python/catalog/workflow bodies.
        total, admitted = len(support_raw), {}
        for name in inputs:
            path = root / name
            unaliased(path)
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and 0 <= info.st_size <= SOURCE_LIMIT,
                    'original assembly Core input exceeds custody or individual bound')
            total += info.st_size
            admitted[name] = stamp(info)
        generated_admitted = {}
        for name in ASSEMBLY_SOURCES:
            path = root / name
            unaliased(path)
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and 0 < info.st_size <= MEMBER_LIMIT,
                    'complete assembly Core original exceeds its source bound')
            generated_admitted[name] = stamp(info)
            total += info.st_size
        require(total <= INPUT_TOTAL_LIMIT,
                'complete assembly Core input observation exceeds its bound')
        observations[SUPPORT] = {
            'pin': pin(support_raw), 'stamp': support_stamp, 'limit': MEMBER_LIMIT}
        input_pins = {}
        for name in inputs:
            raw, identity = capture_regular(root / name, SOURCE_LIMIT, admitted[name])
            require(hashlib.sha256(raw).hexdigest() == files[name],
                    'original support-bound input differs: ' + name)
            observations[name] = {'pin': pin(raw), 'stamp': identity, 'limit': SOURCE_LIMIT}
            input_pins[name] = {**pin(raw), 'stamp': stamp_document(identity)}
        generated_raw, generated_sources, generated_pins = {}, {}, {}
        for name in ASSEMBLY_SOURCES:
            raw, identity = capture_regular(root / name, MEMBER_LIMIT, generated_admitted[name])
            require(raw, 'empty assembly Core authored source')
            raw_pin = pin(raw)
            observations[name] = {'pin': raw_pin, 'stamp': identity, 'limit': MEMBER_LIMIT}
            generated_raw[ASSEMBLY_OUTPUT_NAMES[name]] = raw
            generated_sources[name] = {
                'retained_path': ASSEMBLY_OUTPUT_NAMES[name], 'author_path': ASSEMBLY_AUTHORS[name],
                **raw_pin, 'stamp': stamp_document(identity),
                'declared_tracked_sha256': files[name],
                'same_as_declared_tracked_source': raw_pin['sha256'] == files[name],
            }
            generated_pins[ASSEMBLY_OUTPUT_NAMES[name]] = {
                'source_path': name, 'author_path': ASSEMBLY_AUTHORS[name], **raw_pin}
        manifest = {
            'schema': 'hepta.hia.assembly-core-post-generation-inputs.v1',
            'support': pin(support_raw), 'support_declared_member_count': len(files),
            'observation_domain': 'all support-declared hepta/tools Python plus catalog and workflow',
            'observed_input_count': len(input_pins), 'files': input_pins,
            'catalog': input_pins[CATALOG],
            'authors': {name: input_pins[name] for name in ASSEMBLY_AUTHORS.values()},
            'generated_sources': generated_sources,
            'ci_environment_observation': context,
            'runtime_import_trace_claimed': False,
        }
        manifest_raw = encoded(manifest)
        report.update(
            input_manifest={'path': 'INPUT_SOURCE_MANIFEST.json', **pin(manifest_raw)},
            generated=generated_pins, required_original_count=len(ASSEMBLY_SOURCES),
            catalog=observations[CATALOG]['pin'],
            authors={name: observations[name]['pin'] for name in ASSEMBLY_AUTHORS.values()},
            support=pin(support_raw),
            source_declared_sha256={name: files[name] for name in ASSEMBLY_SOURCES},
            same_as_declared_tracked_sources={
                name: generated_sources[name]['same_as_declared_tracked_source'] for name in ASSEMBLY_SOURCES},
            original_support_inputs_rechecked=True, complete_originals_rechecked=True,
            status='CAPTURED_COMPLETE_ORIGINALS')
        report_raw = encoded(report)
        group = {**generated_raw, 'INPUT_SOURCE_MANIFEST.json': manifest_raw,
                 ASSEMBLY_SUCCESS_NAME: report_raw}
        require(all(0 < len(raw) <= MEMBER_LIMIT for raw in group.values())
                and sum(map(len, group.values())) <= RETAINED_TOTAL_LIMIT,
                'complete assembly Core evidence group exceeds its existing retention bounds')
        recheck_inputs(root, observations)
        for name in (*ASSEMBLY_OUTPUT_NAMES.values(), 'INPUT_SOURCE_MANIFEST.json'):
            retained_identities[name] = write_new(output / name, group[name])
            retained[name] = group[name]
        recheck_inputs(root, observations)
        recheck_retained(output, retained, retained_identities)
        retained_identities[ASSEMBLY_SUCCESS_NAME] = write_new(output / ASSEMBLY_SUCCESS_NAME, report_raw)
        retained[ASSEMBLY_SUCCESS_NAME] = report_raw
        recheck_retained(output, retained, retained_identities)
        recheck_inputs(root, observations)
        return report
    except BaseException as error:
        failure = {
            'schema': ASSEMBLY_SCHEMA, 'status': 'FAILED', 'diagnostic_only': True,
            'qualification_granted': False, 'diagnostic_ready': False,
            'error': {'type': type(error).__name__, 'message': str(error)},
            'retained': {name: pin(raw) for name, raw in retained.items()},
            'ci_environment_observation': context,
        }
        failure_raw = encoded(failure)
        if len(failure_raw) <= MEMBER_LIMIT:
            write_new(output / ASSEMBLY_FAILURE_NAME, failure_raw)
        raise


def assembly_core_main(output):
    try:
        report = capture_assembly_core(Path(__file__).resolve().parents[1], output,
                                       observed_context(os.environ))
    except Exception as error:
        print(json.dumps({'schema': ASSEMBLY_SCHEMA, 'diagnostic_ready': False,
                          'status': 'HOLD', 'error_type': type(error).__name__},
                         sort_keys=True))
        return 1
    print(json.dumps({
        'schema': ASSEMBLY_SCHEMA, 'diagnostic_ready': True, 'status': report['status'],
        'generated': report['generated'], 'input_manifest': report['input_manifest'],
        'generation_receipt': {'path': ASSEMBLY_SUCCESS_NAME, **pin(encoded(report))},
        'ci_environment_observation': report['ci_environment_observation'],
        'qualification_granted': False}, sort_keys=True))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--assembly-core-frontend', action='store_true',
                        help='retain only the already-generated assembly Core frontend')
    arguments = parser.parse_args(argv)
    if arguments.assembly_core_frontend:
        return assembly_core_main(arguments.output)
    try:
        report = capture(Path(__file__).resolve().parents[1], arguments.output,
                         observed_context(os.environ))
    except Exception as error:
        print(json.dumps({'diagnostic_ready': False, 'status': 'HOLD',
                          'error_type': type(error).__name__}, sort_keys=True))
        return 1
    print(json.dumps({'diagnostic_ready': True, 'status': report['status'],
                      'generated': report['generated'],
                      'input_manifest': report['input_manifest'],
                      'generation_receipt': {'path': SUCCESS_NAME, **pin(encoded(report))},
                      'qualification_granted': False}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
