"""Retain the original frontend author through the full public/typed owner inverse.

No repository module is imported before the original author's empty-cache and
Git capture guard. The current physical owner and history are captured as their
actual bytes, while unchanged inherited helpers are checked on both full ends.
"""
from __future__ import annotations
import ast
from hashlib import sha256
from pathlib import Path
from types import FunctionType

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/author_hia_public_typed_native_distribution_frontend.py'
PREVIOUS = 'tools/author_hia_typed_native_distribution_frontend.py'
PREVIOUS_PIN = (7162, 'a97addeaceefcb7e33049bf9e0d84719b9bc41c2ba8598554024affa28a448cb')
HISTORY = 'tools/hia_public_typed_source_history.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()


def main():
    raw = (ROOT / PREVIOUS).read_bytes()
    if (len(raw), sha256(raw).hexdigest()) != PREVIOUS_PIN:
        raise ValueError('complete original typed frontend author differs')
    # The complete old module has only standard-library imports and definitions.
    # It is evaluated under its own file identity with __main__ disabled.
    old = {'__name__': 'tools._public_typed_retained_frontend_author',
           '__file__': str(ROOT / PREVIOUS), '__package__': 'tools'}
    exec(compile(ast.parse(raw), str(ROOT / PREVIOUS), 'exec'), old)
    scope = dict(old, SELF=SELF, EXECUTED_SOURCE=EXECUTED_SOURCE)
    for name, value in old.items():
        if isinstance(value, FunctionType) and value.__globals__ is old:
            scope[name] = FunctionType(value.__code__, scope, value.__name__,
                                      value.__defaults__, value.__closure__)
    retained_output = scope['_typed_outputs']

    def output(source, read_source):
        # This callback runs after the original full capture guard.
        from tools import hia_public_typed_source_history as history
        if (read_source(SELF) != EXECUTED_SOURCE
                or read_source(PREVIOUS) != raw
                or read_source(HISTORY) != history.EXECUTED_SOURCE):
            raise ValueError('executing public/typed frontend source differs from Git capture')
        profile = read_source(history.PROFILE)
        if history.mapping_pin(profile) != history.PROFILE_PIN:
            raise ValueError('complete public/typed frontend source history differs')
        selected = history.load_relation()
        row = selected['relations'][history.OWNER]
        scope['OWNER_AFTER'] = (row['after']['bytes'], row['after']['sha256'])
        scope['owner_predecessor'] = lambda body: history.owner_original_predecessor(body, relation=selected)
        generated, layout = retained_output(source, read_source)
        layout['public_typed_owner_source_selection'] = {
            'history': {'path': history.PROFILE, **history.PROFILE_PIN},
            'retained_typed_owner': row['before'], 'current_owner': row['after'],
            'complete_inverse_and_forward_replay_verified': True,
            'physical_capture_rows_rewritten': False, 'native_executed': False,
            'whole_native_distribution_qualified': False}
        return generated, layout
    scope['_typed_outputs'] = output
    return scope['main']()


if __name__ == '__main__':
    main()
