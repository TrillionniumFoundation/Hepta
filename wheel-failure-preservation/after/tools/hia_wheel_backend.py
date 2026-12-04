"""PEP 517 entry points for the default native Linux x86-64 HIA distribution."""
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from setuptools.build_meta import (
    build_sdist as build_python_sdist,
    get_requires_for_build_sdist as get_python_requires_for_build_sdist,
    get_requires_for_build_wheel as get_python_requires_for_build_wheel,
    prepare_metadata_for_build_wheel as prepare_python_metadata_for_build_wheel,
)


def _cold_inputs(work):
    from tools.replay_hia_selfhost_cold import cold_replay

    report = work / 'cold.json'
    cold_replay(report)
    return work / 'cold.cold/qualification.evidence/B3.image.bin', report



def _select_cold_inputs(work):
    """Select the actual cold entry by the checked source contract's domain."""
    from tools.hia_release_contract import source_domain, validate_release_contract

    root = Path(__file__).resolve().parents[1]
    if source_domain(validate_release_contract(root)) != "native":
        return _cold_inputs(work)
    from tools.replay_hia_native_cold import replay
    from tools.hia_cold_compiler import compiler_from_cold_report

    report = work / "cold.json"
    replay(report)
    return compiler_from_cold_report(report), report


def _reference_distribution(config_settings):
    """Preserve ordinary builds unless the caller explicitly selects reference QA."""
    if config_settings is None or 'hia.reference-wheel' not in config_settings:
        return False
    value = config_settings['hia.reference-wheel']
    if type(value) is list and len(value) == 1:
        value = value[0]
    if type(value) is not str or value not in ('true', 'false'):
        raise ValueError('hia.reference-wheel must be exactly true or false')
    return value == 'true'


def _host_binding_distribution(config_settings):
    """Select the explicit record profile without importing host tools by default."""
    if config_settings is None or 'hia.host-binding' not in config_settings:
        return False
    value = config_settings['hia.host-binding']
    if type(value) is list and len(value) == 1:
        value = value[0]
    if type(value) is not str or value not in ('true', 'false'):
        raise ValueError('hia.host-binding must be exactly true or false')
    if value == 'true' and _reference_distribution(config_settings):
        raise ValueError('host-binding and reference wheel profiles are mutually exclusive')
    return value == 'true'


def get_requires_for_build_wheel(config_settings=None):
    _host_binding_distribution(config_settings)
    if _reference_distribution(config_settings):
        from tools.hia_native_sdist import is_portable_source, run_portable_hook
        if is_portable_source():
            return run_portable_hook('get_requires_for_build_wheel', [config_settings], {})
        return get_python_requires_for_build_wheel(config_settings)
    return []


def get_requires_for_build_sdist(config_settings=None):
    _host_binding_distribution(config_settings)
    if _reference_distribution(config_settings):
        from tools.hia_native_sdist import is_portable_source, run_portable_hook
        if is_portable_source():
            return run_portable_hook('get_requires_for_build_sdist', [config_settings], {})
        return get_python_requires_for_build_sdist(config_settings)
    return []


def get_requires_for_build_editable(config_settings=None):
    if _host_binding_distribution(config_settings):
        raise ValueError('the explicit host-binding profile requires an immutable wheel')
    if _reference_distribution(config_settings):
        raise ValueError('the explicit reference profile requires a wheel build')
    return []


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    reference = _reference_distribution(config_settings)
    host_binding = _host_binding_distribution(config_settings)
    from tools.hia_native_sdist import is_portable_source, run_portable_hook
    if is_portable_source():
        return run_portable_hook('prepare_metadata_for_build_wheel',
                                 [str(Path(metadata_directory).absolute()), config_settings], {})
    if host_binding:
        from tools.build_hia_native_host_binding import prepare_metadata
        return prepare_metadata(metadata_directory)
    if reference:
        return prepare_python_metadata_for_build_wheel(metadata_directory, config_settings)
    from tools.build_hia_native_distribution import prepare_metadata
    return prepare_metadata(metadata_directory)


def prepare_metadata_for_build_editable(metadata_directory, config_settings=None):
    if _host_binding_distribution(config_settings):
        raise ValueError('the explicit host-binding profile requires an immutable wheel')
    if _reference_distribution(config_settings):
        raise ValueError('the explicit reference profile requires a wheel build')
    return prepare_metadata_for_build_wheel(metadata_directory, config_settings)


