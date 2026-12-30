"""Only bounded scalar arguments for the five reviewed nominal programs."""
import json

N = [0,1,2,7,16,255,256,257,1024]
SIZES = [0,1,7,255,256,4096,1 << 20,(1 << 24), (1 << 64)-1]
TASK = 'examples/hia_program/cooperative_task.hepta'
CHAIN = 'examples/hia_recursive_chain/composite_v2.hepta'


def composites(name):
    if name == 'task_case':
        yield from ([i] for i in range(256))
    elif name == 'choose':
        yield from ([flag,n] for flag in [False,True] for n in SIZES)
    elif name == 'replace':
        yield from ([n] for n in SIZES)
    elif name == 'stored':
        yield from ([flag] for flag in [False,True])
    elif name == 'chain_stored_loan':
        yield from ([n] for n in N)
    elif name == 'chain_task':
        yield from ([n,i] for n in N for i in (0,1,2,255))
        yield from ([4,i] for i in range(256))
    else:
        raise ValueError(name)


def task_refusal(raw):
    """The four state transition errors specified by test_hia_program_composite.py."""
    for key,mode in [('double_start',2),('join_pending',0),('close_running',1),('poll_complete',2)]:
        doc = json.loads(raw)
        fn = next(f for f in doc['functions'] if f['name'] == 'task_case')
        blocks = {b['id']:b for b in fn['blocks']}
        if key == 'double_start':
            blocks['begin']['ops'][1]['op'] = 'task.start'
        elif key == 'join_pending':
            b = blocks['pending_cancel']
            b['ops'] = [dict(op='task.join',args=['pending_task'],out=[dict(name='answer',type='usize')],attrs={})]
            b['term'] = dict(op='ret',values=['answer'])
        elif key == 'close_running':
            b = blocks['running_cancel']
            b['ops'] = [dict(op='task.close',args=['live_task'],out=[],attrs={}),
                        dict(op='const',args=[],out=[dict(name='answer',type='usize')],attrs={'value':0})]
            b['term'] = dict(op='ret',values=['answer'])
        else:
            blocks['finish']['ops'][0]['op'] = 'task.poll'
        yield key, [mode], json.dumps(doc, sort_keys=True, separators=(',',':')).encode()


def independent(name,args):
    if name == 'task_case':
        return {0:33, 1:13}.get(args[0],28)
    if name == 'choose':
        flag, size = args
        return (0 if size > 2**63 - 1 else size) + (0 if flag else 10)
    if name == 'stored':
        return 91
    if name == 'replace':
        return 0 if args[0] > 2**63 - 1 else args[0]
    n = args[0]
    total = sum(i & 255 for i in range(n))
    if name == 'chain_stored_loan':
        return total - ((n - 1) & 255) + 99 if n else 0
    if name == 'chain_task':
        if args[1] == 0:
            return 3_000_000
        if args[1] == 1 and n:
            return 2_000_000
        return total
    raise ValueError(name)


# Independent preflight. Each fixed variant passed the separate nominal VM and
# its primitive Core fed through the previous hia-nominal HBJ1 route.
REFUSAL_PINS = {
    'double_start': (
        '684cd44209407c35703b55eff46ff0674b3224e801adf78a361b406629fa8a18',
        'c473945d25ab06d0d0c9a4546fffb2b733e8126eb5a6b6ccbba5c7f2c3e7a747',
        '40984e778e1f05519e5e20af3054edb985edb12f1be69ed34ae0e5198c32c350'),
    'join_pending': (
        'ea156be87548b4db282ff930e0434faf316c63a7824faf15e5d8119112a0800f',
        'f6b266f91b9c6e1094a12853a453b8b19065af1c077b459ce994fd769225c739',
        '70156fa4ce5f73c5ae18096b000c125efa7c6c0fb313fdf42e8774bd179796d4'),
    'close_running': (
        '921b26648eeecc6ff90d6bdd583a960aaf9539131606027b25fbee93d9c74523',
        '4c97c97b73e0fe6d1580ad23efa6582b364d4fae3dbbc3130b5db6031869e237',
        '119723e9e2aa755df032f7b59dfa9c61b48d130622ef32c99d6989c707da124c'),
    'poll_complete': (
        '371f2f563e1730f1b21d1ce8c757a0bb86a390cd4049973af0c079185a7f4a1e',
        '5765af97139bdcac721cc563382b699a6abfaca8a6f9b45b6e389fb7d38262a3',
        'c5480c16020f031a2249fa628e863c29706447b9da9b9d6a97a320e5efb17430')
}



def allocation_failures(name):
    # These fixed paths cease making nonzero allocation attempts immediately
    # after the injected error. The VM counter and OS size policy thus agree.
    if name == 'task_case':
        for mode in [0,1,2,255]:
            yield [mode],1,7,250
    elif name == 'choose':
        for flag in [True,False]:
            yield [flag,7],1,7,0 if flag else 10
    elif name == 'stored':
        for flag in [True,False]:
            yield [flag],1,1,'allocation'
    elif name in ('chain_task','chain_stored_loan'):
        args = [[7,i] for i in (0,1,2,255)] if name == 'chain_task' else [[7]]
        for a in args:
            for number,size in [(1,1),(2,24)]:
                yield a,number,size,1_000_000 if name == 'chain_task' else 0
