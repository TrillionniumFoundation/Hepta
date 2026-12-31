"""Explicit native or existing-reference JSON source positions, never admission."""
from __future__ import annotations
from hashlib import sha256
import json
import os

from .hia_json_source_positions_native import (
    MAX_BYTES, MAX_NODES, MAX_DEPTH, PositionedJson, add_source_coordinates,
    installed_source_positions,
)

SELECTOR = 'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST'


class SourcePositionsUnavailable(ValueError):
    """A selected native JSON route has no selected position-owner image."""


class ReferenceJsonPositions:
    """Export positions from the existing reference preflight's own traversal."""

    def __init__(self, wire):
        from .hia_json_preflight import _preflight_hia_json_reference
        if type(wire) is not bytes or len(wire) > MAX_BYTES:
            raise ValueError('outside the Core JSON source-position byte budget')
        text = wire.decode('utf-8', 'strict')
        rows = []
        _preflight_hia_json_reference(text, max_nodes=MAX_NODES, max_depth=MAX_DEPTH,
                                      _positions=rows)
        self.value = json.loads(text)
        points = {value for row in rows for value in (row['start'], row['end'])}
        points.update(value for row in rows if row['key_position'] is not None
                      for value in row['key_position'])
        positions, last, count = {}, 0, 0
        for point in sorted(points):
            count += len(text[last:point].encode('utf-8'))
            positions[point], last = count, point
        children = {}
        for index, row in enumerate(rows):
            row['byte_start'], row['byte_end'] = positions[row['start']], positions[row['end']]
            if row['key_position'] is not None:
                row['key_position'] = tuple(positions[point] for point in row['key_position'])
            if row['parent'] is not None:
                children.setdefault(row['parent'], []).append(index)
        self.wire, self._rows, self._children = wire, rows, children
        self.source_sha256 = sha256(wire).hexdigest()

    def node(self, path):
        node = 0
        for part in PositionedJson._parts(path):
            row = self._rows[node]
            children = self._children.get(node, ())
            if row['kind'] == 'array':
                if (not part.isascii() or not part.isdigit() or len(part) > 7
                        or len(part) > 1 and part[0] == '0' or int(part) >= len(children)):
                    raise KeyError(path)
                node = children[int(part)]
            elif row['kind'] == 'object':
                found = next((child for child in children if self._rows[child]['key'] == part), None)
                if found is None:
                    raise KeyError(path)
                node = found
            else:
                raise KeyError(path)
        return node

    def spans(self, paths, *, keys=False):
        if type(paths) not in (list, tuple) or len(paths) > MAX_NODES:
            raise ValueError('a bounded sequence of JSON pointers is required')
        spans = []
        for path in paths:
            row = self._rows[self.node(path)]
            if keys:
                if row['key_position'] is None:
                    raise KeyError('JSON node has no object key: ' + path)
                begin, finish = row['key_position']
            else:
                begin, finish = row['byte_start'], row['byte_end']
            spans.append({'kind': 'json_key' if keys else 'json_value', 'path': path,
                          'byte_start': begin, 'byte_end': finish})
        return add_source_coordinates(self.wire, spans)

    def span(self, path, *, key=False):
        return self.spans([path], keys=key)[0]


def source_positions(raw):
    """A broken explicit position owner fails; no post-native reference retry."""
    from .hia_native_helpers import current_core_json_intake, core_json_arm64_composition_selected
    from .hia_core_json_intake_native import POSITION_PROFILE
    intake = current_core_json_intake()
    if intake is not None and intake.binding.profile == POSITION_PROFILE:
        # The original v4 decoder has already supplied these spans in this
        # intake. This is neither an ambient selection nor a seventh image.
        return intake.positions_for_raw(raw)
    manifest = os.environ.get(SELECTOR)
    if SELECTOR in os.environ:
        if not manifest:
            raise ValueError('native JSON source-position selector must not be empty')
        return installed_source_positions(manifest).positions(raw)
    if (current_core_json_intake() is not None
            or core_json_arm64_composition_selected()
            or 'HEPTA_HIA_JSON_DECODE_MANIFEST' in os.environ
            or 'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST' in os.environ):
        raise SourcePositionsUnavailable('selected native JSON intake has no explicit position owner')
    return ReferenceJsonPositions(raw)
