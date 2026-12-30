"""Offline evidence audit. Does not invoke the assembler, VM or native code."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paired import (ABI, BAD, COLD, MORE, NEW, NORMAL, OUT, PATTERNS, REGEX, SUBJECTS,
                    TABLE, TABLE_USERS, cache, check, deltas, digest, frame, hir,
                    initial_table_request, inventory, need, q, read, tree, unicode_values)

OBSERVED = 'd8e444162d2dab51ff7c80c1229095a0e25795758a0cc5f08871e7f7774499b1'


def semantic_vectors(machines):
    for label, data, response in deltas():
        yield 319, label, data, response, None
    for label, data, response, state in cache():
        yield 603, label, data, response, state.ljust(2048, b'\0')
    for label, data, response in unicode_values():
        yield 499, label, data, response, None
    for k, expression in enumerate(PATTERNS):
        name = f'pattern-{k}'
        encoded = expression.encode()
        syntax = frame(b'HRGAST02', 2, len(encoded))+encoded
        parsed, reduced = tree(expression), hir(expression)
        nfa = machines[name]
        packet = frame(b'HRGNFI01', 0, 16384, 1)+reduced
        yield 497, name, syntax, parsed, None
        yield 492, name, parsed, reduced, None
        yield 495, name, packet, nfa, None
        for pos, subject in enumerate(SUBJECTS):
            body = subject.encode()
            match = frame(b'HRGMAT01', len(nfa), len(body))+nfa+body
            yield 494, f'{name}-{pos}', match, q(re.search(expression, subject) is not None), None
    for i, raw in ((497, syntax), (492, parsed), (495, packet), (494, match)):
        yield i, 'short', raw[:-1], BAD, None


def verify(prior, gaps, ledger, records):
    need([r['index'] for r in records] == sorted((*NEW, 500)), 'path set')
    pending, positive, roles = {}, Counter(), Counter()
    machines, proof = {}, {}
    compared = total = peak = hits = 0
    for r in records:
        i, trace = r['index'], r['checks']
        src = ledger[i]
        need(src['path'] == r['path'] and src['source'] == r['source']
             and src['output'] == r['image'] == r['text'] and src['core'] == r['core'], i)
        need(r['format'] == 'flat' and r['abi'] == ABI and r['assemblies'] == 2, i)
        need(trace and len({c['case'] for c in trace}) == len(trace), 'trace labels')
        last = None
        for pos, c in enumerate(trace):
            tag = i, c['case']
            init = i in TABLE_USERS and pos == 0
            resumed = i in TABLE_USERS and pos > 0 or i == 603 and pos > 0
            out = 171683 if i == 500 else OUT
            work = 2048 if i == 603 else 65536 if i in (319, 500) else REGEX
            budget = COLD if i == 500 or i in TABLE_USERS and pos == 1 else NORMAL
            need(c['capacity'] == [out, work] and c['bytes_compared'] == out+work+4,
                 ('readback', tag))
            need(c['symbol'] == 'f0' and c['budget'] == budget and 0 < c['steps'] <= budget,
                 ('budget', tag))
            need(c['bytes_sent'] == c['input_bytes'] + (out+work if resumed else 0), tag)
            if resumed:
                need(c['packet_bytes'] == c['input_bytes'] and c['prior_output'] == digest(bytes(out)), tag)
                if not (i in TABLE_USERS and pos == 1):
                    need(c['prior_state'] == last, ('prior state', tag))
            else:
                need(c['initial'] == c['input_sha256'], tag)
            last = c['state']
            roles[c['role']] += 1
            compared += c['bytes_compared']
            total += c['steps']
            peak = max(peak, c['steps'])
            if i == 500:
                need(len(trace) == 1 and c['role'] == 'dependency' and c['result'] == out
                     and c['input_sha256'] == digest(b'HRGDAT01') and c['output'] == TABLE, tag)
                continue
            if init:
                need(c['role'] == 'table-request' and c['state'] == digest(initial_table_request())
                     and c['input_sha256'] == trace[1]['input_sha256'] and c['result'] == MORE
                     and c['output'] == digest(bytes(out)), tag)
                continue
            pending[tag] = c
            if i == 495 and c['role'] == 'positive':
                expr = PATTERNS[pos]
                data = bytes.fromhex(c['machine_hex'])
                machines[c['case']] = data
                proof[expr] = check(expr, data)
                need(proof[expr] == c['equivalence'], tag)
    for i, name, data, expected, state in semantic_vectors(machines):
        tag = i, name
        need(tag in pending, tag)
        c = pending.pop(tag)
        deny = expected == BAD
        blob = b'' if deny else expected
        need(c['input_sha256'] == digest(data) and c['input_bytes'] == len(data), tag)
        need(c['result'] == (BAD if deny else len(blob)) and c['denied'] is deny, tag)
        need(c['role'] == ('reject' if deny else 'positive')
             and c['output'] == digest(blob.ljust(OUT, b'\0')), tag)
        if state is not None:
            need(c['state'] == digest(state), tag)
        if not deny:
            positive[i] += 1
            hits += int(i == 494 and blob == q(1))
    need(not pending and set(positive) == set(NEW) and min(positive.values()) >= 2, 'coverage')
    remaining = [r for i, r in gaps.items() if i not in NEW]
    summary = dict(prior_business_and_text=prior, before=len(gaps), after=len(remaining),
                   new_paths=len(NEW), distinct_new_sources=len({ledger[i]['source'] for i in NEW}),
                   indices=list(NEW), fresh_assemblies=2*len(records),
                   positive_calls_by_index=positive, roles=roles,
                   bytes_compared_including_support=compared, vm_steps_including_support=total,
                   peak_steps=peak, patterns=len(proof), product_pairs=proof,
                   matcher_calls=len(SUBJECTS)*len(PATTERNS), matcher_hits=hits,
                   matcher_misses=positive[494]-hits, digest=OBSERVED)
    return summary, remaining


def main():
    cli = ArgumentParser(description=__doc__)
    for arg in ('base', 'text', 'ledger', 'records'):
        cli.add_argument('--'+arg, type=Path, required=True)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--remaining', action='store_true')
    mode.add_argument('--new-only', action='store_true')
    args = cli.parse_args()
    events = read(args.records, OBSERVED)
    summary, remaining = verify(*inventory(args.base, args.text, args.ledger), events)
    if args.remaining or args.new_only:
        values = remaining if args.remaining else [r for r in events if r['index'] in NEW]
        for row in values:
            print(json.dumps(row, sort_keys=True, separators=(',', ':')))
    else:
        print(json.dumps(summary, sort_keys=True, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
