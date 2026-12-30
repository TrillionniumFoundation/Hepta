"""Run the original HIA fixtures through the reference VM and a bounded x86-64 caller."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace
import json
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import ROOT, EXP, IDS, LITERALS, digest, load_refs, inventory, pin, need, references, role
import controls
import key_table
import projection

DRIVER = 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'


def sparse(state):
    # In this corpus each page written by the sparse model retains at least
    # one nonzero byte. Native and VM compare the full dense region first.
    need(len(state) == projection.EXTENT, 'workspace size')
    pages = []
    zero = bytes(4096)
    for off in range(0, len(state), 4096):
        page = state[off:off+4096]
        if page != zero:
            pages.append([off//4096, digest(page)])
    return len(pages), digest(projection.encode([len(state), pages]))


def exercise(adapter, driver, refs):
    pending = references(refs)

    def check(i, label, kind, packet, capacity, initial, fill=0):
        key = i, label
        v = pending.pop(key)
        expected, cap, width = v['size']
        need(v['role'] == kind and v['packet'] == digest(packet)
             and expected == len(packet)
             and cap == capacity and width == len(initial), ('request', key))
        if 'init' in v:
            need(digest(initial) == v['init'], ('state transition', key))
        output = bytes([fill])*capacity
        kind_role = role(kind)
        if i in LITERALS:
            # The streaming adapter deliberately forbids a zero-length readbuf.
            # Use the original prior-state caller, which admits that exact ABI.
            n, out, state, c = adapter.prior_state(driver.objects[i], label, packet, output, initial)
            c.update(role=kind_role, denied=kind_role == 'reject', packet=digest(packet))
        else:
            n, out, state, c = driver.run(i, label, packet, output, initial, kind_role)
        need(n == v['result'] and c['output'] == v['output'], ('result', key))
        need(c['steps'] == v['steps'] + v['entries'], ('steps', key, c['steps']))
        if v.get('pages') is None:
            need(c['state'] == v['state'], ('state', key))
        else:
            count, stamp = sparse(state)
            need(count == v['pages'] and stamp == v['state'], ('pages', key, count))
            c.update(pages=count, sparse_state=stamp)
        c.update(kind=kind, packet_bytes=len(packet), v8_steps=v['steps'], entries=v['entries'],
                 start=digest(output), init=digest(initial))
        return n, out, state

    projection.exercise(check, refs.fixtures, refs.projection['agreements'])
    key_table.exercise(check, refs.chain['links'])
    controls.diagnostics(check)
    controls.prefixes(check, refs.prefixes)
    need(not pending, 'untested portable cases')
    for i in IDS:
        row = dict(driver.objects[i].report(), assemblies=2)
        print(json.dumps(row, separators=(',', ':'), sort_keys=True))


def main():
    parser = ArgumentParser(description=__doc__)
    for key in ('runtime', 'references', 'ledger', 'compiler', 'dispatch', 'scratch'):
        parser.add_argument('--'+key, required=True, type=lambda p: Path(p).resolve(strict=True))
    args = parser.parse_args()
    args.root, args.part, args.of = ROOT, 0, 1
    args.first = EXP/'hia_runtime_entries'
    args.second = EXP/'hia_runtime_entry_batch'
    source = EXP/'hia_runtime_large_arrays/large.py'
    pin(source, DRIVER)
    module = SimpleNamespace(**runpy.run_path(str(source)))
    base = EXP/'hia_runtime_business_examples'
    pin(base/'business.py', module.BASE)
    sys.path.insert(0, str(base))
    import business as biz

    rows = inventory(args.ledger)
    refs = load_refs(args.references)
    with biz.setup(args):
        exercise(biz.base, module.Driver(biz.base, rows, IDS), refs)


if __name__ == '__main__':
    main()
