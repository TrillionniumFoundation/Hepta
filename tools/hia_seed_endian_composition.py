"""Compose two independently pinned endian seed transformations.

Both authors consume the same complete word-read parent.  Neither author's
parent pin, fallback, helper, admission rule or budget changes.  Composition
replaces only edge from direct-edge and generate/instruction from private-
literal, then retains both helper groups.  Every projection checks the entire
combined tree before restoring anything, so an inverse cannot conceal damage.
"""
import ast
import copy
from hashlib import sha256
from pathlib import Path

from tools.hia_seed_direct_edges import direct_edge_program
from tools.hia_seed_private_literals import private_literal_program

PARENT_SHA256 = 'e864e868564e137a730290563c8d1ba090f426ada721602390a7a97962e933e1'
AUTHOR_PINS = {
    'hia_seed_direct_edges.py': '3434381043ea98e728f6fa2c7436d6729510f6394ecf4a14a87ee84c40762eab',
    'hia_seed_private_literals.py': '13d8bec02b0a33a02432767395b6e4219a2ed4ca4f155b10352eebe5258b2be1',
}
DIRECT_HELPERS = ('copy_injective_edge',)
PRIVATE_HELPERS = ('private_literal_list_has', 'private_literal_edge',
                   'private_literal_dead', 'private_shift_literal')
DIRECT_CHANGED = frozenset(('edge',))
PRIVATE_CHANGED = frozenset(('generate', 'instruction'))


def _text(tree):
    return ast.unparse(ast.fix_missing_locations(copy.deepcopy(tree))) + '\n'


def _functions(source, label):
    tree = ast.parse(source)
    if any(not isinstance(node, ast.FunctionDef) for node in tree.body):
        raise ValueError(label + ': non-function source')
    names = [node.name for node in tree.body]
    if len(names) != len(set(names)):
        raise ValueError(label + ': duplicate function')
    if _text(tree) != source:
        raise ValueError(label + ': noncanonical complete source')
    return tree, {node.name: node for node in tree.body}


def _same(left, right):
    return ast.dump(left) == ast.dump(right)


def _authors():
    for name, expected in AUTHOR_PINS.items():
        source = Path(__file__).with_name(name)
        if source.is_symlink() or sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError('original endian author source differs: ' + name)


def _single(parent, source, changed, helpers, label):
    before, old = parent
    tree, functions = _functions(source, label)
    if list(functions) != list(old) + list(helpers):
        raise ValueError(label + ': complete function inventory differs')
    actual = {name for name in old if not _same(old[name], functions[name])}
    if actual != changed:
        raise ValueError(label + ': changed function scope differs')
    inverse = copy.deepcopy(tree)
    inverse.body = inverse.body[:-len(helpers)]
    for index, node in enumerate(inverse.body):
        if node.name in changed:
            inverse.body[index] = copy.deepcopy(old[node.name])
    if not _same(inverse, before):
        raise ValueError(label + ': complete original inverse differs')
    return tree, functions


def _layers(parent):
    if sha256(parent.encode()).hexdigest() != PARENT_SHA256:
        raise ValueError('fixed endian composition parent differs')
    _authors()
    original = _functions(parent, 'parent')
    if not (DIRECT_CHANGED | PRIVATE_CHANGED) <= original[1].keys():
        raise ValueError('endian composition parent is missing a target function')
    if DIRECT_CHANGED & PRIVATE_CHANGED:
        raise ValueError('endian composition target functions overlap')
    direct = direct_edge_program(parent, profile='endian-shift')
    private = private_literal_program(parent)
    a = _single(original, direct, DIRECT_CHANGED, DIRECT_HELPERS, 'direct-edge')
    b = _single(original, private, PRIVATE_CHANGED, PRIVATE_HELPERS, 'private-literal')
    return original, a, b, direct, private


def _combined(layers):
    original, direct, private, _, _ = layers
    tree = copy.deepcopy(original[0])
    for index, node in enumerate(tree.body):
        if node.name in DIRECT_CHANGED:
            tree.body[index] = copy.deepcopy(direct[1][node.name])
        elif node.name in PRIVATE_CHANGED:
            tree.body[index] = copy.deepcopy(private[1][node.name])
    tree.body.extend(copy.deepcopy(direct[1][name]) for name in DIRECT_HELPERS)
    tree.body.extend(copy.deepcopy(private[1][name]) for name in PRIVATE_HELPERS)
    return tree


def _inverse_outputs(parent, source, layers):
    original, direct, private, direct_text, private_text = layers
    actual, functions = _functions(source, 'composition')
    expected = _combined(layers)
    expected_functions = {node.name: node for node in expected.body}
    if list(functions) != list(expected_functions):
        raise ValueError('endian composition complete function inventory differs')
    # Validate every target and helper, as well as every retained original body,
    # before inverse restoration could discard a modified target or helper.
    for name, node in functions.items():
        if not _same(node, expected_functions[name]):
            raise ValueError('endian composition function differs: ' + name)
    if not _same(actual, expected):
        raise ValueError('endian composition complete module differs')

    a = copy.deepcopy(actual)
    a.body = a.body[:-len(PRIVATE_HELPERS)]
    for index, node in enumerate(a.body):
        if node.name in PRIVATE_CHANGED:
            a.body[index] = copy.deepcopy(original[1][node.name])
    if not _same(a, direct[0]) or _text(a) != direct_text:
        raise ValueError('endian composition full direct-edge inverse differs')

    b = copy.deepcopy(actual)
    b.body = [node for node in b.body if node.name not in DIRECT_HELPERS]
    for index, node in enumerate(b.body):
        if node.name in DIRECT_CHANGED:
            b.body[index] = copy.deepcopy(original[1][node.name])
    if not _same(b, private[0]) or _text(b) != private_text:
        raise ValueError('endian composition full private-literal inverse differs')

    p = copy.deepcopy(a)
    p.body = p.body[:-len(DIRECT_HELPERS)]
    for index, node in enumerate(p.body):
        if node.name in DIRECT_CHANGED:
            p.body[index] = copy.deepcopy(original[1][node.name])
    if not _same(p, original[0]) or _text(p) != parent:
        raise ValueError('endian composition full parent inverse differs')
    return {'parent': _text(p), 'direct-edge': _text(a),
            'private-literal': _text(b)}


def composition_program(parent):
    layers = _layers(parent)
    source = _text(_combined(layers))
    _inverse_outputs(parent, source, layers)
    return source


def inverse_outputs(parent, source):
    """Return complete originals only after authenticating the entire product."""
    return _inverse_outputs(parent, source, _layers(parent))
