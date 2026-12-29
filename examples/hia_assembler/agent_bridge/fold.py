"""Optional explicit fold proposal. Never select a producer or plan from untrusted paths."""
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory

from backend import ROOT, Rejected, admit, check, digest, read
from experiments.hia_multi_leaf.build import POLICY, invoke, link, verify
from hepta.hia_scalar_leaf import _RESERVED_EXPORTS
from hepta.hia_safe_core import SafeCoreRejected


EMITTER = '76bbbeb3ae20010b78065335b7536351d0486ffe30540d500ed5556f6a74f79d'
SOURCE = 'e660b129e6ae9b558d43a14c460d33cef6b194867c8a3b731b2b3015d370c1ea'


def propose(backend, args):
    check(set(args) == {'target', 'source', 'source_sha256', 'plan', 'max_text_bytes'}, 'fold_shape')
    check(digest(args['source'].encode()) == args['source_sha256'], 'stale_source')
    plan, limit = args['plan'], args['max_text_bytes']
    check(type(limit) is int and 1 <= limit <= 65536, 'budget')
    admitted = admit(args['source'], 'source')
    _, core, _ = admitted
    fn, = core.as_dict()['functions']
    arity = len(fn['params'])
    check(fn['name'] not in _RESERVED_EXPORTS and 2 <= arity <= 6, 'fold_export')
    check(type(plan) is str and len(plan) == 2*arity-1 and plan[::2] == 'abcdef'[:arity] and
          set(plan[1::2]) <= {'+', '-'}, 'fold_arguments')
    ordinary = backend.build(admitted)
    with TemporaryDirectory() as folder:
        work = Path(folder)
        raw = read(ROOT/'experiments/hia_multi_leaf/native/object.hepta')
        check(digest(raw) == SOURCE, 'fold_source_identity')
        emitter = invoke(backend.code, raw, work)
        check(digest(emitter) == EMITTER, 'fold_emitter_identity')
        packet = (plan + ':' + fn['name']).encode('ascii')
        obj = invoke(emitter, packet, work)
        check(0 < len(obj) <= 872, 'fold_container')
        check(digest(backend.ld.read_bytes()) == backend.ld_pin, 'linker_identity')
        elf = link(work, 'proposed', backend.ld, obj)
        try:
            proposal = verify(core, work, 'proposed', obj, elf, arity, POLICY)
        except SafeCoreRejected as exc:
            verdict = (exc.validation or {}).get('status', 'unsupported')
            raise Rejected('unproved_fold', verdict=verdict) from None
        check(read(work/'proposed.o') == obj and read(work/'proposed.so') == elf and
              digest(backend.ld.read_bytes()) == backend.ld_pin, 'changed_output')
        from hepta.hia_safe_core_elf import _ELF
        size = _ELF(elf, 3).section('.text', 1)['size']
        check(size == 8 + arity*3, 'fold_extent')
    smaller = size < ordinary['text_bytes']
    decision = ('candidate' if smaller and size <= limit else
                'retain' if ordinary['text_bytes'] <= limit else 'neither_fits')
    if decision == 'candidate':
        proposal['object_base64'] = b64encode(obj).decode('ascii')
    return dict(status='verified', decision=decision, original=ordinary, candidate=proposal,
                emitter_sha256=EMITTER, emitter_source_sha256=digest(raw), assembler_sha256=backend.pin,
                plan=plan, plan_sha256=digest(plan.encode()), target=args['target'],
                metric='linked_text_bytes', max_text_bytes=limit, text_bytes=size,
                text_byte_delta=size-ordinary['text_bytes'], container='HIA ET_REL',
                object_bytes=len(obj), packet_sha256=digest(packet))
