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
        compiler, report = _select_cold_inputs(work)
        wheel = build(work / 'release', compiler, report)
        target = destination / wheel.name
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
        copyfile(wheel, target)
        if target.read_bytes() != wheel.read_bytes():
            raise ValueError('published wheel changed after native construction')
        return wheel.name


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
