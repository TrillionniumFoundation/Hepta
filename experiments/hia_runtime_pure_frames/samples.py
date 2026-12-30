"""Closed source map declarations. No paths are resolved or opened."""
from hashlib import sha256
from struct import pack, unpack_from
import json

IDS = (248,)
SUPPORT = (229, 231, 238, 242, 247)
ALL = tuple(sorted(IDS+SUPPORT))
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT = 65536
WORK = {i: 8192 if i == 229 else 65536 for i in ALL}
HEAPS = {238: 3 << 20, 242: 2 << 20, 247: 1 << 20}
GROUPS = ('summary', 'sources', 'names', 'mappings')


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def word(buf, at):
    return unpack_from('<Q', buf, at)[0]


def make(indexed, shift, group):
    # The two single-segment v3 VLQs have deltas [0,0,0,0,0] and [2,0,1,1,0].
    name = ('函数🙂' if shift else 'point')+str(group)
    label = name+'.ts'
    body = dict(version=3, sources=[label], names=[name],
                mappings='EACCA' if shift else 'AAAAA')
    offset = dict(line=shift, column=3) if indexed else dict(line=0, column=0)
    if indexed:
        body = dict(version=3, sections=[dict(offset=offset, map=body)])
    data = wire(body)
    target = dict(line=offset['line']+1, column=offset['column']+2*shift)
    query = dict(line=target['line'], column=target['column']+shift)
    row = dict(generated=target, mapped=True, section_pointer='/sections/0/map' if indexed else '',
               original=dict(source=label, source_index=0, source_root=None, name=name, name_index=0,
                             line=1+shift, column=shift, ignored=False, offset=None,
                             content_position='content-unavailable', source_content_verified=False))
    params = dict(text=data.decode(), collection=GROUPS[group], offset=0, limit=16,
                  generated_position=query)
    positional = [params['text'], None, params['collection'], 0, 16, query]
    packet = b'HSRQ0001'+q(1, 1, len(data), group, 0, 16, 0, 0, 1, query['line'], query['column'],
                           0, 0, 0, 0)+data
    return (wire(params), wire(positional)), packet, row, query


def rows(group, hit):
    original = hit['original']
    common = dict(index=0, local_index=0, section_pointer=hit['section_pointer'])
    if group == 0:
        return []
    if group == 1:
        return [dict(**common, ignored=False, source=original['source'], source_root=None,
                     source_opened=False, url_resolved=False,
                     embedded_content=dict(bytes=None, line_count=None, present=False,
                                           sha256=None, utf16_code_units=None))]
    if group == 2:
        return [dict(**common, name=original['name'])]
    return [hit]


def report(doc, indexed, group, hit, query, data, stamp):
    need(doc['indexed'] is indexed and doc['map_sha256'] == sha256(data).hexdigest()
         and doc['analysis_sha256'] == stamp and doc['map_bytes'] == len(data), 'map identity')
    need(doc['source_files_opened'] == doc['network_requests'] == 0
         and doc['javascript_executed'] is False, 'declarations only')
    counts = dict(embedded_source_lines=0, explicitly_unmapped=0, leaf_maps=1,
                  mappings=1, names=1, sections=int(indexed), sources=1)
    need(doc['counts'] == counts, 'counts')
    expected = dict(column_interpolated=False, mappings=[hit], matched_generated_position=hit['generated'],
                    requested=query, status='mapped')
    need(doc['query'] == expected, 'coordinates')
    page = rows(group, hit)
    need(doc['collection'] == GROUPS[group] and doc['rows'] == page and doc['offset'] == 0
         and doc['next_offset'] is None and doc['total_rows'] == len(page), 'page')


def segment(buf, header, low, length):
    need(buf[:16] == header+q(1) and low <= length < 8192 and not any(buf[length:]), header)
    return buf[:length]


def exercise(check):
    for indexed in (False, True):
        for shift in (0, 1):
            for group in range(4):
                inputs, expect, hit, query = make(indexed, shift, group)
                previous = None
                for j, raw in enumerate(inputs):
                    label = f'{int(indexed)}-{shift}-{GROUPS[group]}-{j}'
                    encoded = check(248, label, raw, 0, 'positive')
                    need(encoded == expect.ljust(OUT, b'\0'), ('wire', label))
                    frame = encoded[:len(expect)]
                    data = frame[128:]
                    interim = check(231, label, frame, 0, 'dependency')
                    req = segment(interim, b'HSRO0001', 192, 192)
                    need(req[16:56] == frame[16:56] and req[56:64] == q(1)
                         and req[64:128] == sha256(data).hexdigest().encode(), ('request', label))

                    i, k, head = (242, 247, b'HSIX0001') if indexed else (238, 229, b'HSRP0001')
                    output = check(i, label, frame, 0, 'dependency')
                    stage = segment(output, head, 640, word(output, 16))
                    start = word(stage, 64)
                    need(word(stage, 72) == 192 and stage[start:start+192] == req, ('embedded', label))
                    output = check(k, label, stage, 0, 'dependency')
                    final = segment(output, b'HSRJ0001', 64, 32+word(output, 16))
                    doc = json.loads(final[32:])
                    report(doc, indexed, group, hit, query, data, req[128:192].decode('ascii'))
                    if previous is not None:
                        need(previous == (frame, req, stage, final), ('paired encodings', label))
                    previous = (frame, req, stage, final)
    for label, body, code in (
            ('missing-fields', dict(text='x'), 20),
            ('missing-source', dict(collection='names', offset=0, limit=1), 20),
            ('missing-limit', dict(text='x', collection='sources', offset=0), 20),
            ('bad-collection', dict(text='x', collection='data', offset=0, limit=1), 26)):
        out = check(248, label, wire(body), code, 'reject')
        need(not any(out), label)
