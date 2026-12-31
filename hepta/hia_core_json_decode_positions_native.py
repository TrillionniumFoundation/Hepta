"""The explicit v4 decoder role: values and spans from one native arena.

Its editing entry permits the existing depth-128 editing gate. Core verification
still dispatches the original depth-64 gate. This role is never an ambient
seventh owner, and its manifest cannot substitute for the legacy v3 decoder.
"""
from __future__ import annotations

from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image
from .hia_json_source_positions_native import (
    SOURCE, MAX_BYTES, MAX_NODES, PositionedJson, _native_position_arena,
)

SCHEMA = 'hepta.hia.core-json-decode-positions-native.v1'
MAX_DEPTH = 128


class NativeCoreJsonPositionDecoder(NativeHiaJsonImage):
    def arena(self, wire, *, max_nodes, max_depth):
        return _native_position_arena(self, wire, max_nodes=max_nodes,
                                      max_depth=max_depth, depth_limit=MAX_DEPTH)

    def decode_positioned(self, wire, *, max_nodes, max_depth,
                          object_pairs_hook=None, parse_int=None):
        arena = self.arena(wire, max_nodes=max_nodes, max_depth=max_depth)
        return PositionedJson(arena, wire, object_pairs_hook=object_pairs_hook,
                              parse_int=parse_int)

    def decode(self, wire, *, max_nodes, max_depth,
               object_pairs_hook=None, parse_int=None):
        return self.decode_positioned(wire, max_nodes=max_nodes, max_depth=max_depth,
            object_pairs_hook=object_pairs_hook, parse_int=parse_int).value


def installed_decoder(manifest_path):
    return _installed_json_image(manifest_path, SOURCE, SCHEMA,
                                 NativeCoreJsonPositionDecoder)
