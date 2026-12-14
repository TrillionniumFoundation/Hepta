"""Keep unchanged native continuation inputs physically unchanged.

The complete retained authors still calculate every product.  These private
programs select only their publication statements, with complete file pins and
exact whole-program AST inverses.  Content changes still reach the original
writer and therefore the original terminal source-custody checks.  No file
time, descriptor check, qualification result or global module is substituted.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

SELF = 'tools/hia_native_continuation_idempotent_author.py'
MODULE = 'tools.hia_native_continuation_idempotent_author'
PREPARER = 'tools.hia_native_continuation_prepare'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PINS = {
    'generate_hia_core_companion_recipe': (2133, '2e551f530429dc656f2a1b699fcc07b093d7914426f9803798e18bd1f17fa3d7'),
    'generate_hia_source_agent_helper_manifest': (10834, '925be755e00ff81c40fef6af6e6258d99526df5e2bd62b1b076c304d4e53a851'),
    'generate_hia_agent_helper_recipe': (3065, 'f1f1e0368b3687345de88fa8a2969930d32ac3988936e11476bc390130e16981'),
    'generate_hia_ndu_evaluator_recipe': (2968, '42b9c56caecb36cfde3e429eb2f33e10db6f33ecc5b85dd1557b516b411a22bc'),
    'generate_hia_sqlite_connection': (11716, '8b86a209a179e3b5ba5bfb62af5f90919c2355bb7e5959d2f973eea93b1efbc0'),
    'generate_hia_sqlite_connection_platform': (4913, '49c0ca6c4a22bb05ec450988dbc0a6d94db6db78df243debecc2349ddeac8e0e'),
    'generate_hia_artifact_page_manifest': (11241, 'befc2e35842d9dde75b47b19889674902714422345fe855f887a17b8d33a2617'),
    'generate_hia_worker_install_identity': (7576, '6c8725360f6ab9c12993c2c109c8bc6343b65b35f2e81a80252934efec99bcac'),
    'generate_hia_worker_protocol_sources': (4705, 'f31bc82a2f6c83cb94fb46dcbfb578130c21e2f757edabadfd1fc97e30cb12bd'),
    'generate_hia_release_stage_recipes': (19332, 'eab2232ed8e80c938862511238d560cbacb1317ea8d23f9f24ddde87a04e89b3'),
    'generate_hia_common_source_phase_plans': (3351, 'a1f69eec5bb7afe9c5f816f3b9f50bbe8fe96d3f08bf0f61833dbe59ee5b7632'),
    'generate_hia_cold_toolchain_build': (38085, 'a84584cab2d91946cdaa2ee3bb9df807e67b89fbe6a584036bdcc2cbfd557cdb'),
    'generate_hia_cold_source_bootstrap': (15100, '3d12b34f49c4b7fddefc5d68f92eb3e9c55e1302bd9446467d38526f0b807a32'),
    'hia_front_word_c2_profile': (11270, 'ea06cb90918e7301f126a71a5cbadf5633994060b59258d58a5a374780fd71ee'),
}
WORKER_MODULES = tuple('tools.' + name for name in tuple(PINS)[:9])
CLI_MODULES = (*WORKER_MODULES, 'tools.generate_hia_release_stage_recipes',
               'tools.generate_hia_common_source_phase_plans')


def require(value, message):
    if not value:
        raise ValueError('native continuation publication: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return len(raw), sha256(raw).hexdigest()


def _witness(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid,
            info.st_gid, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _read(path, *, missing=False):
    """Read one ordinary single-link file through its verified descriptor."""
    path = Path(path)
    try:
        before = path.lstat()
    except FileNotFoundError:
        if missing:
            return None
        raise
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            'an ordinary single-link publication is required: ' + str(path))
    descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    try:
        require(_witness(os.fstat(descriptor)) == _witness(before),
                'publication changed while opening: ' + str(path))
        with os.fdopen(descriptor, 'rb', closefd=False) as stream:
            raw = stream.read()
        require(_witness(os.fstat(descriptor)) == _witness(before)
                and _witness(path.lstat()) == _witness(before)
                and len(raw) == before.st_size,
                'publication changed while reading: ' + str(path))
        return raw, _witness(before)
    finally:
        os.close(descriptor)


def write_required(path, raw):
    """Same bytes cause no write; different bytes reach the retained writer."""
    require(type(raw) in (bytes, bytearray), 'publication must be complete bytes')
    expected = bytes(raw)
    current = _read(path, missing=True)
    require(raw == expected, 'publication bytes changed during comparison')
    return current is None or current[0] != expected


def mode_required(path, mode):
    """A same-mode chmod would change ctime, so retain only real corrections."""
    require(type(mode) is int and mode == 0o644, 'only the original source mode is selected')
    current = _read(path)
    return stat.S_IMODE(current[1][2]) != mode


def _dump(node):
    return ast.dump(node, include_attributes=False)


def _replace(tree, before, after, count):
    before, after = ast.parse(before).body, ast.parse(after).body
    matches = []
    for parent in ast.walk(tree):
        for _, value in ast.iter_fields(parent):
            if type(value) is list:
                for index, node in enumerate(value):
                    if isinstance(node, ast.stmt) and _dump(node) == _dump(before[0]):
                        require([_dump(item) for item in value[index:index + len(before)]]
                                == [_dump(item) for item in before],
                                'complete selected statement sequence differs')
                        matches.append((value, index))
    require(len(matches) == count, 'exact selected statement inventory differs')
    for body, index in reversed(matches):
        body[index:index + len(before)] = deepcopy(after)


def _byte_edit(path, data):
    original = path + '.write_bytes(' + data + ')'
    return original, ('if _idempotent_write_required(' + path + ', ' + data + '):\n'
                      '    ' + original), 1


def _text_edit(path, data):
    original = path + '.write_text(' + data + ')'
    return original, ('if _idempotent_write_required(' + path + ', (' + data + ').encode()):\n'
                      '    ' + original), 1


def author_edits(name):
    require(name in PINS, 'explicit retained author required')
    if name in tuple(PINS)[:10]:
        path, data = ('target', 'value') if name == 'generate_hia_worker_install_identity' else (
            ('target', 'raw') if name == 'generate_hia_worker_protocol_sources' else (
                ('path', 'result') if name == 'generate_hia_sqlite_connection_platform' else ('path', 'raw')))
        result = [_byte_edit(path, data)]
        if name in ('generate_hia_sqlite_connection', 'generate_hia_sqlite_connection_platform'):
            result.append(('path.chmod(0o644)',
                           'if _idempotent_mode_required(path, 0o644):\n    path.chmod(0o644)', 1))
        return tuple(result)
    if name == 'generate_hia_common_source_phase_plans':
        return (('return (Path(root) / name).write_bytes(raw)',
                 'return ((Path(root) / name).write_bytes(raw)\n'
                 '        if _idempotent_write_required(Path(root) / name, raw) else len(raw))', 1),)
    if name == 'generate_hia_cold_toolchain_build':
        return (_byte_edit('(self.root / path)', 'packed'),
                _text_edit('(directory / "build-plan.json")', 'json.dumps(result, indent=2) + "\\n"'),
                _byte_edit('(root / AUTHORITY)', 'authority'),
                _byte_edit('(root / recipe_path)', 'recipe'))
    if name == 'generate_hia_cold_source_bootstrap':
        return (('result = build.finish(Path(root) / PLANS)',
                 'result = _idempotent_finish(build, Path(root) / PLANS)', 1),
                _text_edit('(Path(root) / PLANS / "build-plan.json")',
                           'json.dumps(result, indent=2) + "\\n"'))
    require(name == 'hia_front_word_c2_profile', 'construction author required')
    return (('result = build.finish(root / original.PLANS)',
             'result = _idempotent_finish(build, root / original.PLANS)', 1),)


def selected_program(name, raw):
    require(name in PINS and pin(raw) == PINS[name], 'complete retained author differs: ' + name)
    original = ast.parse(raw)
    require(not any(isinstance(node, ast.Name) and node.id.startswith('_idempotent_')
                    for node in ast.walk(original)), 'private publication name already exists')
    selected = deepcopy(original)
    changes = author_edits(name)
    for before, after, count in changes:
        _replace(selected, before, after, count)
    restored = deepcopy(selected)
    for before, after, count in reversed(changes):
        _replace(restored, after, before, count)
    require(_dump(restored) == _dump(original), 'complete retained author AST inverse differs')
    return ast.fix_missing_locations(selected)


def _own_source():
    from tools.hia_native_encoder_source_successor import loaded_functions
    require(Path(__file__).resolve(strict=True) == ROOT / SELF,
            'executing publication helper is redirected')
    row = _read(ROOT / SELF)
    require(row[0] == EXECUTED_SOURCE and stat.S_IMODE(row[1][2]) == 0o644,
            'complete executing publication helper differs')
    loaded_functions(sys.modules[__name__], row[0])
    return row


@contextmanager
def _scope(name, overrides=None):
    own = _own_source()
    require(name in PINS, 'explicit retained author required')
    path = ROOT / ('tools/' + name + '.py')
    row = _read(path)
    require(stat.S_IMODE(row[1][2]) == 0o644, 'retained author mode differs')
    program = selected_program(name, row[0])
    namespace = {'__file__': str(path), '__package__': 'tools',
                 '__name__': 'tools._native_continuation_' + name,
                 '_idempotent_write_required': write_required,
                 '_idempotent_mode_required': mode_required,
                 '_idempotent_finish': finish}
    try:
        # Every retained definition and import is compiled from the admitted
        # original file, without changing the imported module or its methods.
        exec(compile(program, str(path), 'exec', dont_inherit=True), namespace)
        namespace.update(overrides or {})
        yield namespace
    finally:
        require(_read(path) == row, 'retained author changed during publication')
        require(_own_source() == own, 'publication helper changed during execution')


def finish(build, directory):
    with _scope('generate_hia_cold_toolchain_build') as scope:
        return scope['Build'].finish(build, directory)


def encode_metadata(*arguments, **keywords):
    with _scope('generate_hia_cold_toolchain_build') as scope:
        return scope['encode_metadata'](*arguments, **keywords)


def build_plans(root=ROOT, *, release_format=None):
    with _scope('generate_hia_cold_source_bootstrap') as scope:
        return scope['build_plans'](root, release_format=release_format)


def construction_function(module, name, expected_pin, overrides=None):
    """The original selected construction, with a private complete finish."""
    _own_source()
    require(name == 'generate' and expected_pin == PINS['hia_front_word_c2_profile']
            and Path(module.__file__).resolve(strict=True)
                == ROOT / 'tools/hia_front_word_c2_profile.py',
            'complete original construction factory differs')
    require(type(overrides) is dict and set(overrides) == {'compose_authority', 'PROFILE', 'graph'},
            'original construction bindings differ')
    captured = dict(overrides)

    def generate(root=ROOT, entry=True):
        with _scope('hia_front_word_c2_profile', captured) as scope:
            return scope['generate'](root, entry=entry)
    return generate


def worker_edits(previous):
    """Append bounded selections after the retained catalog/NDU selections."""
    _own_source()
    require(type(previous) is tuple, 'retained Worker edit tuple required')
    return (*previous,
        ('command = [sys.executable, "-m", module]',
         'command = [sys.executable, "-m", "' + MODULE + '", "--module", module]', 1),
        ('legacy = [sys.executable, "-m", module, "--profile", "legacy-scheduler-64k-v1"]',
         'legacy = [sys.executable, "-m", "' + MODULE + '", "--module", module, '
         '"--profile", "legacy-scheduler-64k-v1"]', 1))


def preparation_edits(previous):
    """Retain every original step, deadline and terminal custody assertion."""
    _own_source()
    require(type(previous) is tuple, 'retained preparation edit tuple required')
    result = list(previous)
    for label, name, arguments in (
        ('release-stage-recipes', 'generate_hia_release_stage_recipes', '[]'),
        ('release-stage-recipes-check', 'generate_hia_release_stage_recipes', '["--check"]'),
        ('source-qualification-phases', 'generate_hia_common_source_phase_plans', '["--source", str(source)]'),
        ('source-qualification-phases-check', 'generate_hia_common_source_phase_plans', '["--source", str(source), "--check"]'),
    ):
        before = 'module(' + repr(label) + ', ' + repr('tools.' + name) + ', ' + arguments + ')'
        after = ('module(' + repr(label) + ', ' + repr(MODULE) + ', '
                 '["--module", ' + repr('tools.' + name) + '] + ' + arguments + ')')
        result.append((before, after, 1))
        if name == 'generate_hia_release_stage_recipes':
            current_label = 'current-compiler-release-bindings' + ('-check' if arguments != '[]' else '')
            current_arguments = '["--root", str(source)]' + (' + ["--write"]' if arguments == '[]' else '')
            explicit = ('module(' + repr(current_label) + ', '
                        + repr('tools.hia_current_shared_stage_binding') + ', ' + current_arguments + ')')
            result.append((after, after + '\n' + explicit, 1))
    result.extend((
        ('from tools.generate_hia_cold_toolchain_build import encode_metadata, phase_sources, AUTHORITY, RECIPE, POST_RECIPE, BUNDLE_RECIPE',
         'from tools.generate_hia_cold_toolchain_build import phase_sources, AUTHORITY, RECIPE, POST_RECIPE, BUNDLE_RECIPE\n'
         'from tools.hia_native_continuation_idempotent_author import encode_metadata, write_required as _idempotent_write_required', 1),
        ('from tools.generate_hia_cold_source_bootstrap import build_plans',
         'from tools.hia_native_continuation_idempotent_author import build_plans', 1),
        _text_edit('(source / "examples/hia_bootstrap" / (role + ".hepta"))', 'gate_text'),
        _byte_edit('(source / CONTRACT_PATH)', 'native_contract'),
    ))
    return tuple(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument('--module', choices=CLI_MODULES, required=True)
    args, remaining = parser.parse_known_args()
    arguments = sys.argv
    sys.argv = [args.module, *remaining]
    try:
        with _scope(args.module.removeprefix('tools.')) as scope:
            return scope['main']()
    finally:
        sys.argv = arguments


if __name__ == '__main__':
    # A -c owner can use run_module(..., run_name='__main__') without
    # registering this execution in sys.modules. In that case the registered
    # __main__ belongs to the owner. Run the checked author as a regular module
    # so every checked function owns the actual registered globals dictionary.
    if vars(sys.modules[__name__]) is globals():
        main()
    else:
        require(__spec__ is not None and __spec__.name == MODULE
                and __package__ == 'tools' and MODULE not in sys.modules,
                'fresh isolated author invocation required')
        from tools import hia_native_continuation_idempotent_author as author
        require(sys.modules.get(MODULE) is author
                and Path(author.__file__).resolve(strict=True) == ROOT / SELF
                and author.EXECUTED_SOURCE == EXECUTED_SOURCE,
                'author module does not match its launch source')
        author.main()