def _preserve_source_entry_failure(work):
    """Retain complete failed child records outside the wheel's temporary workspace."""
    from hashlib import sha256
    import json
    import os
    import stat
    from tempfile import mkdtemp

    records = tuple(sorted(work.rglob('*.source-entry')))
    if not records:
        return None
    temporary = os.environ.get('RUNNER_TEMP')
    if not temporary:
        raise ValueError('source-entry failure preservation requires an explicit RUNNER_TEMP')
    parent = Path(temporary)
    if (not parent.is_absolute() or not parent.is_dir() or parent.is_symlink()
            or parent.resolve(strict=True) != parent):
        raise ValueError('source-entry failure RUNNER_TEMP is not an existing physical directory')
    retained = Path(mkdtemp(prefix='hia-wheel-failure-', dir=parent))
    report = {'schema': 'hepta.hia.wheel-source-entry-failure-custody.v1',
              'status': 'HOLD', 'original_work': str(work), 'records': [], 'files': []}
    originals = []
    try:
        for record in records:
            if record.is_symlink() or not record.is_dir():
                raise ValueError('source-entry failure record is not a physical directory')
            relative = record.relative_to(work)
            target = retained / relative
            target.mkdir(mode=0o700, parents=True, exist_ok=False)
            report['records'].append(relative.as_posix())
            for source in sorted(record.iterdir()):
                mode = source.lstat().st_mode
                if not stat.S_ISREG(mode):
                    raise ValueError('source-entry failure contains a non-regular file: ' + source.name)
                raw = source.read_bytes()
                destination = target / source.name
                with destination.open('xb') as stream:
                    if stream.write(raw) != len(raw):
                        raise ValueError('source-entry failure copy was incomplete')
                if destination.read_bytes() != raw or source.read_bytes() != raw:
                    raise ValueError('source-entry failure copy differs from original bytes')
                report['files'].append({'path': destination.relative_to(retained).as_posix(),
                    'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                    'original_mode': stat.S_IMODE(mode)})
                originals.append((source, destination, raw))
        for source, destination, raw in originals:
            if source.read_bytes() != raw or destination.read_bytes() != raw:
                raise ValueError('source-entry failure changed during final readback')
        report['status'] = 'COMPLETE'
    except BaseException as error:
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
    with (retained / 'manifest.json').open('x') as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write('\n')
    return retained, report['status']


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    reference = _reference_distribution(config_settings)
    host_binding = _host_binding_distribution(config_settings)
    from tools.hia_native_sdist import is_portable_source, run_portable_hook
    if is_portable_source():
        return run_portable_hook('build_wheel',
            [str(Path(wheel_directory).absolute()), config_settings,
             None if metadata_directory is None else str(Path(metadata_directory).absolute())], {})
    if host_binding:
        from tools.build_hia_native_host_binding import build_wheel as build_host_binding
        return build_host_binding(wheel_directory, config_settings, metadata_directory)
    if reference:
        from tools.build_hia_reference_release import build
    else:
        from tools.build_hia_native_distribution import build, validate_prepared_metadata
        validate_prepared_metadata(metadata_directory)
    destination = Path(wheel_directory).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='hia-wheel-') as tmp:
        work = Path(tmp).resolve()
        try:
            compiler, report = _select_cold_inputs(work)
            wheel = build(work / 'release', compiler, report)
            target = destination / wheel.name
            if target.exists() or target.is_symlink():
                raise FileExistsError(target)
            copyfile(wheel, target)
            if target.read_bytes() != wheel.read_bytes():
                raise ValueError('published wheel changed after native construction')
            return wheel.name
        except BaseException as error:
            try:
                retained = _preserve_source_entry_failure(work)
            except BaseException as preservation_error:
                BaseException.add_note(error, 'source-entry failure preservation failed: '
                                       + type(preservation_error).__name__ + ': ' + str(preservation_error))
            else:
                if retained is not None:
                    directory, status = retained
                    BaseException.add_note(error, 'source-entry failure custody ' + status + ': ' + str(directory))
            raise


def build_editable(wheel_directory, config_settings=None, metadata_directory=None):
    """Install the compiled native programs; HIA source changes require rebuilding."""
    if _host_binding_distribution(config_settings):
        raise ValueError('the explicit host-binding profile requires an immutable wheel')
    if _reference_distribution(config_settings):
        raise ValueError('the explicit reference profile requires a wheel build')
    return build_wheel(wheel_directory, config_settings, metadata_directory)


def build_sdist(sdist_directory, config_settings=None):
    _host_binding_distribution(config_settings)
    _reference_distribution(config_settings)
    from tools.hia_native_sdist import is_portable_source, run_portable_hook, stamp_source_distribution
    if is_portable_source():
        return run_portable_hook('build_sdist',
                                 [str(Path(sdist_directory).absolute()), config_settings], {})
    name = build_python_sdist(sdist_directory, config_settings)
    stamp_source_distribution(Path(sdist_directory) / name)
    return name
