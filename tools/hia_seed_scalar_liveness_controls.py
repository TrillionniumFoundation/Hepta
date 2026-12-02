"""Independent numeric-wire controls for scalar liveness and RAX forwarding."""
import random
import struct

from tools.qualify_hia_seed_cold_backend import Wire, fixture

COMMUTATIVE = (1, 3, 12, 13, 14, 16, 17, 22, 23)
OPS = (1, 2, 3, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21,
       22, 23, 24, 25, 27)


def scalar(wire, opcode, target, left, right=0, third=0, width=64, typ=9):
    site = len(wire.commands)
    wire.op(opcode, target, left, right, third, width, 0, typ)
    return site


def result(wire, slot):
    wire.snapshot([slot], 8)
    wire.returned(slot)


def row(name, wire, expected, sites=(), *, trap=False, fallback=False):
    start = 64 + 8 * len(wire.functions)
    return {
        "name": name, "wire": wire.pack(), "source": b"input-preserved",
        "expected": struct.pack("<Q", expected & ((1 << 64)-1)) if not trap else b"\xa5"*8,
        "return": expected & 0xffffffff, "trap": trap,
        "expected_sites": [start + 64 * site for site in sites],
        "byte_identical_fallback": fallback,
    }


def scalar_cases():
    rng = random.Random(0xAA64CE9)
    for width, typ in ((1, 0), (8, 6), (16, 7), (32, 8), (64, 9)):
        mask = (1 << width) - 1
        pairs = [(0, 0), (mask, 1), (mask, mask),
                 (rng.getrandbits(width), rng.getrandbits(width))]
        for opcode in OPS:
            for case, (a, b) in enumerate(pairs):
                if opcode in (9, 10):
                    b %= width
                c = rng.getrandbits(width)
                expected = {
                    1: lambda: a+b, 2: lambda: a-b, 3: lambda: a*b,
                    9: lambda: a<<b, 10: lambda: a>>b,
                    12: lambda: a&b, 13: lambda: a|b, 14: lambda: a^b,
                    15: lambda: ~a, 16: lambda: int(a==b), 17: lambda: int(a!=b),
                    18: lambda: int(a<b), 19: lambda: int(a<=b),
                    20: lambda: int(a>b), 21: lambda: int(a>=b),
                    22: lambda: a&b, 23: lambda: a|b, 24: lambda: int(a==0),
                    25: lambda: a, 27: lambda: b if a else c,
                }[opcode]() & mask
                for side in ("left", "right"):
                    wire = Wire(12)
                    wire.label("entry", function=True)
                    for slot, value in ((3, a), (4, b), (5, c)):
                        wire.constant(slot, value)
                    slot = 3 if side=="left" else 4
                    producer = scalar(wire, 25, slot, slot, width=width, typ=typ)
                    scalar(wire, opcode, 6, 3, 4, 5, width, typ)
                    result(wire, 6)
                    eligible = side=="left" or opcode in COMMUTATIVE
                    yield row(f"scalar-{side}-{width}-{opcode}-{case}", wire, expected,
                              [producer] if eligible else (), fallback=not eligible)


