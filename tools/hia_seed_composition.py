"""Compose independently parent-bound author transforms without shared edits.

Each transform must admit the same original source on its own. Composition
accepts only explicit, disjoint function replacements and disjoint new helpers.
No source guard, fallback, workspace bound, or instruction body is rewritten by
this utility.
"""
import ast
import copy


def compose_disjoint_functions(parent, *variants, changes):
    if len(variants) != len(changes) or not variants:
        raise ValueError('composition requires one reviewed change set per transform')

    def functions(text):
        tree = ast.parse(text)
        if any(not isinstance(node, ast.FunctionDef) for node in tree.body):
            raise ValueError('composition source contains a non-function')
        result = {node.name: node for node in tree.body}
        if len(result) != len(tree.body):
            raise ValueError('composition source contains duplicate functions')
        return tree, result

    original, before = functions(parent)
    replacements, helpers = {}, []
    occupied = set(before)
    for text, declared in zip(variants, changes, strict=True):
        _, after = functions(text)
        declared = set(declared)
        if not set(before) <= set(after):
            raise ValueError('composition transform removed an original function')
        actual = {name for name in before
                  if ast.dump(before[name]) != ast.dump(after[name])}
        if actual != declared or not actual:
            raise ValueError('composition transform differs from reviewed function changes')
        if set(replacements) & actual:
            raise ValueError('composition transforms overlap an original function')
        replacements.update({name: after[name] for name in actual})
        added = set(after) - set(before)
        if occupied & added:
            raise ValueError('composition transforms share a new helper')
        occupied.update(added)
        helpers.extend(node for name, node in after.items() if name in added)
    result = copy.deepcopy(original)
    result.body = [copy.deepcopy(replacements.get(node.name, node))
                   for node in original.body]
    result.body.extend(copy.deepcopy(helpers))
    return ast.unparse(ast.fix_missing_locations(result)) + '\n'
