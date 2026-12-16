"""Read the complete ordinary Core component batch before selecting any code.

The normal completed-cold admission is repeated against the current source.
The exact HIANAM request, full source/image reply and all three manifests are
compared as data. No image is mapped or invoked by this module. Producer
records establish byte custody; they are not a compiler-correctness proof.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

from tools import build_hia_json_preflight as normal
from tools.build_hia_source_build import _compiled_sources, _named_source_request
from tools.hia_current_core_component_custody import (
    CANDIDATES, IMAGE_LIMIT, REPORT_LIMIT, SOURCE_LIMIT, TRANSPORT_LIMIT,
    BATCH_TIMEOUT_SECONDS, _bootstrap_binding,
)
from tools.hia_current_core_build_io import capture, parse_json, pin, require_pin


SCHEMA = 'hepta.hia.current-core-component-input-selection.v1'
RECORD_NAME = 'COMPONENT_PRODUCTION.json'
BATCH_RECORD = 'bootstrap-batch-originals/BATCH_RECORD.json'
ORIGINALS = {
    'request.bin': TRANSPORT_LIMIT,
    'compiler.input.bin': IMAGE_LIMIT,
    'cold-report.input.json': TRANSPORT_LIMIT,
    'bootstrap-report.json': TRANSPORT_LIMIT,
    'bootstrap-executable.bin': IMAGE_LIMIT,
    'bootstrap-sourcekit.bin': TRANSPORT_LIMIT,
    'bootstrap-compiler.bin': IMAGE_LIMIT,
    'stdout.bin': TRANSPORT_LIMIT,
    'stderr.bin': TRANSPORT_LIMIT,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def full_pin(raw, expected):
    require(type(expected) is dict
            and type(expected.get('bytes')) is int
            and type(expected.get('sha256')) is str
            and type(expected.get('git_blob')) is str,
            'a complete typed content pin is required')
    require_pin(raw, expected)


class NormalCoreComponentInputs:
    """Fixed three-role data selection, with current physical observations.

    The caller supplies the complete production-record digest. Relative paths
    in that record must equal the writer's fixed names; they never select an
    arbitrary factory, compiler, source tree or executable entry.
    """

    def __init__(self, production_path, expected_sha256):
        require(type(expected_sha256) is str
                and re.fullmatch('[0-9a-f]{64}', expected_sha256) is not None,
                'an external complete component-production SHA256 is required')
        path = Path(production_path)
        require(path.is_absolute() and path.name == RECORD_NAME
                and '..' not in path.parts,
                'the explicit normal component production path differs')
        self.root = path.parent
        self._captures = {}
        self._bootstrap_snapshots = {}
        self._roles = {}
        self.source_identity = None

        def read(label, selected, maximum):
            raw, observed = capture(selected, maximum)
            require(label not in self._captures, 'duplicate selected component input')
            self._captures[label] = (Path(selected), maximum, observed)
            return raw

        raw = read('production', path, TRANSPORT_LIMIT)
        require(sha256(raw).hexdigest() == expected_sha256,
                'normal component production digest differs')
        production = parse_json(raw)
        require(type(production) is dict
                and production.get('schema') == 'hepta.hia.current-core-component-production.v1'
                and production.get('success') is True
                and production.get('input_readback_errors') == {}
                and production.get('output_readback_errors') == {}
                and production.get('produced_component_images_invoked') is False
                and production.get('target_compiler_constructed') is False
                and production.get('default_provider_activated') is False
                and production.get('whole_native_delivery_qualified') is False
                and type(production.get('manifests')) is dict
                and set(production['manifests']) == set(CANDIDATES),
                'ordinary component production did not complete its fixed input/output domain')
        batch_row = production.get('batch_record')
        require(type(batch_row) is dict and batch_row.get('path') == BATCH_RECORD,
                'the normal batch record is not the fixed retained member')
        batch_raw = read('batch_record', self.root / BATCH_RECORD, REPORT_LIMIT)
        full_pin(batch_raw, batch_row)
        batch = parse_json(batch_raw)
        require(type(batch) is dict
                and batch.get('schema') == 'hepta.hia.current-core-component-batch-originals.v1'
                and batch.get('success') is True
                and batch.get('operation') == 'sources'
                and type(batch.get('operation_timeout_seconds')) is int
                and batch['operation_timeout_seconds'] == BATCH_TIMEOUT_SECONDS
                and batch.get('operation_invocation_attempted') is True
                and batch.get('native_operation_returned') is True
                and type(batch.get('returncode')) is int and batch['returncode'] == 0
                and batch.get('timed_out') is False
                and batch.get('complete_stdout_observed') is True
                and batch.get('complete_stderr_observed') is True
                and batch.get('input_readback_errors') == {}
                and batch.get('retention_errors') == {}
                and 'first_error' not in batch and 'record_publication_error' not in batch
                and batch.get('requires_existing_outer_process_owner') is True
                and batch.get('descendant_cleanup_confirmed_by_this_record') is False
                and type(batch.get('retained_files')) is dict
                and set(batch['retained_files']) == set(ORIGINALS),
                'the complete ordinary sources operation was not retained successfully')

        originals = {}
        for name, maximum in ORIGINALS.items():
            originals[name] = read('original:' + name,
                                   self.root / 'bootstrap-batch-originals' / name,
                                   maximum)
            full_pin(originals[name], batch['retained_files'][name])
        require(originals['stderr.bin'] == b'', 'the original successful sources stderr is not empty')
        compiler, cold = originals['compiler.input.bin'], originals['cold-report.input.json']
        for record in (production, batch):
            full_pin(compiler, record.get('compiler'))
            full_pin(cold, record.get('cold_report'))

        # This is the unchanged normal native-v2 / hosted cold admission. It is
        # performed on the complete retained bytes, not on a success label.
        admitted = normal.admit_cold_build(compiler, cold)
        require(type(admitted) is dict and admitted == production.get('source_identity'),
                'the producer cold source does not match the current complete source contract')
        self.source_identity = admitted
        sources = {}
        for role in CANDIDATES:
            source_name, protocol = normal.CANDIDATES[role]
            require(protocol == role, 'the fixed ordinary component role changed')
            relative = 'examples/hia_bootstrap/' + source_name + '.hepta'
            source = read('source:' + role, normal.ROOT / relative, SOURCE_LIMIT)
            require(sha256(source).hexdigest() == admitted.get(relative),
                    'current component source is not in the admitted complete native domain')
            sources[source_name + '.hepta'] = source
            row = production['manifests'][role]
            require(type(row) is dict and type(row.get('source')) is dict
                    and row['source'].get('path') == relative,
                    'actual component source path differs from its fixed role')
            full_pin(source, row['source'])
        require(batch.get('sources') == {name: pin(value) for name, value in sources.items()},
                'the retained source inventory differs from the three actual role sources')
        request = _named_source_request(sources)
        require(originals['request.bin'] == request,
                'the complete HIANAM request is not the current three-source request')
        full_pin(request, batch.get('request'))
        images = _compiled_sources(originals['stdout.bin'], sources)
        require(batch.get('images') == {name: pin(value) for name, value in images.items()},
                'the complete actual source/image reply differs from the recorded images')

        # Read the real ordinary bootstrap outputs as well as their copies.
        # The original helper verifies all existing builder/self-rebuild fields.
        actual_bootstrap = {}
        binding = _bootstrap_binding(
            self.root / 'bootstrap', originals['bootstrap-executable.bin'],
            compiler, cold, actual_bootstrap, self._bootstrap_snapshots)
        require(binding == batch.get('normal_builder')
                and all(originals[name] == value for name, value in actual_bootstrap.items()),
                'the retained batch copies differ from the actual normal builder output')
        for label, name, maximum in (
                ('bootstrap-report.json', 'build.json', TRANSPORT_LIMIT),
                ('bootstrap-executable.bin', 'hia-source-build', IMAGE_LIMIT),
                ('bootstrap-sourcekit.bin', 'sourcekit.bin', TRANSPORT_LIMIT),
                ('bootstrap-compiler.bin', 'captured-compiler.image.bin', IMAGE_LIMIT)):
            require(read('actual-bootstrap:' + label, self.root / 'bootstrap' / name, maximum)
                    == originals[label], 'normal builder file changed before complete capture')
        for role in CANDIDATES:
            source_name, protocol = normal.CANDIDATES[role]
            source, image = sources[source_name + '.hepta'], images[source_name + '.hepta']
            row = production['manifests'][role]
            manifest_name = role + '/manifest.json'
            image_name = role + '/' + role + '.image.bin'
            require(row.get('path') == manifest_name and type(row.get('image')) is dict
                    and row['image'].get('path') == image_name,
                    'the producer selected an unexpected role manifest or image path')
            manifest_raw = read('manifest:' + role, self.root / manifest_name, 16384)
            image_raw = read('image:' + role, self.root / image_name, IMAGE_LIMIT)
            full_pin(manifest_raw, row)
            full_pin(image_raw, row['image'])
            expected = normal._image_manifest(
                role, protocol, source, image, role + '.image.bin', sha256(compiler).hexdigest())
            expected_raw = (json.dumps(expected, indent=2, sort_keys=True) + '\n').encode()
            require(image_raw == image and manifest_raw == expected_raw,
                    'the role manifest/image is not the exact ordinary batch product')
            self._roles[role] = {
                'role': role,
                'manifest': {'path': str(self.root / manifest_name), **pin(manifest_raw)},
                'manifest_value': expected,
                'component_image': {'path': str(self.root / image_name), **pin(image_raw)},
                'source_path': 'examples/hia_bootstrap/' + source_name + '.hepta',
                'source_pin': pin(source), 'image_pin': pin(image), 'compiler_pin': pin(compiler),
                'producer_report_pin': pin(batch_raw),
                'producer_label': 'normal-sources:' + source_name + '.hepta',
            }
        self.identity = {
            'schema': SCHEMA, 'production_path': str(path), 'production': pin(raw),
            'batch_record': pin(batch_raw), 'compiler': pin(compiler), 'cold_report': pin(cold),
            'roles': self._roles,
            'complete_normal_request_and_reply_checked': True,
            'current_complete_cold_admission_rechecked': True,
            'component_images_mapped_or_invoked': False,
            'historical_batch_descendant_cleanup_proved_here': False,
            'executed_python_code_attested': False,
            'manifest_establishes_compiler_correctness': False,
        }
        self.check()

    def check(self):
        errors = {}
        for label, (path, maximum, expected) in self._captures.items():
            try:
                _, observed = capture(path, maximum)
                require(observed == expected, 'selected original changed')
            except BaseException as error:
                errors[label] = type(error).__name__ + ': ' + str(error)
        from hepta.hia_native_helpers import _read
        for label, (before, maximum) in self._bootstrap_snapshots.items():
            try:
                require(_read(before.path, maximum) == before, 'normal builder input changed')
            except BaseException as error:
                errors['bootstrap:' + label] = type(error).__name__ + ': ' + str(error)
        try:
            require(normal.current_sources() == self.source_identity,
                    'complete normal source identity changed')
        except BaseException as error:
            errors['current_source_identity'] = type(error).__name__ + ': ' + str(error)
        require(not errors, 'normal Core component inputs changed: ' + repr(errors))

    def roles(self):
        self.check()
        # Fresh data prevents callers from mutating this selection's role rows.
        return json.loads(json.dumps(self._roles, sort_keys=True))

    def paths(self):
        self.check()
        selected = {str(row[0]) for row in self._captures.values()}
        selected.update(str(row[0].path) for row in self._bootstrap_snapshots.values())
        return tuple(Path(name) for name in sorted(selected))

    def build_roles(self):
        result = {}
        for role, row in self.roles().items():
            short = role.removeprefix('current-budgeted-core-')
            result[short] = {
                'role': role, 'manifest': row['manifest_value'],
                'manifest_pin': {key: row['manifest'][key]
                                 for key in ('bytes', 'sha256', 'git_blob')},
                'manifest_original': row['manifest']['path'],
                'image_original': row['component_image']['path'],
                **{key: row[key] for key in (
                    'source_path', 'source_pin', 'image_pin', 'compiler_pin',
                    'producer_report_pin', 'producer_label')},
            }
        return result
