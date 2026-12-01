"""HIA-owned public record reports and lazy generator continuations.

The Python file only authors source.  At runtime the compiled HIA table selects
every lookup, call, branch, iterator step, yield, dictionary field, and error
continuation.  Arbitrary CPython objects remain in the mechanical carrier.
"""
LITERALS = (
    'self', 'decode_internal_canonical', 'canonical_bytes', 'MAX_NODES',
    'MAX_DEPTH', 'max_nodes', 'max_depth', 'as_dict', 'document', 'exports',
    'frozenset', 'functions', 'all', 'params', 'returns', 'name', 'type', 'str',
    'SCALARS', 'verify_program', 'checked', 'core', 'original', 'structured_bytes',
    'input_sha256', 'sha256', 'schema', 'profile_for_schema', 'sorted',
    'scalar_entrypoints', 'core_sha256', 'input_schema', 'input_profile',
    'core_schema', 'core_profile', 'structured_elaboration_rechecked',
    'primitive_core_rechecked', 'source_ast_required', 'public_scalar_entrypoints',
    'data', 'profile', 'hepta.hia.program-verification.v1', 'ok',
    'program_sha256', 'normalization', 'normalization_report', 'WORD_BITS',
    'word_bits', 'len', 'functions_checked', 'sum', 'blocks', 'blocks_checked',
    'source_required', 'claims', 'typed_closed_ssa_checked',
    'linear_resources_and_loan_provenance_checked', 'whole_language_soundness_proved',
    'backend_refinement_proved', 'foreign_code_supported', 'escaping_loans_supported',
    'supports_feature', 'parameter_loan_returns', 'parameter_bound_loan_returns_supported',
    'concurrency_supported', 'nominal_products_and_enums_checked',
    'local_stored_loan_identity_checked', 'record_field_borrow_provenance_checked',
    'cooperative_task_protocol_checked', 'background_tasks_supported',
    'recursive_heap_adts_supported', 'recursive_chain', 'recursive_buffer_chains_supported',
    'preemptive_or_async_cancellation_supported', '.0', 'fn', 'p', 't', 'f',
    'generator raised StopIteration',
)
(GLOBAL, GET, ITEM, LITERAL, CONST, CALL0, CALL1, CALL2, DECODE,
 TRUTH, IS, ISNONE, CONTAINS, ITER, NEXT, COPY, MOVE, DROP, DICT, PUT,
 RET, YIELD, GENERATOR, FINISH, LOCAL, ERRMATCH, RAISECAUSE, RERAISE) = range(128, 156)

