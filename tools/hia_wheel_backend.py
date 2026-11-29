"""PEP 517 entry points for the ordinary Linux x86-64 HIA distribution."""
import ctypes
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import zipfile

from setuptools.build_meta import (
    build_editable as build_python_editable,
    build_sdist, get_requires_for_build_editable, get_requires_for_build_sdist,
    get_requires_for_build_wheel, prepare_metadata_for_build_editable,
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


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    _reference_distribution(config_settings)
    return prepare_python_metadata_for_build_wheel(metadata_directory, config_settings)

def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    if _reference_distribution(config_settings):
        from tools.build_hia_reference_release import build
    else:
        from tools.build_hia_default_release import build

    destination = Path(wheel_directory).resolve()
    with TemporaryDirectory(prefix='hia-wheel-') as tmp:
        work = Path(tmp).resolve()
        compiler, report = _select_cold_inputs(work)
        wheel = build(work / 'release', compiler, report)
        copyfile(wheel, destination / wheel.name)
        return wheel.name


def build_editable(wheel_directory, config_settings=None, metadata_directory=None):
    """Keep the Python API editable and install the same physical public ELF programs."""
    if _reference_distribution(config_settings):
        raise ValueError('the explicit reference profile requires a wheel build')
    from tools.build_hia_default_release import WHEEL_TAG, _native_cli_scripts, _wheel_member, _wheel_record_images, _write_wheel
    from tools.build_hia_json_preflight import admit_cold_build

    destination = Path(wheel_directory).resolve()
    with TemporaryDirectory(prefix='hia-editable-') as tmp:
        work = Path(tmp).resolve()
        base = work / build_python_editable(str(work), config_settings, metadata_directory)
        compiler, report = _select_cold_inputs(work)
        sources = admit_cold_build(compiler.read_bytes(), report.read_bytes())
        record_images = _wheel_record_images(work / 'wheel-record', compiler, sources, report.read_bytes())
        with zipfile.ZipFile(base) as archive:
            workspace = ctypes.create_string_buffer(2048)
            files = {name: _wheel_member(archive, name, record_images, workspace) for name in archive.namelist()}
        record, = (name for name in files if name.endswith('.dist-info/RECORD'))
        distribution = record.removesuffix('/RECORD')
        programs, _, _ = _native_cli_scripts(work / 'cli', compiler, report, distribution, sources=sources)
        files.update(programs)
        current = base.name.removesuffix('.whl').rsplit('-', 3)
        tag = '-'.join(current[1:])
        wheel_name = base.name
        if tag == 'py3-none-any':
            meta = distribution + '/WHEEL'
            files[meta] = files[meta].replace(b'Root-Is-Purelib: true', b'Root-Is-Purelib: false').replace(
                b'Tag: py3-none-any', b'Tag: ' + WHEEL_TAG.encode())
            wheel_name = current[0] + '-' + WHEEL_TAG + '.whl'
        _write_wheel(destination / wheel_name, files, distribution, record_images)
        return wheel_name
