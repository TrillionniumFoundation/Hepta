"""The current coordinator's four-result foreign unpack uses actual Python semantics."""
from __future__ import annotations

import unittest

from hepta.hia_native_build_protocol import ObjectFrame, _EMPTY


def _original(value):
    first, second, third, fourth = value
    return first, second, third, fourth


def _port(value):
    frame = object.__new__(ObjectFrame)
    frame.values = [value, _EMPTY, _EMPTY, _EMPTY, _EMPTY]
    frame.cells = set()
    frame._parts = lambda: (13, (1, 2, 3, 4), (0,), (4,), ())
    ObjectFrame._effect(frame)
    return tuple(frame.values[1:])


def _observation(operation, maker):
    events = []
    value = maker(events)
    try:
        return ('value', operation(value)), events
    except BaseException as error:
        return ('error', type(error), error.args), events


class _Iterator:
    def __init__(self, events, count, failure=None):
        self.events, self.count, self.failure, self.at = events, count, failure, 0

    def __iter__(self):
        self.events.append(('iter', self.at))
        return self

    def __next__(self):
        self.events.append(('next', self.at))
        if self.failure == self.at:
            raise LookupError('actual iterator failure', self.at)
        if self.at == self.count:
            raise StopIteration
        value = self.at
        self.at += 1
        return value


class CurrentNativeBuildUnpackTests(unittest.TestCase):
    def test_tuple_list_and_real_iterator_keep_complete_values(self):
        for maker in (lambda events: (0, 1, 2, 3), lambda events: [0, 1, 2, 3],
                      lambda events: _Iterator(events, 4)):
            with self.subTest(maker=maker):
                self.assertEqual(_observation(_original, maker), _observation(_port, maker))

    def test_short_iterators_keep_original_error_and_consumption(self):
        for size in range(4):
            with self.subTest(size=size):
                maker = lambda events: _Iterator(events, size)
                self.assertEqual(_observation(_original, maker), _observation(_port, maker))

    def test_long_iterator_consumes_only_the_original_extra_item(self):
        maker = lambda events: _Iterator(events, 100)
        original = _observation(_original, maker)
        self.assertEqual(original, _observation(_port, maker))
        self.assertEqual([event for event in original[1] if event[0] == 'next'],
                         [('next', index) for index in range(5)])

    def test_iterator_failures_preserve_type_arguments_and_order(self):
        for at in range(5):
            with self.subTest(at=at):
                maker = lambda events: _Iterator(events, 5, at)
                self.assertEqual(_observation(_original, maker), _observation(_port, maker))

    def test_foreign_sequence_uses_the_original_index_protocol(self):
        class Sequence:
            def __init__(self, events):
                self.events = events

            def __getitem__(self, index):
                self.events.append(('getitem', index))
                if index >= 4:
                    raise IndexError
                return index

        self.assertEqual(_observation(_original, Sequence), _observation(_port, Sequence))

    def test_invalid_iterator_result_keeps_original_type_error(self):
        class Invalid:
            def __init__(self, events):
                self.events = events

            def __iter__(self):
                self.events.append(('iter',))
                return []

        self.assertEqual(_observation(_original, Invalid), _observation(_port, Invalid))

    def test_unreviewed_unpack_arity_does_not_assign_any_destination(self):
        frame = object.__new__(ObjectFrame)
        frame.values = [(0, 1, 2, 3, 4), _EMPTY, _EMPTY, _EMPTY, _EMPTY]
        frame.cells = set()
        frame._parts = lambda: (13, (1, 2, 3, 4), (0,), (5,), ())
        with self.assertRaisesRegex(RuntimeError, 'unpack arity'):
            ObjectFrame._effect(frame)
        self.assertTrue(all(value is _EMPTY for value in frame.values[1:]))


if __name__ == '__main__':
    unittest.main()
