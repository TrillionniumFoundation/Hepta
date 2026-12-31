"""Original JSON wire spans emitted by the HIA decoder's position profile.

This bridge transports a finite native result. It does not tokenize JSON,
admit Core, select a backend, or grant execution. The independent legacy
value-arena bridge remains the value-tree validator.
"""
from __future__ import annotations
import ctypes
from hashlib import sha256
import struct
from .hia_json_decode_native import HEADER, RECORD, MAGIC, materialize
from .hia_json_preflight_native import (
    NativeHiaJsonImage, _installed_json_image, _source_resource_path, scratch_sizes,
)

SOURCE = _source_resource_path('examples/hia_bootstrap/json_source_positions.hepta')
SCHEMA = 'hepta.hia.json-source-positions-native.v1'
MAX_BYTES = 8 << 20
MAX_NODES = 262144
MAX_DEPTH = 64
POSITION_RECORD = struct.Struct('<11Q')


def add_source_coordinates(wire, spans):
    """Transport byte positions as Unicode columns in one bounded wire scan."""
    points = sorted({value for span in spans for value in (span['byte_start'], span['byte_end'])})
    positions = {}
    last, line, column, previous_cr = 0, 1, 1, False
    for point in points:
        for char in wire[last:point].decode('utf-8', 'strict'):
            if char == '\r':
                line, column, previous_cr = line + 1, 1, True
            elif char == '\n':
                line, column, previous_cr = line + (not previous_cr), 1, False
            else:
                column, previous_cr = column + 1, False
        positions[point] = (line, column)
        last = point
    for span in spans:
        span['line'], span['column'] = positions[span['byte_start']]
        span['end_line'], span['end_column'] = positions[span['byte_end']]
    return spans


