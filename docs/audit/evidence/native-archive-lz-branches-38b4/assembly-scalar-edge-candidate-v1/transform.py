"""Unactivated author-only candidate; keep every resource predicate and diagnostic."""
def scalar_transfer_capability_guard(body):
    """Avoid three no-op capability walks after proving an edge wholly scalar.

    The complete value/type pass and the live-owner omission pass still run.
    Any resource argument keeps all original stamping, closure and join loops.
    Array cursors, diagnostics, writes and branch ordering stay inside those
    original loops. This does not alter admission limits or the cold plan.
    """
    transfer = next(node for node in body if node.name == 'transfer')
    introduced = {'edge_argument_type', 'edge_has_capabilities'}
    assert not introduced.intersection(n.id for n in ast.walk(transfer)
                                       if isinstance(n, ast.Name))
    loops = [node for node in transfer.body if isinstance(node, ast.While)
             and ast.unparse(node.test) == 'i < count(w, args)']
    assert len(loops) == 4
    first = loops[0]
    assert ast.unparse(first.body[0]) == 'name = definition(w, o, edge_argument)'
    check = first.body[1]
    assert isinstance(check, ast.If) and isinstance(check.test, ast.Compare)
    assert ast.unparse(check.test.left) == 'value_type(w, name)'
    assert len(check.test.ops) == 1 and isinstance(check.test.ops[0], ast.NotEq)
    assert ast.unparse(check.test.comparators[0]) == (
        'type_id(w, field(w, edge_parameter, ' + str(1 << KEYS.index('type')) + '))')
    # The existing type read remains at the same evaluation position. The
    # capability flag is updated only after the original type check succeeds.
    first.body.insert(1, ast.parse('edge_argument_type = value_type(w, name)').body[0])
    check.test.left = ast.Name(id='edge_argument_type', ctx=ast.Load())
    first.body.insert(3, ast.parse('if edge_argument_type > 12:\n    edge_has_capabilities = 1').body[0])
    position = transfer.body.index(first)
    transfer.body.insert(position, ast.parse('edge_has_capabilities = 0').body[0])
    for loop in loops[1:]:
        assert ast.unparse(loop.body[0]) == 'name = definition(w, o, edge_argument)'
        guard = loop.body[1]
        assert isinstance(guard, ast.If) and ast.unparse(guard.test) == 'value_type(w, name) > 12'
        assert not any(isinstance(node, (ast.Break, ast.Continue)) for node in ast.walk(loop))
        position = transfer.body.index(loop)
        transfer.body[position] = ast.If(
            test=ast.Compare(left=ast.Name(id='edge_has_capabilities', ctx=ast.Load()),
                             ops=[ast.NotEq()], comparators=[ast.Constant(value=0)]),
            body=[loop], orelse=[])
    return body
