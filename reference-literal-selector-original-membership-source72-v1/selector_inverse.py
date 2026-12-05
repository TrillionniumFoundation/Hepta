"""Pure AST proof for the literal selector; no runtime values are evaluated."""
import ast
import copy


def _ast_bytes(nodes):
    return ast.dump(ast.Module(body=nodes, type_ignores=[]), include_attributes=False).encode()


def _linear_operation_tree(tree):
    """Prove every exact-string class, then restore the full original chain."""
    tree = copy.deepcopy(tree)
    candidates = [node for node in tree.body if isinstance(node, ast.If)
                  and ast.unparse(node.test).startswith("self.scalar_reference is not None")]
    if len(candidates) != 1:
        raise ValueError('the ordinary selector native prefix changed')
    native = candidates[0]
    if len(native.orelse) != 1 or not isinstance(native.orelse[0], ast.If):
        raise ValueError('the ordinary selector package prefix changed')
    package = native.orelse[0]
    if ast.unparse(package.test) != 'package_scalar is not None':
        raise ValueError('the ordinary selector package predicate changed')
    if len(package.orelse) != 1 or not isinstance(package.orelse[0], ast.If):
        raise ValueError('the ordinary selector constant prefix changed')
    constant = package.orelse[0]
    if ast.unparse(constant.test) != "op == 'const'":
        raise ValueError('the ordinary selector constant predicate changed')
    if len(constant.orelse) != 1 or not isinstance(constant.orelse[0], ast.If):
        raise ValueError('the ordinary selector guard changed')
    ordinary = constant.orelse[0]
    guard = ast.parse("().__class__.__class__(op) is ''.__class__", mode='eval').body
    if ast.dump(ordinary.test, include_attributes=False) != ast.dump(guard, include_attributes=False):
        raise ValueError('the ordinary selector literal type guard changed')
    if len(ordinary.orelse) != 1 or not isinstance(ordinary.orelse[0], ast.If):
        raise ValueError('the complete foreign selector fallback changed')

    branches = []
    node = ordinary.orelse[0]
    while ast.unparse(node.test) != 'op in WORD_LOADS or op in WORD_STORES':
        branches.append(node)
        if len(node.orelse) != 1 or not isinstance(node.orelse[0], ast.If):
            raise ValueError('the dynamic word-map tail is missing')
        node = node.orelse[0]
    word_tail = node
    if len(branches) != 23:
        raise ValueError('the fixed pre-word opcode group count changed')

    keys, prefix_group = {}, None
    for index, branch in enumerate(branches):
        test = branch.test
        if ast.unparse(test) == "op.startswith('compare.')":
            if prefix_group is not None:
                raise ValueError('duplicate comparison prefix group')
            prefix_group = index
            names = {'compare.eq', 'compare.ne', 'compare.lt',
                     'compare.le', 'compare.gt', 'compare.ge'}
        elif (isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
              and isinstance(test.left, ast.Name) and test.left.id == 'op'):
            value = test.comparators[0]
            if isinstance(test.ops[0], ast.Eq) and isinstance(value, ast.Constant) and type(value.value) is str:
                names = {value.value}
            elif isinstance(test.ops[0], ast.In):
                if isinstance(value, ast.IfExp):
                    if ast.dump(value.test, include_attributes=False) != ast.dump(guard, include_attributes=False):
                        raise ValueError('the original foreign membership guard changed')
                    value = value.body
                if (not isinstance(value, ast.Set) or not value.elts
                        or any(not isinstance(item, ast.Constant) or type(item.value) is not str for item in value.elts)):
                    raise ValueError('the original ordinary membership set changed')
                names = {item.value for item in value.elts}
                if len(names) != len(value.elts):
                    raise ValueError('duplicate original ordinary opcode')
            else:
                raise ValueError('unsupported original ordinary selector predicate')
        else:
            raise ValueError('unsupported original ordinary selector predicate')
        keys[index] = names
    if prefix_group is None:
        raise ValueError('the complete comparison prefix group is missing')
    all_names = set().union(*keys.values())
    if sum(map(len, keys.values())) != len(all_names):
        raise ValueError('ordinary opcode groups overlap')
    if any(name.startswith('compare.') for index, names in keys.items()
           if index != prefix_group for name in names):
        raise ValueError('a finite group shadows the original comparison prefix')
    bodies = [_ast_bytes(branch.body) for branch in branches] + [_ast_bytes([word_tail])]
    if len(set(bodies)) != len(bodies):
        raise ValueError('ambiguous ordinary selector body identity')

    def inspect(statements):
        body = _ast_bytes(statements)
        if body in bodies:
            return ('leaf', bodies.index(body))
        if len(statements) != 1 or not isinstance(statements[0], ast.If):
            raise ValueError('ordinary selector added a statement or changed an original body')
        branch = statements[0]
        test = branch.test
        if ast.unparse(test) == "op.startswith('compare.')":
            predicate = ('prefix',)
        elif (isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
              and isinstance(test.ops[0], ast.In)
              and isinstance(test.left, ast.Name) and test.left.id == 'op'
              and isinstance(test.comparators[0], ast.Set)):
            items = test.comparators[0].elts
            if (not items or any(not isinstance(item, ast.Constant) or type(item.value) is not str
                                 for item in items)):
                raise ValueError('ordinary selector membership is not a literal string set')
            names = {item.value for item in items}
            if len(names) != len(items) or not names <= all_names:
                raise ValueError('ordinary selector membership escapes the original finite groups')
            predicate = ('members', frozenset(names))
        else:
            raise ValueError('ordinary selector added a dynamic predicate')
        return ('choice', predicate, inspect(branch.body), inspect(branch.orelse))

    selection = inspect(ordinary.body)

    def select(path, name, unknown_prefix=False):
        if path[0] == 'leaf':
            return path[1]
        predicate = path[1]
        hit = (unknown_prefix if name is None else name.startswith('compare.')) if predicate[0] == 'prefix' else name in predicate[1]
        return select(path[2] if hit else path[3], name, unknown_prefix)

    for index, names in keys.items():
        if any(select(selection, name) != index for name in names):
            raise ValueError('ordinary selector changes an exact opcode priority or body')
    # Every exact string is one finite name, a remaining compare.* string,
    # or a remaining non-comparison string. No selector reads anything else.
    if select(selection, None, True) != prefix_group:
        raise ValueError('ordinary selector changes an unknown comparison opcode')
    if select(selection, None, False) != len(branches):
        raise ValueError('ordinary selector changes the live word-map or unknown tail')
    constant.orelse = ordinary.orelse
    return tree
