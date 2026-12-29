"""Optional explicit fold proposal. Never select a producer or plan from untrusted paths."""
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory

from backend import ROOT, Rejected, admit, check, digest, read
from experiments.hia_multi_leaf.build import EMITTER, POLICY, invoke, link, verify
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_scalar_leaf import _RESERVED_EXPORTS
from hepta.hia_safe_core import SafeCoreRejected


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
        raw = read(ROOT/'experiments/hia_multi_leaf/emit.hepta')
        emitter = invoke(backend.code, raw, work)
        check(digest(emitter) == EMITTER, 'fold_emitter_identity')
        machine = invoke(emitter, plan.encode('ascii'), work)
        obj = write_elf_object(machine, [
            {'name':fn['name'], 'offset':0, 'size':len(machine), 'global':True}], [])
        check(digest(backend.ld.read_bytes()) == backend.ld_pin, 'linker_identity')
        elf = link(work, 'proposed', backend.ld, obj)
        try:
            proposal = verify(core, work, 'proposed', obj, elf, arity, POLICY)
        except SafeCoreRejected as exc:
            verdict = (exc.validation or {}).get('status', 'unsupported')
            raise Rejected('unproved_fold', verdict=verdict) from None
        check(read(work/'proposed.o') == obj and read(work/'proposed.so') == elf and
              digest(backend.ld.read_bytes()) == backend.ld_pin, 'changed_output')
    size = len(machine)
    smaller = size < ordinary['text_bytes']
    decision = ('candidate' if smaller and size <= limit else
                'retain' if ordinary['text_bytes'] <= limit else 'neither_fits')
    if decision == 'candidate':
        proposal['object_base64'] = b64encode(obj).decode('ascii')
    return dict(status='verified', decision=decision, original=ordinary, candidate=proposal,
                emitter_sha256=EMITTER, emitter_source_sha256=digest(raw), assembler_sha256=backend.pin,
                plan=plan, plan_sha256=digest(plan.encode()), target=args['target'],
                metric='linked_text_bytes', max_text_bytes=limit, text_bytes=size,
                text_byte_delta=size-ordinary['text_bytes'], container='host reference')
