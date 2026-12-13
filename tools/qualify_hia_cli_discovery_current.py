"""Run complete original discovery qualifiers at the explicit current input.

Both retained drivers execute in full. Their original process owner, cold
admission, complete identities, native/VM buffers, runtime, installation and
ordinary CLI assertions stay intact. Only the declared test-input modules are
selected through complete AST inverses and whole-file source relations. The
JSON driver also passes the three existing authenticated reference-wheel inputs
through its original environment filter; every other HEPTA selector stays removed.
"""
from __future__ import annotations
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools.hia_cli_discovery_source_history import QUALIFIER, CALLER_QUALIFIER, selected_ast
from tools.hia_cli_discovery_platform_scope import SourceHistory, scope_report

SELF = 'tools/qualify_hia_cli_discovery_current.py'
CALLER_ENTRY = 'tools/qualify_hia_cli_discovery_current_callers.py'
_EXECUTED_SOURCE = Path(__file__).read_bytes()


@contextmanager
def installed_source_scope(request_path, *, callers=False):
    """Select current package inputs only for the original installed group."""
    if callers:
        yield None
        return
    request = json.loads(Path(request_path).read_bytes())
    if type(request) is not dict or request.get('group') != 'installed':
        yield None
        return
    from tools import hia_current_encoder_caller as current
    with current.current_scope(ROOT) as domain:
        yield domain


def selected_qualifier(history, *, callers=False):
    """Execute a complete fixed driver with its separately bound child module."""
    source = CALLER_QUALIFIER if callers else QUALIFIER
    entry = CALLER_ENTRY if callers else SELF
    raw = history.capture(source)
    namespace = {'__name__': 'tools._hia_cli_discovery_current_qualifier',
                 '__package__': 'tools', '__file__': str(ROOT / entry)}
    selected = raw
    if not callers:
        # Preserve the original filter and pass only the already-declared
        # authenticated fixture triple. The child retains the full archive,
        # matching-source, RECORD, installed-probe and source-byte admission.
        fixture_name = 'tests/hia_distribution_fixture.py'
        fixture_raw = history.capture(fixture_name)
        fixture_namespace = {'__name__': 'tests._hia_cli_reference_fixture_inputs',
                             '__package__': 'tests', '__file__': str(ROOT / fixture_name)}
        exec(compile(fixture_raw, str(ROOT / fixture_name), 'exec'), fixture_namespace)
        original_inputs = fixture_namespace['reference_fixture_environment']

        def reference_inputs():
            history.verify()
            value = original_inputs()
            if not set(value) <= {'HEPTA_HIA_TEST_PACKAGING_PYTHON',
                                  'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL',
                                  'HEPTA_HIA_TEST_DISTRIBUTION_SHA256'}:
                raise ValueError('CLI reference fixture widened the original environment')
            history.verify()
            return value

        namespace['_current_reference_fixture_inputs'] = reference_inputs
        selected, proof = selected_ast(raw, ((
            "environment = {key: value for key, value in os.environ.items() if not key.startswith('HEPTA_')}",
            "environment = {**{key: value for key, value in os.environ.items() if not key.startswith('HEPTA_')}, "
            "**_current_reference_fixture_inputs()}",
            1),))
        history.qualifier_environment_ast = proof
    exec(compile(selected, str(ROOT / source), 'exec'), namespace)
    child_name = 'child' if callers else '_child'
    original_child = namespace[child_name]

    def current_child(request):
        import tests
        json_module = history.test_scope()
        selection_module = history.selection_scope(json_module)
        modules = {
            'tests.test_hia_cli_discovery_json': json_module,
            'tests.test_hia_cli_discovery_selection': selection_module,
        }
        for name in modules:
            if name in sys.modules or hasattr(tests, name.rsplit('.', 1)[1]):
                raise ValueError('current CLI child must select complete test modules once')
        for name, module in modules.items():
            sys.modules[name] = module
            setattr(tests, name.rsplit('.', 1)[1], module)
        try:
            history.verify()
            with installed_source_scope(request, callers=callers) as domain:
                result = original_child(request)
                if domain is not None:
                    domain.verify()
                    history.installed_current_source_scope = {
                        'scope': 'EXPLICIT_CURRENT_PACKAGE_INPUTS',
                        'source_profile': domain.source_profile,
                        'native_sources': len(domain.native),
                        'native_cold_sources': len(domain.cold),
                        'qualification': dict(domain.profile['qualification'])}
            history.verify()
            return result
        finally:
            for name, module in modules.items():
                leaf = name.rsplit('.', 1)[1]
                if sys.modules.get(name) is not module or getattr(tests, leaf, None) is not module:
                    raise ValueError('current CLI child test selection changed during execution')
                del sys.modules[name]
                delattr(tests, leaf)
    namespace[child_name] = current_child
    return namespace


def main(argv=None, *, callers=False, caller_source=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if type(callers) is not bool:
        raise ValueError('explicit CLI qualifier kind required')
    history = SourceHistory(ROOT)
    if history.capture(SELF) != _EXECUTED_SOURCE:
        raise ValueError('current CLI qualifier executing source changed')
    if callers:
        if type(caller_source) is not bytes or history.capture(CALLER_ENTRY) != caller_source:
            raise ValueError('current CLI caller entry differs from its executing source')
    elif caller_source is not None:
        raise ValueError('mixed CLI qualifier source')
    selected = selected_qualifier(history, callers=callers)
    result = None
    try:
        result = selected['main'](argv)
        history.finish_fixture_guards()
        history.verify()
        destination = None
        if '--_child' in argv:
            request = json.loads(Path(argv[argv.index('--_child') + 1]).read_bytes())
            destination = Path(request['output']).parent
        elif '--_prepare' in argv:
            destination = Path(argv[argv.index('--_prepare') + 1])
        elif '--evidence' in argv:
            destination = Path(argv[argv.index('--evidence') + 1])
        if destination is None or not destination.is_dir():
            raise ValueError('current CLI qualification omitted its physical evidence directory')
        original = selected['original'] if callers else selected
        seconds = original.SECONDS if callers else original['SECONDS']
        cleanup = original.CLEANUP_SECONDS if callers else original['CLEANUP_SECONDS']
        source = CALLER_QUALIFIER if callers else QUALIFIER
        report = history.report()
        report['platform_input_scope'] = scope_report(history)
        report['installed_current_source_scope'] = getattr(
            history, 'installed_current_source_scope', None)
        report.update(original_qualifier_path=source,
                      original_qualifier_sha256=sha256(history.captured[source]).hexdigest(),
                      original_group_seconds=seconds, original_cleanup_seconds=cleanup,
                      original_complete_ids=list(selected['EXPECTED_IDS']),
                      original_qualifier_returncode=result, source_scope_complete=result == 0)
        data = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
        sidecar = ('CURRENT-SOURCE-CHILD-SCOPE.json' if '--_child' in argv
                   else 'CURRENT-SOURCE-PREPARATION-SCOPE.json' if '--_prepare' in argv
                   else 'CURRENT-SOURCE-SCOPE.json')
        with (destination / sidecar).open('xb') as stream:
            stream.write(data)
        history.verify()
        return result
    finally:
        history.close()


if __name__ == '__main__':
    raise SystemExit(main())
