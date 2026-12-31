"""Read-only catalog author and exact selected-source binding for the MCP gate.

This records a source check. It does not select a worker profile or grant
native, transport, release, or execution authority.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import stat
import subprocess
import sys

from hepta.hia_macos_scalar_profile import CATALOG_FILE, CATALOG_CHECK_FILE
from hepta.hia_linux_owned_profile import (
    CATALOG_FILE as LINUX_CATALOG_FILE, CATALOG_CHECK_FILE as LINUX_CATALOG_CHECK_FILE)


CATALOG = 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
AUTHOR = 'tools/generate_hia_agent_native_contract.py'
SCHEMA_REPORT = 'docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json'
CONTRACT = 'docs/HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md'
RUNTIME_CATALOG = 'src/mcp/hia_tool_catalog.json'
SCALAR_CATALOG = 'docs/' + CATALOG_FILE
SCALAR_SCHEMA_REPORT = 'docs/' + CATALOG_CHECK_FILE
SCALAR_DECLARATION = 'hepta/hia_macos_scalar_profile.py'
LINUX_CATALOG = 'docs/' + LINUX_CATALOG_FILE
LINUX_SCHEMA_REPORT = 'docs/' + LINUX_CATALOG_CHECK_FILE
LINUX_DECLARATION = 'hepta/hia_linux_owned_profile.py'
# These are the explicit source inputs of the complete author, not a mode selector.
CORE_INPUTS = (CATALOG, AUTHOR, SCHEMA_REPORT, CONTRACT,
               SCALAR_CATALOG, SCALAR_SCHEMA_REPORT, SCALAR_DECLARATION,
               LINUX_CATALOG, LINUX_SCHEMA_REPORT, LINUX_DECLARATION)
SOURCE_LIMIT = 4 << 20


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def _git(root, arguments):
    return subprocess.check_output(
        ['git', '--no-replace-objects', '-C', str(root), *arguments], timeout=15)


def _source_identity(root, expected):
    require(type(expected) is str and re.fullmatch(r'[0-9a-f]{40}', expected) is not None,
            'catalog binding requires a complete selected source commit')
    require(isinstance(root, Path), 'catalog source root must be a path')
    require(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir(),
            'catalog binding requires an ordinary canonical source root')
    require(_git(root, ['rev-parse', '--show-toplevel']).decode().strip() == str(root),
            'catalog source root differs from the actual Git checkout')
    require(_git(root, ['rev-parse', 'HEAD']).decode().strip() == expected,
            'catalog source HEAD differs from the selected commit')
    tree = _git(root, ['rev-parse', expected + '^{tree}']).decode().strip()
    require(re.fullmatch(r'[0-9a-f]{40}', tree) is not None,
            'catalog source tree is not a complete Git identity')
    return {'root': str(root), 'commit': expected, 'tree': tree}


def _capture_git_files(root, commit, names):
    from hepta.hia_program_selfhost import _read

    rows = {}
    for entry in _git(root, ['ls-tree', '-z', commit, '--', *names]).split(b'\0'):
        if not entry:
            continue
        metadata, encoded_name = entry.split(b'\t', 1)
        mode, kind, blob = metadata.decode().split(' ')
        name = encoded_name.decode('utf-8')
        require(name in names and name not in rows and kind == 'blob'
                and mode in ('100644', '100755'),
                'catalog input is not an ordinary selected Git source')
        rows[name] = (mode, blob)
    require(set(rows) == set(names), 'selected Git source omits a catalog author input')
    captures, pins = [], {}
    for name in names:
        item = _read(root / name, SOURCE_LIMIT)
        mode, blob = rows[name]
        actual_blob = sha1(b'blob ' + str(len(item.raw)).encode() + b'\0' + item.raw).hexdigest()
        require(actual_blob == blob
                and bool(stat.S_IMODE(item.path.lstat().st_mode) & 0o111) == (mode == '100755'),
                'catalog input differs from its selected Git bytes or mode: ' + name)
        captures.append(item)
        pins[name] = {'bytes': len(item.raw), 'sha256': sha256(item.raw).hexdigest(),
                      'git_blob': blob, 'git_mode': mode}
    return tuple(captures), pins


@dataclass(frozen=True)
class CatalogSources:
    core: Path
    runtime: Path
    core_commit: str
    runtime_commit: str
    catalog_raw: bytes
    captures: tuple
    sources: dict

    @property
    def catalog_sha256(self):
        return sha256(self.catalog_raw).hexdigest()

    def evidence(self):
        return {'schema': 'hepta.audit.current-module-catalog-source.v1',
                'catalog_sha256': self.catalog_sha256,
                'catalog_bytes': len(self.catalog_raw), 'sources': deepcopy(self.sources),
                'source_check_is_runtime_or_native_qualification': False}

    def check(self):
        from hepta.hia_program_selfhost import _read

        require(_source_identity(self.core, self.core_commit) == self.sources['core']['identity']
                and _source_identity(self.runtime, self.runtime_commit)
                    == self.sources['runtime']['identity'],
                'selected catalog source identity changed')
        for item in self.captures:
            require(_read(item.path, SOURCE_LIMIT) == item,
                    'catalog author input changed after capture: ' + str(item.path))

    def check_installation(self, pins):
        self.check()
        require(type(pins) is dict and pins.get('catalog_sha256') == self.catalog_sha256,
                'actual worker catalog differs from the complete selected-source catalogs')


def capture_catalog_sources(core, runtime, core_commit, runtime_commit):
    core, runtime = Path(core), Path(runtime)
    identities = {'core': _source_identity(core, core_commit),
                  'runtime': _source_identity(runtime, runtime_commit)}
    core_files, core_pins = _capture_git_files(core, core_commit, CORE_INPUTS)
    runtime_files, runtime_pins = _capture_git_files(runtime, runtime_commit, (RUNTIME_CATALOG,))
    catalog_raw = core_files[0].raw
    require(catalog_raw == runtime_files[0].raw,
            'complete selected Core and Runtime catalog bytes differ')
    sources = {'core': {'identity': identities['core'], 'files': core_pins},
               'runtime': {'identity': identities['runtime'], 'files': runtime_pins}}
    result = CatalogSources(core, runtime, core_commit, runtime_commit, catalog_raw,
                            core_files + runtime_files, sources)
    result.check()
    return result


def check_catalog_author(binding, output, environment, run_owned, completed_owner, record):
    """Run the complete original author without writes under a separate 20/3 owner."""
    require(type(record) is dict and not record, 'new catalog author observation required')
    output = Path(output)
    binding.check()
    stdout = output / 'catalog-author.stdout.json'
    stderr = output / 'catalog-author.stderr.raw'
    receipt = output / 'catalog-author-owner.json'
    record.update(binding=binding.evidence(), command=[sys.executable, '-I', '-B',
        str(binding.core / AUTHOR), '--check'], stdout=str(stdout), stderr=str(stderr),
        receipt=str(receipt), source_output_writes_permitted=False,
        runtime_or_native_qualification=False)
    primary = None
    try:
        owner = run_owned(record['command'], cwd=binding.core, env=environment,
            stdout_path=stdout, stderr_path=stderr, receipt_path=receipt,
            qualification_seconds=20, cleanup_seconds=3)
        record['owner'] = owner
        require(completed_owner(owner),
                'catalog author did not complete under its original 20/3 source-check owner')
        require(stderr.read_bytes() == b'', 'catalog author source check wrote stderr')
        report = json.loads(next(item.raw for item in binding.captures
                                 if item.path == binding.core / SCHEMA_REPORT))
        actual = json.loads(stdout.read_bytes())
        fields = ('catalog_sha256', 'tool_count', 'schema_count', 'check_count', 'claims')
        require(type(report) is dict
                and report.get('schema') == 'hepta.hia.agent-native-contract-schema-check.v1'
                and report.get('catalog_sha256') == binding.catalog_sha256
                and type(report.get('tool_count')) is int and report['tool_count'] == 12
                and type(report.get('schema_count')) is int and report['schema_count'] == 24
                and type(report.get('check_count')) is int and report['check_count'] > 0
                and type(actual) is dict and actual == {key: report[key] for key in fields},
                'actual complete catalog author result differs from its checked source report')
        record['result'] = actual
        record['complete_original_author_replayed'] = True
        return owner
    except BaseException as exc:
        primary = exc
        raise
    finally:
        try:
            binding.check()
            record['captured_source_inputs_unchanged'] = True
        except BaseException as exc:
            record['captured_source_inputs_unchanged'] = False
            if primary is None:
                raise
            primary.add_note('catalog source recheck failed: ' + repr(exc))
