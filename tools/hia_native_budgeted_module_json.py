"""HIA-owned JSON requests for the unchanged budgeted complete-Core frontend.

This authoring fragment is composed into the native whole-Core projector.
The projector owns admission of its explicit partition, all function/index
tables, import order, export order and public-root membership. These routines
only serialize those checked relations and complete original function bodies.
The retained budgeted frontend, object producer and complete Core checks still
apply; JSON serialization does not establish an execution permission or proof.

The arena is the existing 56-byte JSON node layout. Native render_fragment
serializes a complete canonical subtree. No Python JSON parser, encoder or
function-body materializer is part of the resulting HIA program.
"""
from __future__ import annotations


LITERALS = {
    "nb_core_open": '{"core":{',
    "nb_exports_open": '"exports":[',
    "nb_functions_open": '"functions":[',
    "nb_core_module": '],"module":',
    "nb_core_schema": ',"schema":',
    "nb_core_version": '"hepta.hia.program.v9"',
    "nb_outer_exports": '},"exports":[',
    "nb_outer_imports": '],"imports":[',
    "nb_request_schema": '],"schema":',
    "nb_request_version": '"hepta.hia.bp-json.v1"',
    "nb_alias_open": '{"alias":',
    "nb_effects": ',"effects":',
    "nb_import_module": ',"module":',
    "nb_params": ',"params":[',
    "nb_returns": '],"returns":',
    "nb_symbol": ',"symbol":',
    "nb_local_open": '{"local":',
}


SOURCE = r'''
def nb_emit_request(s:readbuf, o:mutbuf, w:mutbuf, mi:u64) -> u64:
    definitions = nb_definition_count(w, mi)
    imports = nb_import_count(w, mi)
    exports = nb_export_count(w, mi)
    public = nb_public_in_module(w, mi)
    if definitions == 0 or definitions + imports > 128 or exports > 128 or public > 1:
        return 0
    emit(o, w, L_nb_core_open)
    if public != 0:
        emit(o, w, L_nb_exports_open)
        if nb_emit_name(o, w, nb_public_name(w)) == 0:
            return 0
        append_byte(o, w, 93)
        append_byte(o, w, 44)
    emit(o, w, L_nb_functions_open)
    i = 0
    while i < definitions:
        fn = nb_definition_node(w, mi, i)
        if kind(w, fn) != 6:
            return 0
        if i != 0:
            append_byte(o, w, 44)
        render_fragment(s, o, w, fn)
        i = i + 1
    emit(o, w, L_nb_core_module)
    if nb_emit_name(o, w, nb_module_name(w, mi)) == 0:
        return 0
    emit(o, w, L_nb_core_schema)
    emit(o, w, L_nb_core_version)
    emit(o, w, L_nb_outer_exports)
    i = 0
    while i < exports:
        if i != 0:
            append_byte(o, w, 44)
        if nb_emit_export(o, w, nb_export_node(w, mi, i)) == 0:
            return 0
        i = i + 1
    emit(o, w, L_nb_outer_imports)
    i = 0
    while i < imports:
        if i != 0:
            append_byte(o, w, 44)
        if nb_emit_import(s, o, w, mi, i) == 0:
            return 0
        i = i + 1
    emit(o, w, L_nb_request_schema)
    emit(o, w, L_nb_request_version)
    append_byte(o, w, 125)
    return choose(get(w, 48) == 0, 1, 0)

def nb_emit_import(s:readbuf, o:mutbuf, w:mutbuf, mi:u64, ii:u64) -> u64:
    fn = nb_import_node(w, mi, ii)
    if kind(w, fn) != 6:
        return 0
    name = field(w, fn, K_name)
    params = field(w, fn, K_params)
    effects = field(w, fn, K_effects)
    returns = field(w, fn, K_returns)
    if kind(w, params) != 5 or count(w, params) == 0 or count(w, params) > 16:
        return 0
    if kind(w, effects) != 5 or kind(w, returns) != 5 or count(w, returns) != 1:
        return 0
    emit(o, w, L_nb_alias_open)
    if nb_emit_name(o, w, name) == 0:
        return 0
    emit(o, w, L_nb_effects)
    render_fragment(s, o, w, effects)
    emit(o, w, L_nb_import_module)
    if nb_emit_name(o, w, nb_import_module_name(w, mi, ii)) == 0:
        return 0
    emit(o, w, L_nb_params)
    param = child(w, params)
    i = 0
    while param != 18446744073709551615:
        if i != 0:
            append_byte(o, w, 44)
        if nb_emit_name(o, w, field(w, param, K_type)) == 0:
            return 0
        param = next_node(w, param)
        i = i + 1
    if i != count(w, params):
        return 0
    emit(o, w, L_nb_returns)
    render_fragment(s, o, w, returns)
    emit(o, w, L_nb_symbol)
    if nb_emit_name(o, w, name) == 0:
        return 0
    append_byte(o, w, 125)
    return choose(get(w, 48) == 0, 1, 0)

def nb_emit_export(o:mutbuf, w:mutbuf, node:u64) -> u64:
    emit(o, w, L_nb_local_open)
    if nb_emit_name(o, w, node) == 0:
        return 0
    emit(o, w, L_nb_symbol)
    if nb_emit_name(o, w, node) == 0:
        return 0
    append_byte(o, w, 125)
    return choose(get(w, 48) == 0, 1, 0)

def nb_emit_name(o:mutbuf, w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 4:
        return 0
    append_string(o, w, get(w, 64 + node * 56 + 24), count(w, node))
    return choose(get(w, 48) == 0, 1, 0)
'''
