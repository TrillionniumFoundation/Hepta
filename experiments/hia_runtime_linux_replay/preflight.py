"""Preflight the fixtures and the expected HIA byte layouts without running HIA."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import LITERALS, digest, load_refs, need, references, role
from projection import direct, frames, response
from key_table import KEYS, Table, message, q
from collections import Counter


def preview(runtime):
    refs = load_refs(runtime)
    known = references(refs)
    stats = Counter(role(c['role']) for c in known.values())
    steps = sent = received = 0
    for (index, _), v in known.items():
        steps += v['entries'] + v['steps']
        n, out, width = v['size']
        if index in LITERALS:
            sent += n+out+width
            received += out+width+4
        else:
            sent += 96+n+out+width
            received += 96+n+out+width
    need((steps, sent, received) == (14600057, 2723665365, 2723665405), 'traffic')
    need(stats == dict(positive=24, dependency=58, control=35, reject=29), 'roles')

    def wire(index, label, packet, result, expected=None):
        ref = known[index, label]
        need(ref['packet'] == digest(packet) and ref['result'] == result, ('frame', index, label))
        if expected is not None:
            need(digest(expected.ljust(ref['size'][1], b'\0')) == ref['output'], ('record', index, label))

    for seq, item in enumerate(refs.fixtures):
        label, raw, mode = item['label'], item['raw'], item['mode']
        body, document = raw.encode(), json.loads(raw)
        record = response(raw, document, mode)
        msg, request, _ = frames(document)
        need(digest(record) == refs.projection['agreements'][seq]['record'], 'record boundary')
        wire(529, label, direct(mode, body), 192)
        wire(536+seq%2, label, b'HRCJQ001'+q(1, len(body))+body, len(msg), msg)
        wire(539, label, msg, len(request), request)
        combined = b'HRQFB001'+q(mode, len(body), len(msg), len(request))+body+msg+request
        wire(535, label, combined, 192, record)
    table = Table()
    for seq, key in enumerate(KEYS, 1):
        label = 'record-'+str(seq)
        packet, frame = message(key, seq)
        for index in (536, 537):
            wire(index, label, packet, len(frame), frame)
        request = b'HRTKRQ02'+q(1 if seq <= 6 else 2, 15, 0, 0, 0, len(frame), 0)+frame
        result = table.update(key, seq, request)
        wire(540, label, request, 192, result)
        need(known[540, label]['state'] == digest(table.state), ('table', seq))
    need(not table.rows, 'table extent')
    print('Fixture preflight only. 146 references, 12 pairs, 12 transitions, no native execution.')


if __name__ == '__main__':
    preview(Path(sys.argv[1]))