def cfg_cases():
    def base():
        wire=Wire(12)
        wire.label("entry", function=True)
        wire.constant(3, 7); wire.constant(4, 5)
        return wire

    for gap in range(10):
        wire=base(); producer=scalar(wire,25,5,3)
        for index in range(gap):wire.constant(7,index+20)
        scalar(wire,1,6,5,4); result(wire,6)
        yield row("constant-gap-"+str(gap),wire,12,[producer]if gap<=8 else(),fallback=gap>8)

    for name, opcode, left, right, third, expected in (
        ("duplicate-operands",1,5,5,0,14),
        ("noncommutative-right",2,4,5,0,-2),
        ("select-third",27,4,3,5,7),
    ):
        wire=base(); scalar(wire,25,5,3)
        scalar(wire,opcode,6,left,right,third); result(wire,6)
        yield row(name,wire,expected,fallback=True)

    wire=base(); scalar(wire,25,5,3); wire.constant(5,41)
    scalar(wire,1,6,5,4); result(wire,6)
    yield row("constant-redefines-producer",wire,46,fallback=True)

    wire=base(); scalar(wire,25,5,3); scalar(wire,1,6,5,4); result(wire,5)
    yield row("live-after-consumer",wire,7,fallback=True)

    for target in ("consumer","constant"):
        wire=base(); wire.constant(5,100)
        wire.jump(target,[0,1,2,3,4,5])
        scalar(wire,25,5,3)
        wire.label("constant"); wire.constant(7,9)
        wire.label("consumer"); scalar(wire,1,6,5,4); result(wire,6)
        yield row("forward-entry-"+target,wire,105,fallback=True)

    wire=base(); wire.constant(5,100); wire.jump("later",[0,1,2,3,4,5])
    scalar(wire,25,5,3)
    wire.label("consumer"); scalar(wire,1,6,5,4); result(wire,6)
    wire.label("later"); wire.jump("consumer",[0,1,2,3,4,5])
    yield row("backward-consumer-entry",wire,105,fallback=True)

    for condition in (0,1):
        wire=base(); wire.constant(7,condition)
        scalar(wire,25,5,3); scalar(wire,1,6,5,4)
        wire.branch(7,"reads-producer","reads-result",[0,1,2],[0,1,2])
        wire.label("reads-producer"); result(wire,5)
        wire.label("reads-result"); result(wire,6)
        yield row("live-on-one-successor-"+str(condition),wire,7 if condition else 12,fallback=True)

    wire=base(); producer=scalar(wire,25,5,3); scalar(wire,1,6,5,4)
    wire.jump("after",[0,1,2,6])
    wire.label("after"); wire.constant(5,99); result(wire,3)
    yield row("successor-overwrites-slot",wire,12,[producer])

    wire=base(); scalar(wire,25,5,3); scalar(wire,1,6,5,4)
    wire.jump("after",[0,1,2,5])
    wire.label("after"); result(wire,3)
    yield row("edge-argument-keeps-slot",wire,7,fallback=True)

    wire=base(); scalar(wire,25,5,3); scalar(wire,1,6,5,4)
    wire.jump("after",[0,1,2,5,6])
    wire.label("after"); scalar(wire,2,7,3,4); result(wire,7)
    yield row("parallel-edge-argument-keeps-slot",wire,-5,fallback=True)

    for live in (False,True):
        wire=base();wire.constant(5,100);wire.constant(9,1)
        wire.label("loop")
        if live:scalar(wire,1,7,5,4)
        producer=scalar(wire,25,5,3);scalar(wire,1,6,5,4)
        wire.branch(9,"again","done",[0,1,2],[0,1,2])
        wire.label("again");wire.constant(9,0);wire.jump("loop",[0,1,2])
        wire.label("done");result(wire,7 if live else 6)
        yield row("backedge-"+("live"if live else"dead"),wire,12,()if live else[producer],fallback=live)

    for kept in (False,True):
        wire=base();producer=scalar(wire,25,5,3);scalar(wire,1,6,5,4)
        wire.call(1,[0,1,2,5 if kept else 6],6 if kept else 5)
        result(wire,6 if kept else 5)
        wire.label("callee",function=True);wire.returned(3)
        yield row("call-"+("reads-slot"if kept else"overwrites-slot"),wire,7 if kept else 12,
                  ()if kept else[producer],fallback=kept)

    wire=base();scalar(wire,25,5,3);scalar(wire,1,6,5,4)
    wire.snapshot([5],8);wire.returned(6)
    yield row("resource-reads-slot",wire,7,fallback=True)|{"return":12}

    # A control transfer may preserve any nonparameter virtual slot. One byte
    # of this later use is enough to prohibit removing the predecessor spill.
    wire=base();scalar(wire,25,5,3);scalar(wire,1,6,5,4)
    wire.jump("one",[0,1,2])
    for block in ("one","two","three"):
        wire.label(block)
        if block!="three":wire.jump("two"if block=="one"else"three",[0,1,2])
    result(wire,5)
    yield row("transitive-successor-use",wire,7,fallback=True)

    for blocks in (128,129):
        wire=base();producer=scalar(wire,25,5,3);scalar(wire,1,6,5,4)
        for index in range(1,blocks):
            wire.jump("block-"+str(index),[0,1,2])
            wire.label("block-"+str(index))
        result(wire,6)
        yield row("optimizer-block-bound-"+str(blocks),wire,12,[producer]if blocks==128 else(),
                  fallback=blocks>128)

    # At most 1 MiB of source/output and 2048 virtual registers remain admitted.
    # Exceeding the optimizer work cap must retain valid compilation.
    wire=base()
    for _ in range(4096):
        scalar(wire,25,5,3);scalar(wire,1,6,5,4)
    result(wire,6)
    item=row("optimizer-work-cap",wire,12,fallback=True)
    item["work_cap_reached"]=True
    yield item

    wire=base()
    wire.call(1,[0,1,2],7)
    producer=scalar(wire,25,5,3);scalar(wire,1,6,5,4)
    wire.returned(6)
    wire.label("large-callee",function=True)
    wire.constant(3,7);wire.constant(4,5)
    for _ in range(4096):
        scalar(wire,25,5,3);scalar(wire,1,6,5,4)
    result(wire,6)
    item=row("work-cap-preserves-earlier-function-bits",wire,12,[producer])
    item["work_cap_reached"]=True
    yield item


def trap_cases():
    for width,typ in ((1,0),(8,6),(16,7),(32,8),(64,9)):
        for opcode in (9,10):
            wire=Wire(12)
            wire.label("entry",function=True)
            wire.constant(3,1);wire.constant(4,width)
            producer=scalar(wire,25,3,3,width=width,typ=typ)
            scalar(wire,opcode,6,3,4,width=width,typ=typ)
            result(wire,6)
            yield row(f"shift-trap-{width}-{opcode}",wire,0,[producer],trap=True)


def parallel_cases():
    rng=random.Random(0xED6ECA11)
    for count in (1,2,3,7,31,61):
        values=[rng.getrandbits(64)for _ in range(count)]
        maps=(list(range(count)),list(reversed(range(count))),list(range(1,count))+[0],[0]*count)
        for index,mapping in enumerate(maps):
            for mode in ("jump","call","branch"):
                wire,expected,value=fixture(values,mapping,mode,condition=index&1,registers=2048)
                yield {"name":f"parallel-{count}-{index}-{mode}","wire":wire,"source":b"source",
                       "expected":expected,"return":value,"trap":False,"expected_sites":None,
                       "byte_identical_fallback":False}
        mapping=[0]+list(range(2,count))+([1]if count>1 else[])
        wire,expected,value=fixture(values,mapping,"loop",iterations=17,registers=2048)
        yield {"name":f"parallel-loop-{count}","wire":wire,"source":b"source",
               "expected":expected,"return":value,"trap":False,"expected_sites":None,
               "byte_identical_fallback":False}


def cases():
    yield from scalar_cases()
    yield from cfg_cases()
    yield from parallel_cases()
    yield from trap_cases()
