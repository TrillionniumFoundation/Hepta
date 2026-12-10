"""Select the complete generation observers through the reviewed bridge inverse.

The two original command paths dispatch here. Their complete previous buffers,
all retained control bodies, physical captures and 240-second child budgets are
preserved. Historical files exist only in the original private data fixtures.
This checkout-only observer adds no installed or native authority member.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path

from tools import hia_generation_source_derivation as generation
from tools import qualify_hia_generation_source_derivation as qualifier
from tools import hia_background_bridge_successor as bridge
from tools import hia_generation_composite_prepare as syntax

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_background_bridge_generation_derivation.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin = generation.require, generation.pin
ORIGINAL_SOURCES = {
    generation.SELF: (19755, '305aff9fe1f1abbbaf818e37ba2be0bbb526eb61ea9e11ce5d3783101bdc05db'),
    qualifier.SELF: (5782, '04eba8deccae226c629aa83412064a82297f8992bdb96924b79ab5874eb3cc7b'),
}
ORIGINAL_ENTRY = b"if __name__ == '__main__':\n    main()\n"
SELECTED_ENTRIES = {
    generation.SELF: b"if __name__ == '__main__':\n"
        b"    from tools.hia_background_bridge_generation_derivation import generation_main\n"
        b"    generation_main()\n",
    qualifier.SELF: b"if __name__ == '__main__':\n"
        b"    from tools.hia_background_bridge_generation_derivation import qualifier_main\n"
        b"    qualifier_main()\n",
}
FIXTURE_AUTHORS = (
    'tools/generate_hia_background_optimizer_bridge_paths.py',
    'tools/generate_hia_background_optimizer_bridge_paths_packer.py',
    'tools/hia_background_optimizer_bridge_paths_bridge.S',
)
WORKFLOW = generation.WORKFLOW
WORKFLOW_PIN = (36800, 'e43df62ddeac7463c790419f873aabd3c4c7b5cbc35cdffc964cadfa350204fa')
WORKFLOW_WATCHES = (
    SELF, 'tools/qualify_hia_background_bridge_generation_controls.py',
    'tests/test_hia_background_bridge_generation_derivation.py',
    'tests/test_hia_background_bridge_generation_controls.py',
    'tools/hia_background_bridge_source_derivation.py',
    'tools/hia_background_bridge_native_prepare.py',
    'tools/hia_background_bridge_prepare.py', bridge.SELF, bridge.PROFILE,
    'tests/test_hia_background_bridge_successor.py',
    'tests/hia_background_bridge_predecessor_controls.py',
    *bridge.NATIVE_SOURCES, *bridge.AUTHORS,
)


def workflow_edits():
    marker = b"      - 'tools/qualify_hia_generation_source_derivation.py'\n"
    added = b''.join(("      - '" + name + "'\n").encode() for name in WORKFLOW_WATCHES)
    command = b'          python -I -B tools/hia_generation_source_derivation.py retained-controls '
    historical = (
        b'          python -I -B tools/qualify_hia_background_bridge_generation_controls.py '
        b'--source "$GITHUB_WORKSPACE" --output "$HIA_DERIVATION/generation-source-predecessor-controls" '
        b'2>&1 | tee "$HIA_DERIVATION/generation-source-predecessor-controls.log"\n')
    return (
        (marker, marker + added, 1),
        (b'tests.test_hia_generation_source_derivation tests.test_hia_generation_composite_successor',
         b'tests.test_hia_background_bridge_generation_derivation '
         b'tests.test_hia_background_bridge_generation_controls tests.test_hia_background_bridge_successor', 1),
        (command, historical + command, 1),
        (b'python -I -B tools/hia_generation_native_prepare.py ',
         b'python -I -B tools/hia_background_bridge_native_prepare.py '
         b'--background-bridge-profile background-full-u64-error-length-v1 ', 1),
        (b'from tools.hia_generation_source_derivation import validate_preparation_selection',
         b'from tools.hia_background_bridge_source_derivation import validate_preparation_selection', 2),
    )


def choose_workflow(before):
    require(type(before) is bytes and generation.current.pin(before) == WORKFLOW_PIN,
            'complete original generation workflow differs')
    require(all(("      - '" + name + "'\n").encode() not in before
                for name in WORKFLOW_WATCHES), 'bridge workflow watch is already registered')
    edits = workflow_edits()
    raw = before
    for old, new, count in edits:
        require(raw.count(old) == count, 'bridge workflow selection anchor differs')
        raw = raw.replace(old, new)
    restored = raw
    for old, new, count in reversed(edits):
        require(restored.count(new) == count, 'bridge workflow inverse anchor differs')
        restored = restored.replace(new, old)
    require(restored == before, 'complete bridge workflow inverse differs')
    return raw


def workflow_predecessor(raw):
    require(type(raw) is bytes, 'complete bridge workflow bytes required')
    if generation.current.pin(raw) == WORKFLOW_PIN:
        return raw
    before = raw
    for old, new, count in reversed(workflow_edits()):
        require(before.count(new) == count, 'bridge workflow inverse anchor differs')
        before = before.replace(new, old)
    require(generation.current.pin(before) == WORKFLOW_PIN and choose_workflow(before) == raw,
            'complete bridge workflow predecessor or forward replay differs')
    return before


def retained_generation_workflow(raw, *, profile):
    return generation.workflow_predecessor(workflow_predecessor(raw), profile=profile)


def source_predecessor(name, raw):
    """Recover a whole pinned observer; no original function is edited."""
    require(name in ORIGINAL_SOURCES and type(raw) is bytes,
            'registered complete generation observer required')
    if generation.current.pin(raw) == ORIGINAL_SOURCES[name]:
        return raw
    selected = SELECTED_ENTRIES[name]
    require(raw.endswith(selected) and raw.count(selected) == 1,
            'generation observer command selection differs: ' + name)
    before = raw[:-len(selected)] + ORIGINAL_ENTRY
    require(generation.current.pin(before) == ORIGINAL_SOURCES[name]
            and before.count(ORIGINAL_ENTRY) == 1
            and before[:-len(ORIGINAL_ENTRY)] + selected == raw,
            'complete generation observer inverse or forward replay differs: ' + name)
    return before


def retained_function(module, name, read, overrides=None):
    """Compile one unchanged original function in a private namespace."""
    raw = read(module.SELF)
    require(raw == module.EXECUTED_SOURCE,
            'generation observer imported another physical source: ' + module.SELF)
    before = source_predecessor(module.SELF, raw)
    nodes = [node for node in ast.parse(before).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(nodes) == 1, 'complete original generation function inventory differs')
    scope = dict(vars(module), EXECUTED_SOURCE=before)
    scope.update({} if overrides is None else overrides)
    tree = ast.Module(body=nodes, type_ignores=[])
    exec(compile(tree, '<retained-generation-observer>', 'exec'), scope)
    return scope[name]


def context(root, read):
    """Validate actual files first, then expose separately named predecessors."""
    root = Path(root)
    require(root.resolve(strict=True) == ROOT and read(SELF) == EXECUTED_SOURCE,
            'bridge generation selector imported another physical source')
    originals = {}
    for module in (generation, qualifier):
        raw = read(module.SELF)
        require(Path(module.__file__).resolve() == root / module.SELF
                and raw == module.EXECUTED_SOURCE
                and raw.endswith(SELECTED_ENTRIES[module.SELF]),
                'bridge generation command is not the actual selected source')
        originals[module.SELF] = source_predecessor(module.SELF, raw)
    selected = bridge.load_profile(root, read=read)
    previous = bridge.predecessors(read, profile=selected)
    require(len(previous) == 9 and not set(previous).intersection(originals),
            'complete bridge predecessor domain differs')
    originals.update(previous)
    physical_workflow = read(WORKFLOW)
    originals[WORKFLOW] = workflow_predecessor(physical_workflow)
    require(choose_workflow(originals[WORKFLOW]) == physical_workflow,
            'bridge generation workflow did not select the complete current gates')

    def retained(name):
        physical = read(name)
        return originals.get(name, physical)

    load = retained_function(generation, 'load_profile', read)
    profile = load(root, read=retained)
    return profile, selected, retained, previous


def load_profile(root=ROOT, *, read=None):
    read = (lambda name: (Path(root) / name).read_bytes()) if read is None else read
    return context(root, read)[0]


def capture_selection(capture):
    result = context(capture.root, capture.read)
    capture.verify()
    return result


def generation_predecessors(capture):
    _, _, retained, _ = capture_selection(capture)
    result = generation.composite.predecessors(retained)
    require(set(result) == set(generation.CURRENT_PRODUCTS),
            'complete four-source generation predecessor domain differs')
    capture.verify()
    return result


def bridge_fixture_predecessors(capture):
    _, _, _, previous = capture_selection(capture)
    result = {name: raw for name, raw in previous.items()
              if name not in generation.CURRENT_PRODUCTS}
    require(len(result) == 6, 'complete six-source bridge fixture supplement differs')
    return result


def catalog_predecessors(capture):
    previous = generation_predecessors(capture)
    return {name: previous[name] for name in qualifier.CATALOGS}


def write_fixture(capture, replacements, destination):
    """Retain the whole original writer over its exact three missing inputs."""
    _, _, _, previous = capture_selection(capture)
    names = set(qualifier.previous.fixture_names(capture))
    require(set(previous).difference(names) == set(FIXTURE_AUTHORS),
            'bridge fixture dependency supplement changed')
    names.update(FIXTURE_AUTHORS)

    def fixture_names(owner):
        require(owner is capture, 'bridge fixture physical capture owner changed')
        return sorted(names)

    original = generation.current.current.service.retained_function(
        qualifier.previous, 'write_fixture', generation.OLD_QUALIFIER_PIN,
        {'fixture_names': fixture_names})
    return original(capture, replacements, destination)


def write_retained_fixture(capture, replacements, destination):
    tree = selected_function(capture.read(generation.SELF), generation, 'write_retained_fixture')
    scope = dict(vars(generation), write_fixture=write_fixture)
    exec(compile(ast.fix_missing_locations(tree), '<bridge-generation-fixture-writer>', 'exec'), scope)
    return scope['write_retained_fixture'](capture, replacements, destination)


def selected_function(raw, module, name):
    """The exact inverse recovers every original statement and child budget."""
    if module is generation:
        before = source_predecessor(generation.SELF, raw)
        require(name in ('retained_controls', 'write_retained_fixture'),
                'unknown bridge generation control selection')
        nodes = [node for node in ast.parse(before).body
                 if isinstance(node, ast.FunctionDef) and node.name == name]
        require(len(nodes) == 1, 'complete original generation control function differs')
        original = ast.Module(body=nodes, type_ignores=[])
        edits = (
            ('replacements = composite.predecessors(capture.read)',
             'replacements = generation_predecessors(capture)'),
            ('replacements[WORKFLOW] = workflow_predecessor(capture.read(WORKFLOW), profile=profile)',
             'replacements.update(bridge_fixture_predecessors(capture))\n'
             'replacements[WORKFLOW] = workflow_predecessor(capture.read(WORKFLOW), profile=profile)'),
        ) if name == 'retained_controls' else ((
            'records = previous.write_fixture(capture, replacements, destination)',
            'records = write_fixture(capture, replacements, destination)'),)
    else:
        require(module is qualifier and name == 'current_inputs',
                'unknown bridge generation qualification selection')
        original = qualifier.selected_function(raw, name)
        edits = (
            ('from tools import hia_generation_composite_prepare as background',
             'from tools import hia_background_bridge_prepare as background'),
            ('native = background.prepare(root)',
             "native = background.prepare(root)['retained_preparation']"),
            ('replacements.update(_generation_catalog_predecessors(capture))',
             'replacements.update(_generation_catalog_predecessors(capture))\n'
             'replacements.update(bridge_fixture_predecessors(capture))'),
        )
    selected = deepcopy(original)
    parsed = [(ast.parse(before).body, ast.parse(after).body) for before, after in edits]
    for before, after in parsed:
        syntax.replace(selected, before, after)
    restored = deepcopy(selected)
    for before, after in reversed(parsed):
        syntax.replace(restored, after, before)
    require(syntax.dump(restored) == syntax.dump(original),
            'complete original generation qualification AST inverse differs')
    return selected


def _record(capture, selected):
    return {
        'profile': pin(capture.read(bridge.PROFILE)),
        'observer_predecessors': {name: {
            'physical': pin(capture.read(name)),
            'historical': dict(zip(('bytes', 'sha256'), expected))}
            for name, expected in ORIGINAL_SOURCES.items()},
        'workflow_predecessor': {'physical': pin(capture.read(WORKFLOW)),
                                 'historical': pin(workflow_predecessor(capture.read(WORKFLOW)))},
        'actual_bridge_inputs': {name: pin(capture.read(name))
                                for name in bridge.predecessors(capture.read, profile=selected)},
        'complete_original_function_inverse_verified': True,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }


def retained_controls(source, output):
    capture = generation.previous.PhysicalInputs(source)
    profile, selected, _, _ = capture_selection(capture)
    tree = selected_function(capture.read(generation.SELF), generation, 'retained_controls')
    scope = dict(vars(generation))
    scope.update(load_profile=load_profile, generation_predecessors=generation_predecessors,
                 bridge_fixture_predecessors=bridge_fixture_predecessors,
                 workflow_predecessor=retained_generation_workflow,
                 write_retained_fixture=write_retained_fixture)
    exec(compile(ast.fix_missing_locations(tree), '<bridge-generation-retained-controls>', 'exec'), scope)
    try:
        record = scope['retained_controls'](source, output)
        record['background_bridge_source_successor'] = _record(capture, selected)
    finally:
        current = capture_selection(capture)
        require(current[0] == profile and current[1] == selected,
                'bridge generation selection changed during retained controls')
        capture.verify()
    (Path(output) / 'report.json').write_bytes(generation.canonical(record))
    return record


def current_inputs(capture):
    profile, selected, _, _ = capture_selection(capture)
    raw = capture.read('tools/qualify_hia_current_source_derivation.py')
    tree = selected_function(raw, qualifier, 'current_inputs')

    def workflow_predecessor(physical, *, profile):
        prior = retained_generation_workflow(physical, profile=generation_profile)
        return qualifier.previous.workflow_predecessor(prior, profile=profile)

    generation_profile = deepcopy(profile)
    scope = dict(vars(qualifier.previous))
    scope.update(workflow_predecessor=workflow_predecessor,
                 _generation_catalog_predecessors=catalog_predecessors,
                 bridge_fixture_predecessors=bridge_fixture_predecessors)
    exec(compile(ast.fix_missing_locations(tree), '<bridge-generation-current-inputs>', 'exec'), scope)
    try:
        replacements, record = scope['current_inputs'](capture)
        require(set(qualifier.CATALOGS) <= set(replacements),
                'complete generation catalog predecessors were omitted')
        record = dict(record, background_bridge_source_successor=_record(capture, selected))
        return replacements, record
    finally:
        current = capture_selection(capture)
        require(current[0] == profile and current[1] == selected,
                'bridge generation selection changed during current input capture')
        capture.verify()


def qualify(source, output):
    capture = qualifier.previous.PhysicalInputs(source)
    profile, selected, _, _ = capture_selection(capture)
    raw = capture.read('tools/qualify_hia_current_source_derivation.py')
    tree = qualifier.selected_function(raw, 'qualify')
    scope = dict(vars(qualifier.previous))
    scope.update(current_inputs=current_inputs, _generation_source_selection=capture_selection,
                 write_fixture=write_fixture)
    exec(compile(ast.fix_missing_locations(tree), '<bridge-generation-qualification>', 'exec'), scope)
    try:
        return scope['qualify'](source, output)
    finally:
        current = capture_selection(capture)
        require(current[0] == profile and current[1] == selected,
                'bridge generation selection changed during complete qualification')
        capture.verify()


def generation_main():
    from tools import hia_background_bridge_source_derivation as products
    read = lambda name: (ROOT / name).read_bytes()
    return retained_function(generation, 'main', read,
        {'retained_controls': retained_controls, 'capture_products': products.capture_products})()


def qualifier_main():
    read = lambda name: (ROOT / name).read_bytes()
    return retained_function(qualifier, 'main', read, {'qualify': qualify})()
