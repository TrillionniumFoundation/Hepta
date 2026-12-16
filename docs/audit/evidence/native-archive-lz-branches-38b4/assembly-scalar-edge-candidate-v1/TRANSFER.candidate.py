def transfer(w: mutbuf, o: mutbuf, edge: u64, queue: u64, last: u64) -> u64:
    target = symbol(w, o, field(w, edge, 524288), 2, 0, 0)
    base = get(o, 32)
    target_block = get(o, base + target * 32)
    args = field(w, edge, 32768)
    params = field(w, target_block, 32)
    arg = child(w, args)
    while arg != 18446744073709551615:
        value(w, o, arg)
        if get(o, 0) != 0:
            return last
        arg = next_node(w, arg)
    i = 0
    edge_argument = child(w, args)
    edge_parameter = child(w, params)
    edge_has_capabilities = 0
    while i < count(w, args):
        name = definition(w, o, edge_argument)
        edge_argument_type = value_type(w, name)
        if edge_argument_type != type_id(w, field(w, edge_parameter, 16777216)):
            diagnostic_fixed(o, 4294967286, 1083)
            return last
        if edge_argument_type > 12:
            edge_has_capabilities = 1
        i = i + 1
        edge_argument = next_node(w, edge_argument)
        edge_parameter = next_node(w, edge_parameter)
    stamp = edge + 1
    i = 0
    edge_argument = child(w, args)
    edge_parameter = child(w, params)
    if edge_has_capabilities != 0:
        while i < count(w, args):
            name = definition(w, o, edge_argument)
            if value_type(w, name) > 12:
                at = rec(o, name)
                if get(o, at + 80) == stamp:
                    diagnostic_fixed(o, 4294967279, 1137)
                    return last
                put(o, at + 80, stamp)
                put(o, at + 88, definition(w, o, field(w, edge_parameter, 16)))
            i = i + 1
            edge_argument = next_node(w, edge_argument)
            edge_parameter = next_node(w, edge_parameter)
    i = 0
    while i < get(o, 64):
        name = live_item(o, i)
        if active(o, name) != 0 and cap(o, name, 32) == 0 and (get(o, rec(o, name) + 80) != stamp):
            diagnostic_fixed(o, 4294967279, 1188)
            return last
        i = i + 1
    i = 0
    edge_argument = child(w, args)
    if edge_has_capabilities != 0:
        while i < count(w, args):
            name = definition(w, o, edge_argument)
            if value_type(w, name) > 12:
                root = cap(o, name, 16)
                parent = cap(o, name, 24)
                if get(o, rec(o, root) + 80) != stamp:
                    diagnostic_fixed(o, 4294967288, 1233)
                    return last
                if parent != 18446744073709551615:
                    if get(o, rec(o, parent) + 80) != stamp:
                        diagnostic_fixed(o, 4294967288, 1233)
                        return last
            i = i + 1
            edge_argument = next_node(w, edge_argument)
    i = 0
    edge_argument = child(w, args)
    if edge_has_capabilities != 0:
        while i < count(w, args):
            name = definition(w, o, edge_argument)
            if value_type(w, name) > 12:
                root = cap(o, name, 16)
                parent = cap(o, name, 24)
                root = get(o, rec(o, root) + 88)
                if parent != 18446744073709551615:
                    parent = get(o, rec(o, parent) + 88)
                destination = get(o, rec(o, name) + 88)
                at = rec(o, destination)
                if get(o, base + target * 32 + 8) != 0:
                    if get(o, at + 48) != root or get(o, at + 56) != parent or get(o, at + 64) != cap(o, name, 32) or (get(o, at + 72) != cap(o, name, 40)):
                        diagnostic_fixed(o, 4294967288, 1290)
                        return last
                else:
                    put(o, at + 48, root)
                    put(o, at + 56, parent)
                    put(o, at + 64, cap(o, name, 32))
                    put(o, at + 72, cap(o, name, 40))
            i = i + 1
            edge_argument = next_node(w, edge_argument)
    if get(o, base + target * 32 + 8) == 0:
        put(o, base + target * 32 + 8, 1)
        put(o, queue + last * 8, target)
        last = last + 1
    return last