def program(mode):
    nodes = []
    def lit(name):
        return LITERALS.index(name)
    def node(op, a=0, b=0, c=0, d=0, yes=None, no=None, error=0):
        nodes.append([op, a, b, c, d, yes, no, error])
        return len(nodes)
    def jump(index, yes, no=None):
        nodes[index-1][5:7] = [yes, yes if no is None else no]
    def drops(*slots):
        for slot in slots:
            node(DROP, slot)
    def global_(name, out):
        node(GLOBAL, lit(name), 0, out)
    def get(obj, name, out):
        node(GET, obj, lit(name), out)
    def item(obj, name, out):
        node(ITEM, obj, lit(name), out)
    def local(slot, name):
        node(LOCAL, slot, lit(name))
    def constant(value, out):
        node(CONST, 0 if value is None else 1 if value is True else 2, 0, out)
    def flag(obj, out):
        get(obj, 'structured_bytes', 4)
        branch = node(ISNONE, 4)
        true = len(nodes) + 1
        drops(4)
        constant(False, out)
        done_true = len(nodes)
        false = len(nodes) + 1
        drops(4)
        constant(True, out)
        done = len(nodes) + 1
        jump(branch, true, false)
        jump(done_true, done)
    def dict_(out, entries):
        node(DICT, 0, 0, out)
        for key, slot in entries:
            node(PUT, out, lit(key), slot)
    def call_method(obj, name, out):
        get(obj, name, 4)
        node(CALL0, 4, 0, out)
        drops(4)
    def decode(obj, out, first):
        # LOAD_GLOBAL of the callable precedes all argument observations.
        global_('decode_internal_canonical', 4)
        get(obj, 'structured_bytes', first)
        global_('MAX_NODES', first+1)
        global_('MAX_DEPTH', first+2)
        node(DECODE, 4, first, out)
        drops(first+2, first+1, first, 4)

    if mode < 4:
        local(0, 'self')
    else:
        local(0, '.0')

    if mode == 0:
        global_('decode_internal_canonical', 4)
        get(0, 'canonical_bytes', 5)
        global_('MAX_NODES', 6)
        global_('MAX_DEPTH', 7)
        node(DECODE, 4, 5, 8)
        drops(7, 6, 5, 4)
        node(RET, 8, yes=0, no=0)

    elif mode == 1:
        call_method(0, 'as_dict', 5)
        local(5, 'document')
        node(LITERAL, lit('exports'), 0, 6)
        branch = node(CONTAINS, 5, 6)
        exported = len(nodes) + 1
        drops(6)
        global_('frozenset', 4)
        item(5, 'exports', 6)
        node(CALL1, 4, 6, 7)
        drops(6, 4)
        node(RET, 7, yes=0, no=0)
        inferred = len(nodes) + 1
        drops(6)
        global_('frozenset', 4)
        # MAKE_FUNCTION captures builtins before evaluating the outer iterable.
        node(GENERATOR, 4, 0, 10)
        item(5, 'functions', 6)
        node(ITER, 6, 0, 7)
        drops(6)
        node(CALL1, 10, 7, 8)
        drops(7, 10)
        node(CALL1, 4, 8, 9)
        drops(8, 4)
        node(RET, 9, yes=0, no=0)
        jump(branch, exported, inferred)

    elif mode == 2:
        global_('verify_program', 4)
        node(CALL1, 4, 0, 5)
        drops(4)
        local(5, 'checked')
        call_method(5, 'as_dict', 6)
        local(6, 'core')
        get(5, 'structured_bytes', 4)
        branch = node(ISNONE, 4)
        plain = len(nodes)+1
        drops(4)
        plain_end = node(COPY, 6, 0, 7)
        structured = len(nodes)+1
        drops(4)
        decode(5, 7, 8)
        joined = len(nodes)+1
        local(7, 'original')
        jump(branch, plain, structured)
        jump(plain_end, joined)
        get(5, 'input_sha256', 16)
        get(5, 'sha256', 17)
        item(7, 'schema', 18)
        global_('profile_for_schema', 4)
        item(7, 'schema', 8)
        node(CALL1, 4, 8, 19)
        drops(8, 4)
        item(6, 'schema', 20)
        global_('profile_for_schema', 4)
        item(6, 'schema', 8)
        node(CALL1, 4, 8, 21)
        drops(8, 4)
        flag(5, 22)
        constant(True, 23)
        constant(False, 24)
        global_('sorted', 4)
        get(5, 'scalar_entrypoints', 8)
        node(CALL1, 4, 8, 25)
        drops(8, 4)
        keys = ('input_sha256', 'core_sha256', 'input_schema', 'input_profile',
                'core_schema', 'core_profile', 'structured_elaboration_rechecked',
                'primitive_core_rechecked', 'source_ast_required', 'public_scalar_entrypoints')
        dict_(26, zip(keys, range(16, 26)))
        node(RET, 26, yes=0, no=0)

    elif mode == 3:
        global_('verify_program', 4)
        node(CALL1, 4, 0, 5)
        drops(4)
        local(5, 'checked')
        call_method(5, 'as_dict', 6)
        local(6, 'data')
        global_('profile_for_schema', 4)
        item(6, 'schema', 7)
        node(CALL1, 4, 7, 8)
        drops(7, 4)
        local(8, 'profile')
        node(LITERAL, lit('hepta.hia.program-verification.v1'), 0, 16)
        constant(True, 17)
        node(COPY, 8, 0, 18)
        get(5, 'sha256', 19)
        get(5, 'input_sha256', 20)
        get(5, 'normalization_report', 21)
        global_('WORD_BITS', 22)
        global_('len', 4)
        item(6, 'functions', 7)
        node(CALL1, 4, 7, 23)
        drops(7, 4)
        global_('sum', 4)
        node(GENERATOR, 7, 0, 11)
        item(6, 'functions', 7)
        node(ITER, 7, 0, 9)
        drops(7)
        node(CALL1, 11, 9, 10)
        drops(9, 11)
        node(CALL1, 4, 10, 24)
        drops(10, 4)
        constant(False, 25)
        for offset, value in enumerate((True, True, False, False, False, False)):
            constant(value, 32+offset)
        global_('supports_feature', 4)
        item(6, 'schema', 7)
        node(LITERAL, lit('parameter_loan_returns'), 0, 9)
        node(CALL2, 4, 7, 9, 38)
        drops(9, 7, 4)
        constant(False, 39)
        for out in range(40, 44):
            flag(5, out)
        constant(False, 44)
        constant(False, 45)
        global_('supports_feature', 4)
        item(6, 'schema', 7)
        node(LITERAL, lit('recursive_chain'), 0, 9)
        node(CALL2, 4, 7, 9, 46)
        drops(9, 7, 4)
        constant(False, 47)
        claims = ('typed_closed_ssa_checked', 'linear_resources_and_loan_provenance_checked',
                  'whole_language_soundness_proved', 'backend_refinement_proved',
                  'foreign_code_supported', 'escaping_loans_supported',
                  'parameter_bound_loan_returns_supported', 'concurrency_supported',
                  'nominal_products_and_enums_checked', 'local_stored_loan_identity_checked',
                  'record_field_borrow_provenance_checked', 'cooperative_task_protocol_checked',
                  'background_tasks_supported', 'recursive_heap_adts_supported',
                  'recursive_buffer_chains_supported', 'preemptive_or_async_cancellation_supported')
        dict_(48, zip(claims, range(32, 48)))
        node(MOVE, 48, 0, 26)
        keys = ('schema', 'ok', 'profile', 'program_sha256', 'input_sha256',
                'normalization', 'word_bits', 'functions_checked', 'blocks_checked',
                'source_required', 'claims')
        dict_(27, zip(keys, range(16, 27)))
        node(RET, 27, yes=0, no=0)

    elif mode == 4:
        again = node(NEXT, 0, 0, 4)
        body = len(nodes)+1
        local(4, 'fn')
        branches = []
        for field, generator_mode in (('params', 5), ('returns', 6)):
            global_('all', 5)
            node(GENERATOR, generator_mode, 0, 10)
            item(4, field, 6)
            node(ITER, 6, 0, 7)
            drops(6)
            node(CALL1, 10, 7, 8)
            drops(7, 10)
            node(CALL1, 5, 8, 9)
            drops(8, 5)
            selected = node(TRUTH, 9)
            accepted = len(nodes)+1
            drops(9)
            after_drop = len(nodes)
            rejected = len(nodes)+1
            node(DROP, 9, yes=again, no=again)
            following = len(nodes)+1
            jump(selected, accepted, rejected)
            jump(after_drop, following)
            branches.append(selected)
        item(4, 'name', 6)
        node(YIELD, 6, yes=again, no=again)
        done = node(FINISH, yes=0, no=0)
        jump(again, body, done)

    elif mode in (5, 6):
        again = node(NEXT, 0, 0, 4)
        body = len(nodes)+1
        local(4, 'p' if mode == 5 else 't')
        global_('type', 5)
        if mode == 5:
            item(4, 'type', 6)
        else:
            node(COPY, 4, 0, 6)
        node(CALL1, 5, 6, 7)
        drops(6, 5)
        global_('str', 8)
        branch = node(IS, 7, 8)
        scalar = len(nodes)+1
        drops(8, 7)
        if mode == 5:
            item(4, 'type', 5)
        else:
            node(COPY, 4, 0, 5)
        global_('SCALARS', 6)
        contained = node(CONTAINS, 6, 5)
        yes = len(nodes)+1
        drops(6, 5)
        constant(True, 7)
        node(YIELD, 7, yes=again, no=again)
        no = len(nodes)+1
        drops(6, 5)
        constant(False, 7)
        node(YIELD, 7, yes=again, no=again)
        other_type = len(nodes)+1
        drops(8, 7)
        constant(False, 7)
        node(YIELD, 7, yes=again, no=again)
        done = node(FINISH, yes=0, no=0)
        jump(again, body, done)
        jump(branch, scalar, other_type)
        jump(contained, yes, no)

    elif mode == 7:
        again = node(NEXT, 0, 0, 4)
        body = len(nodes)+1
        local(4, 'f')
        global_('len', 5)
        item(4, 'blocks', 6)
        node(CALL1, 5, 6, 7)
        drops(6, 5)
        node(YIELD, 7, yes=again, no=again)
        done = node(FINISH, yes=0, no=0)
        jump(again, body, done)
    elif mode == 9:
        # A thrown exception has already been normalized by CPython.  The
        # generator's started flag is a mechanical input in register 63.
        started = node(TRUTH, 63)
        catch = node(ERRMATCH)
        converted = node(RAISECAUSE, lit('generator raised StopIteration'), yes=0, no=0)
        reraised = node(RERAISE, yes=0, no=0)
        jump(started, catch, reraised)
        jump(catch, converted, reraised)
    else:
        raise ValueError(mode)

    if 4 <= mode < 8:
        before_catch = len(nodes)
        catch = node(ERRMATCH)
        converted = node(RAISECAUSE, lit('generator raised StopIteration'), yes=0, no=0)
        reraised = node(RERAISE, yes=0, no=0)
        jump(catch, converted, reraised)
        for row in nodes[:before_catch]:
            row[7] = catch
    for index, row in enumerate(nodes):
        if row[5] is None:
            row[5] = index+2
        if row[6] is None:
            row[6] = row[5]
        assert all(type(value) is int and 0 <= value <= 255 for value in row), row
    assert len(nodes) < 256
    return nodes