def arena_sizes(size, maximum, depth):
    keys, _ = scratch_sizes(size, maximum, depth)
    bound = min(maximum, (size + 1) // 2 + 1)
    return (max(128 + (depth + 1) * 32, 64 + bound * 88 + size),
            max(keys, 128 + (depth + 1) * 64))


class PositionedJson:
    """One original wire and native tree; positions never grant admission."""

    def __init__(self, arena, wire, *, object_pairs_hook=None, parse_int=None):
        def invalid():
            raise ValueError('invalid HIA JSON source-position arena')

        if type(arena) is not bytes or type(wire) is not bytes or len(arena) < 64 or len(wire) > MAX_BYTES:
            invalid()
        magic, count, base, end, used, size, version, record_bytes = HEADER.unpack_from(arena)
        if (magic != MAGIC or not 1 <= count <= MAX_NODES or base != 64 + count * 88
                or not base <= end == used == len(arena) or size != len(wire)
                or version != 2 or record_bytes != 88):
            invalid()
        rows = tuple(POSITION_RECORD.unpack_from(arena, 64 + index * 88) for index in range(count))
        # Relocate the native tree to the exact legacy arena ABI. No source
        # token is interpreted or decoded by this relocation.
        shift = count * 32
        legacy = bytearray(len(arena) - shift)
        legacy_base = base - shift
        HEADER.pack_into(legacy, 0, MAGIC, count, legacy_base,
                         end - shift, used - shift, size, 1, 0)
        for index, row in enumerate(rows):
            kind, parent, sibling, start, length, key, key_size = row[:7]
            if kind == 4:
                if not base <= start <= end or length > end - start:
                    invalid()
                start -= shift
            if key:
                if not base <= key <= end or key_size > end - key:
                    invalid()
                key -= shift
            RECORD.pack_into(legacy, 64 + index * 56,
                             kind, parent, sibling, start, length, key, key_size)
        legacy[legacy_base:] = arena[base:]
        try:
            self.value = materialize(bytes(legacy), wire,
                                     object_pairs_hook=object_pairs_hook, parse_int=parse_int)
            wire.decode('utf-8', 'strict')
        except (ValueError, UnicodeError, OverflowError, struct.error) as error:
            raise ValueError('invalid HIA JSON source-position arena') from error
        previous_end, children = {}, {}
        for index, row in enumerate(rows):
            kind, parent, _, start, length, key, key_size, begin, finish, key_begin, key_end = row
            if not 0 <= begin < finish <= len(wire):
                invalid()
            if kind < 3 and wire[begin:finish] != (b'null', b'false', b'true')[kind]:
                invalid()
            if kind == 3 and (begin != start or finish != start + length):
                invalid()
            if kind == 4 and (wire[begin] != 34 or wire[finish - 1] != 34):
                invalid()
            if kind in (5, 6) and (wire[begin], wire[finish - 1]) != ((91, 93) if kind == 5 else (123, 125)):
                invalid()
            if index:
                parent_row = rows[parent]  # The legacy bridge checked parent < index.
                if not parent_row[7] < begin < finish < parent_row[8]:
                    invalid()
                if parent_row[0] == 6:
                    if not parent_row[7] < key_begin < key_end <= begin or wire[key_begin] != 34 or wire[key_end - 1] != 34:
                        invalid()
                    boundary = key_begin
                else:
                    if key_begin or key_end:
                        invalid()
                    boundary = begin
                if parent in previous_end and boundary < previous_end[parent]:
                    invalid()
                previous_end[parent] = finish
                children.setdefault(parent, []).append(index)
            elif key_begin or key_end:
                invalid()
        self.wire = wire
        self.source_sha256 = sha256(wire).hexdigest()
        self._arena, self._rows, self._children = arena, rows, children

    @staticmethod
    def _parts(path):
        if type(path) is not str or len(path) > 4096 or (path and not path.startswith('/')):
            raise ValueError('a bounded JSON pointer is required')
        if not path:
            return []
        parts = path[1:].split('/')
        if len(parts) > MAX_DEPTH:
            raise ValueError('source pointer exceeds the Core depth bound')
        for part in parts:
            if '~' in part.replace('~0', '').replace('~1', ''):
                raise ValueError('invalid JSON pointer escape')
        return [part.replace('~1', '/').replace('~0', '~') for part in parts]

    def node(self, path):
        node = 0
        for part in self._parts(path):
            row = self._rows[node]
            children = self._children.get(node, ())
            if row[0] == 5:
                if not part.isascii() or not part.isdigit() or (len(part) > 1 and part[0] == '0'):
                    raise KeyError(path)
                if len(part) > 7 or int(part) >= len(children):
                    raise KeyError(path)
                node = children[int(part)]
            elif row[0] == 6:
                found = None
                for child in children:
                    key, size = self._rows[child][5:7]
                    if self._arena[key:key + size].decode('utf-8') == part:
                        found = child
                        break
                if found is None:
                    raise KeyError(path)
                node = found
            else:
                raise KeyError(path)
        return node

    def spans(self, paths, *, keys=False):
        """Locate a batch in one original UTF-8 scan, preserving CR/LF spelling."""
        if type(paths) not in (list, tuple) or len(paths) > MAX_NODES:
            raise ValueError('a bounded sequence of JSON pointers is required')
        spans = []
        for path in paths:
            row = self._rows[self.node(path)]
            begin, finish = row[9:11] if keys else row[7:9]
            if keys and begin == finish == 0:
                raise KeyError('JSON node has no object key: ' + path)
            spans.append({'kind': 'json_key' if keys else 'json_value', 'path': path,
                          'byte_start': begin, 'byte_end': finish})
        return add_source_coordinates(self.wire, spans)

    def span(self, path, *, key=False):
        return self.spans([path], keys=key)[0]


def _native_position_arena(image, wire, *, max_nodes, max_depth, depth_limit):
    """The fixed position ABI, shared by two explicitly distinct owner profiles."""
    if depth_limit not in (64, 128) or type(depth_limit) is not int:
        raise ValueError('unknown native JSON position depth profile')
    # The explicit depth-128 profile fills the existing decoder role. Keep
    # that role's refusal vocabulary while retaining the standalone owner's
    # original depth-64 source-position diagnostics.
    decoder_role = depth_limit == 128
    if (type(wire) is not bytes or len(wire) > MAX_BYTES
            or type(max_nodes) is not int or not 1 <= max_nodes <= MAX_NODES
            or type(max_depth) is not int or not 0 <= max_depth <= depth_limit):
        raise ValueError('outside native HIA JSON decoder profile' if decoder_role else
                         'outside the HIA Core JSON source-position profile')
    output_size, workspace_size = arena_sizes(len(wire), max_nodes, max_depth)
    source = ctypes.create_string_buffer(wire, max(1, len(wire)))
    output = ctypes.create_string_buffer(output_size)
    workspace = ctypes.create_string_buffer(workspace_size)
    struct.pack_into('<QQ', workspace, 48, max_nodes, max_depth)
    result = image._entry(source, len(wire), output, output_size, workspace, workspace_size)
    if result == 0xfffffffe:
        raise OverflowError('HIA JSON exceeds node/depth budget before decoding' if decoder_role else
                            'HIA JSON exceeds node/depth budget before source positions')
    if result == 0xfffffffc:
        raise ValueError('HIA JSON decoder: duplicate decoded object key' if decoder_role else
                         'HIA JSON source positions: duplicate decoded object key')
    if result == 0xffffffff:
        raise ValueError('HIA JSON decoder: invalid JSON syntax or Unicode' if decoder_role else
                         'HIA JSON source positions: invalid JSON syntax or Unicode')
    if result == 0xfffffffd:
        raise RuntimeError('native HIA JSON decoder rejected its scratch profile' if decoder_role else
                           'native HIA JSON source positions rejected their scratch profile')
    if not 64 <= result <= output_size:
        raise RuntimeError('invalid native HIA JSON decoder return' if decoder_role else
                           'invalid native HIA JSON source-position return')
    return output.raw[:result]


class NativeJsonSourcePositions(NativeHiaJsonImage):
    def arena(self, wire, *, max_nodes=MAX_NODES, max_depth=MAX_DEPTH):
        if (type(wire) is not bytes or len(wire) > MAX_BYTES
                or type(max_nodes) is not int or not 1 <= max_nodes <= MAX_NODES
                or type(max_depth) is not int or not 0 <= max_depth <= MAX_DEPTH):
            raise ValueError('outside the HIA Core JSON source-position profile')
        return _native_position_arena(self, wire, max_nodes=max_nodes,
                                      max_depth=max_depth, depth_limit=MAX_DEPTH)

    def positions(self, wire, *, max_nodes=MAX_NODES, max_depth=MAX_DEPTH):
        return PositionedJson(self.arena(wire, max_nodes=max_nodes, max_depth=max_depth), wire)


def installed_source_positions(manifest_path):
    return _installed_json_image(manifest_path, SOURCE, SCHEMA, NativeJsonSourcePositions)
