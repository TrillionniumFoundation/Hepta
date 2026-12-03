"""Keep SQLite development builders separate from native cold authority.

The existing cold gate remains mandatory. Native implementation inputs stay
in that gate; host drivers are bound to clean Git blobs and read back before
publication. This module neither changes a cold report nor qualifies Python.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS, read_cold_build_inputs
from tools.hia_component_input_custody import capture_component_custody, verify_component_custody
from tools.hia_native_cold_admission import SCHEMA, read_json


SELF = 'tools/hia_sqlite_build_inputs.py'


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _hashes(captured):
    return {name: sha256(raw).hexdigest() for name, raw in captured.items()}


@dataclass(frozen=True)
class BuilderInputs:
    root: Path
    compiler: Path
    cold_report: Path
    compiler_bytes: bytes
    cold_bytes: bytes
    sources: dict
    captured: dict
    development: dict
    custody: dict | None
    cold_inputs: object

    def unchanged(self):
        _require(self.compiler.read_bytes() == self.compiler_bytes
                 and self.cold_report.read_bytes() == self.cold_bytes,
                 'SQLite compiler or cold report changed before publication')
        _require(all((self.root / name).read_bytes() == raw
                     for name, raw in {**self.captured, **self.development}.items()),
                 'SQLite captured build input changed before publication')
        verify_component_custody(self.custody, self.compiler_bytes, self.cold_bytes,
                                 self.sources, {**self.captured, **self.development},
                                 root=self.root)
        if self.cold_inputs is not None:
            self.cold_inputs.unchanged()

    def report_fields(self):
        result = {'source_manifest': self.sources,
                  'component_inputs': _hashes(self.captured)}
        if self.custody is not None:
            result.update(component_input_custody=self.custody,
                          development_inputs=_hashes(self.development))
        return result


def capture_builder_inputs(compiler, cold_report, compiler_bytes, cold_bytes,
                           sources, captured, *, root):
    """Bind already-admitted bytes to their original physical cold campaign."""
    root, compiler, cold_report = Path(root), Path(compiler), Path(cold_report)
    captured = dict(captured)
    cold_inputs, development = None, {}
    if read_json(cold_bytes).get('schema') == SCHEMA:
        cold_inputs = read_cold_build_inputs(cold_report)
        _require(cold_inputs.compiler_bytes == compiler_bytes
                 and cold_inputs.report_bytes == cold_bytes and cold_inputs.sources == sources,
                 'SQLite inputs differ from the admitted physical cold campaign: compiler or source differs')
        captured[SELF] = (root / SELF).read_bytes()
        development = {name: (root / name).read_bytes() for name in NATIVE_CUSTODY_INPUTS}
        custody = cold_inputs.capture_custody({**captured, **development}, root=root)
    else:
        custody = capture_component_custody(compiler_bytes, cold_bytes, sources,
                                             captured, root=root)
    result = BuilderInputs(root, compiler, cold_report, compiler_bytes, cold_bytes,
                           sources, captured, development, custody, cold_inputs)
    result.unchanged()
    return result


def verify_dependency_inputs(build, compiler_bytes, cold_report, sources, *, root):
    """Recheck both source domains before accepting a built dependency."""
    pins = build.get('source_sha256')
    _require(type(pins) is dict and bool(pins), 'SQLite dependency has no source binding')
    cold = read_json(Path(cold_report).read_bytes())
    _require(cold.get('source_manifest') == sources,
             'SQLite dependency differs from the admitted cold source map')
    if cold.get('schema') == SCHEMA:
        from tools.hia_component_cold_readback import read_component_inputs
        captured = read_component_inputs(root, build, compiler_bytes, cold_report,
                                          read=Path.read_bytes)
        _require(all(name in captured and sha256(captured[name]).hexdigest() == pin
                     for name, pin in pins.items()),
                 'SQLite dependency source pins differ from its complete captured inputs')
    else:
        _require(all(sources.get(name) == pin for name, pin in pins.items()),
                 'legacy SQLite dependency differs from its complete cold source')