def protocol_source(family, code, programs, literals, literal_mode, transform_row=''):
    """Render independent object-effect wires with the same bounded encoding."""
    req = int.from_bytes(f'HIAV{code}Q01'.encode(), 'little')
    workspace = int.from_bytes(f'HIAV{code}W01'.encode(), 'little')
    effect = int.from_bytes(f'HIAV{code}E01'.encode(), 'little')
    literal = int.from_bytes(f'HIAV{code}L01'.encode(), 'little')
    src = f'''def {family}_policy(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=48 or length(o)<64 or word_load(s,0)!={req}:
        return 4294967295
    mode=word_load(s,8)
    feedback=word_load(s,16)
    value=word_load(s,24)
    version=word_load(s,32)
    query=word_load(s,40)
    if mode=={literal_mode}:
        if feedback!=0 or value!=0 or version!=0 or query>={len(literals)}:
            return 4294967295
        zero(o,64)
        word_store(o,0,{literal})
'''
    src += f'        return {family}_literal(query,o)\n'
    src += f'''    if mode>{max(*programs, literal_mode)} or feedback>2 or value>1 or (version!=12 and version!=14) or query!=0 or length(w)!=48:
        return 4294967295
    previous=word_load(w,8)
    node=1
    if word_load(w,0)==0:
        if previous!=0 or word_load(w,16)!=0 or word_load(w,24)!=0 or word_load(w,32)!=0 or word_load(w,40)!=0 or feedback!=0 or value!=0:
            return 4294967295
    else:
        if word_load(w,0)!={workspace} or word_load(w,16)!=mode or word_load(w,24)!=version or word_load(w,32)!=1 or word_load(w,40)!=0 or feedback==0:
            return 4294967295
        row={family}_lookup(mode,previous)
        if row==0:
            return 4294967295
        node=(row>>40)&255
        if value==0:
            node=(row>>48)&255
        if feedback==2:
            node=(row>>56)&255
            if node==0:
                word_store(w,32,3)
                return 2
    if node==0:
        word_store(w,32,2)
        return 0
    row={family}_lookup(mode,node)
    if row==0:
        return 4294967295
{transform_row}    zero(o,64)
    word_store(o,0,{effect})
    word_store(o,8,row&255)
    word_store(o,16,(row>>8)&255)
    word_store(o,24,(row>>16)&255)
    word_store(o,32,(row>>24)&255)
    word_store(o,40,(row>>32)&255)
    word_store(o,48,node)
    word_store(w,0,{workspace})
    word_store(w,8,node)
    word_store(w,16,mode)
    word_store(w,24,version)
    word_store(w,32,1)
    return 1
def {family}_lookup(mode:u64,node:u64) -> u64:
'''
    for mode in programs:
        src += f'    if mode=={mode}:\n        return {family}_table_{mode}(node)\n'
    src += '    return 0\n'
    for mode, rows in programs.items():
        src += f'def {family}_table_{mode}(node:u64) -> u64:\n'
        src += f'    if node==0 or node>{len(rows)}:\n        return 0\n'
        if len(rows) > 64:
            for start in range(0, len(rows), 64):
                src += f'    if node<={start+64}:\n        return {family}_rows_{mode}_{start}(node)\n'
            src += '    return 0\n'
            chunks = [(start, rows[start:start+64]) for start in range(0, len(rows), 64)]
        else:
            chunks = [(0, rows)]
        for start, chunk in chunks:
            if len(rows) > 64:
                src += f'def {family}_rows_{mode}_{start}(node:u64) -> u64:\n'
            src += '    shift=((node-1)&7)*8\n'
            for at in range(0, len(chunk), 8):
                group = chunk[at:at+8]
                terms = []
                for column in range(8):
                    values = [row[column] for row in group]
                    if len(set(values)) == 1:
                        term = str(values[0])
                    else:
                        packed = sum(value << (8*index) for index, value in enumerate(values))
                        term = f'(({packed}>>shift)&255)'
                    if term != '0':
                        terms.append(term if column == 0 else f'({term}<<{8*column})')
                src += f'    if node<={start+at+8}:\n        return {"|".join(terms)}\n'
            src += '    return 0\n'
    # The fixed B3 limits live SSA names in one function.  Dispatching bounded
    # literal batches keeps the policy within that original compiler profile.
    src += f'def {family}_literal(query:u64,o:mutbuf) -> u32:\n'
    for start in range(0, len(literals), 10):
        src += f'    if query<{start+10}:\n        return {family}_literal_{start}(query,o)\n'
    src += '    return 4294967295\n'
    for start in range(0, len(literals), 10):
        src += f'def {family}_literal_{start}(query:u64,o:mutbuf) -> u32:\n'
        for index in range(start, min(start+10, len(literals))):
            raw = literals[index].encode()
            assert len(raw) <= 48
            src += f'    if query=={index}:\n        word_store(o,8,{len(raw)})\n'
            for offset in range(0, len(raw), 8):
                src += f'        word_store(o,{16+offset},{int.from_bytes(raw[offset:offset+8], "little")})\n'
        src += '    return 3\n'
    return src


def source_program():
    return protocol_source('report', 'R', {mode: program(mode) for mode in (*range(8), 9)}, LITERALS, 8)
