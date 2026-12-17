"""Native graph admission for the exact original-name compiler closure.

The existing HIA graph chooses visibility, dependency order and call targets.
This finite experiment checks its returned representation and admits the whole
resolved internal Core before the caller forms any per-module compiler input.
No reference interpreter or alternate graph resolver is called here.
"""
from copy import deepcopy
from hashlib import sha256
import struct

from hepta.hia_core_module_graph_native import encode_workspace
from hepta.hia_core_module_graph_image import NativeCoreModuleGraph, RESULT, NONE, SOURCE
from hepta.hia_program import verify_program


def admit_graph_result(normalized, result):
    """Retain original fN bodies only when the HIA graph selected those bodies."""
    wire, frozen, definitions, callsites, raw = normalized
    _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from('<10Q', wire)
    size = 64 + 8 * (nm + ni + nc + nx)
    if (type(result) is not bytes or len(result) != size
            or (nm, nf, ni, nc, nx) != (4, 10, 6, 32, 10)
            or frozen['entry'] != 'compiler_exports'):
        raise ValueError('outside the exact compiler closure graph profile')
    if struct.unpack_from('<8Q', result) != (RESULT, nm, nf, ni, nc, nx, 3, 0):
        raise ValueError('native compiler graph result header differs')
    order = struct.unpack_from('<' + str(nm) + 'Q', result, 64)
    targets = struct.unpack_from('<' + str(ni + nc) + 'Q', result, 64 + 8 * nm)
    public = struct.unpack_from('<' + str(nx) + 'Q', result, 64 + 8 * (nm + ni + nc))
    if (sorted(order) != list(range(nm)) or any(target >= nf for target in targets)
            or any(target != NONE and target >= nf for target in public)):
        raise ValueError('native compiler graph result indexes differ')
    if [definitions[target]['name'] for target in public if target != NONE] != ['f121']:
        raise ValueError('native compiler graph logical entry differs')
    if len({fn['name'] for fn in definitions}) != nf:
        raise ValueError('compiler closure requires its original unique function names')
    resolved = deepcopy(definitions)
    for (fi, bi, oi), target in zip(callsites, targets[ni:], strict=True):
        operation = resolved[fi]['blocks'][bi]['ops'][oi]
        # This specific fixture already has original globally unique names.
        # Reject any different HIA choice; do not rename or synthesize a body.
        if operation['attrs']['function'] != definitions[target]['name']:
            raise ValueError('native compiler graph selected a different original body')
        operation['attrs']['function'] = definitions[target]['name']
    checked = verify_program({'schema': frozen['modules'][0]['core']['schema'],
                              'module': 'actual_export_validator_modules', 'functions': resolved})
    return checked, {
        'engine': 'native-HIA-machine-code',
        'workspace_sha256': sha256(raw).hexdigest(),
        'fact_packet_sha256': sha256(wire).hexdigest(),
        'result_sha256': sha256(result).hexdigest(),
        'module_order': list(order), 'whole_resolved_core_sha256': checked.sha256,
        'imports': ni, 'calls': nc, 'exports': nx,
        'original_function_names_and_bodies_preserved': True,
        'whole_Core_admitted_before_module_framing': True,
        'reference_graph_fallback': False,
        'host_fact_encoding_and_whole_Core_verification': True,
    }


def graph_admit_native(workspace, *, native):
    if type(native) is not NativeCoreModuleGraph:
        raise ValueError('the existing fixed native Core graph bridge is required')
    normalized = encode_workspace(workspace)
    wire = normalized[0]
    result = native.run(wire)
    checked, receipt = admit_graph_result(normalized, result)
    receipt.update({'graph_source_sha256': sha256(SOURCE.read_bytes()).hexdigest(),
                    'graph_image_sha256': native.image_sha256})
    return checked, receipt, wire, result


def malformed_graphs(workspace):
    """The original unused-cycle, visibility and missing-module controls."""
    hidden = deepcopy(workspace)
    hidden['modules'][0]['exports'].remove('f37')
    cyclic = deepcopy(workspace)
    cyclic['modules'][0]['imports'].append(
        {'alias': 'unused_cycle', 'module': 'compiler_exports', 'symbol': 'f121'})
    missing = deepcopy(workspace)
    missing['modules'][3]['imports'][0]['module'] = 'missing'
    return [
        ('private_import', hidden, 0xfffffff5, 'imported function is private'),
        ('unused_import_cycle', cyclic, 0xfffffff1, 'module dependency cycle'),
        ('missing_module', missing, 0xfffffffa, 'imported module not found'),
    ]
