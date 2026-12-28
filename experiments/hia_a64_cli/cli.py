"""Emit a raw stdin/stdout HIA compiler and checked freestanding entry."""
import ast
from types import FunctionType, SimpleNamespace
from plan import r, need, pin
from observer import CONDITIONS, MAX, ORIG
import cold
import observer
import layout
import compose


def program(sparse=False):
    """Select the existing guarded ABI sequence and add bounded Unix I/O."""
    template = observer.program()
    need(not sparse and len(template)==721 and template[38]==("jump","limits",0,0)
         and template[95]==("call","fill",0,0) and template[317]==("str",0,19,80)
         and template[361]==("label","transfer",0,0) and template[632]==("call","transfer",0,0),
         "frozen ABI blocks")
    rows = template[:39]  # process limits, x19 = STATE

    def op(name,d=0,a=0,b=0):
        rows.append((name,d,a,b))

    def jump(dest,cc=None):
        if cc is not None:
            op("skip",CONDITIONS[cc]^1)
        op("jump",dest)

    def imm(rd,n):
        op("movz",rd,0,n&65535)
        for i in (1,2,3):
            v = (n>>(16*i))&65535
            if v:
                op("movk",rd,i,v)

    def test(index,word,fail):
        for i,ch in enumerate(word):
            op("ldrb",9,index,i)
            op("cmp_i",9,ch)
            jump(fail,"ne")

    def absent(offset,label):
        op("ldr",9,19,offset)
        op("cmp_i",9,0)
        jump(label,"eq")

    # Optional --audit on stderr, then optional --cursor=N for an exact
    # output capacity and a single u64 workspace cursor. Parse bytewise.
    op("ldr",20,31,0)
    op("cmp_i",20,1)
    jump("batch","lo")
    jump("args_done","eq")
    op("cmp_i",20,3)
    jump("batch","hi")
    op("ldr",21,31,16)
    test(21,b"--audit\0","capacity")
    imm(9,1)
    op("str",9,19,160)
    op("cmp_i",20,2)
    jump("args_done","eq")
    op("ldr",21,31,24)
    op("sub_i",20,20,1)
    op("label","capacity")
    op("cmp_i",20,2)
    jump("batch","ne")
    test(21,b"--cursor=","batch")
    op("add_i",21,21,9)
    op("ldrb",9,21)
    op("cmp_i",9,49)
    jump("batch","lo")
    imm(11,0)
    imm(12,10)
    imm(13,MAX)
    op("label","digit_arg")
    op("ldrb",9,21)
    op("cmp_i",9,0)
    jump("arg_ok","eq")
    op("sub_i",9,9,48)
    op("cmp_i",9,9)
    jump("batch","hi")
    op("mul",11,11,12)
    op("add",11,11,9)
    op("cmp",11,13)
    jump("batch","hi")
    op("add_i",21,21,1)
    jump("digit_arg")
    op("label","arg_ok")
    op("str",11,19,168)
    op("label","args_done")
    op("call","readback")

    # Read to EOF with a one-byte probe beyond the cap. The original
    # allocation includes separate space for it. Failed reads never invoke HIA.
    imm(20,ORIG)
    imm(21,MAX+1)
    imm(24,0)
    imm(10,8)
    op("label","receive")
    imm(0,0)
    op("add",1,20,24)
    op("sub",2,21,24)
    imm(8,63)
    op("svc")
    op("cmp_i",0,0)
    jump("received","eq")
    jump("read_positive","gt")
    imm(11,-4)
    op("cmp",0,11)
    jump("io","ne")
    op("cmp_i",10,0)
    jump("io","eq")
    op("sub_i",10,10,1)
    jump("receive")
    op("label","read_positive")
    op("cmp",0,2)
    jump("io","hi")
    op("add",24,24,0)
    op("cmp",24,21)
    jump("extra","hs")
    jump("receive")
    op("label","received")
    imm(25,MAX)
    imm(26,MAX)
    absent(168,"ordinary")
    op("ldr",25,19,168)
    imm(26,8)
    op("label","ordinary")
    imm(27,0)
    imm(9,1<<32)
    op("mul",9,9,25)
    op("add",9,9,24)
    op("str",9,19,16)
    op("str",26,19,24)
    # Original buffer fill, input copy, ABI and guards, including canaries.
    rows.extend(template[90:318])
    absent(160,"after_record")
    imm(0,2)
    op("add_i",1,19,64)
    imm(2,24)
    op("call","transfer")
    op("label","after_record")
    op("call","readback")
    op("ldr",24,19,64)
    op("ldr_w",25,19,20)
    absent(168,"check_size")
    op("cmp_i",24,0)
    jump("refused","ne")
    op("ldr",9,19,104)
    op("ldr",24,9,0)
    op("label","check_size")
    op("cmp",24,25)
    jump("refused","hi")
    imm(0,1)
    op("ldr",1,19,96)
    op("add_i",2,24,0)
    op("call","transfer")
    imm(0,0)
    jump("finish")
    op("label","refused")
    imm(0,75)
    jump("finish")

    # Output and optional side channel both use write(2).
    rows.extend(template[361:363])
    imm(8,64)
    rows.extend(template[364:629])
    absent(160,"readback_done")
    imm(0,2)
    rows.extend(template[630:633])
    op("label","readback_done")
    rows.extend(template[633:])
    return rows


def bind(fn,**kw):
    return FunctionType(fn.__code__,{**fn.__globals__,**kw},fn.__name__,fn.__defaults__,fn.__closure__)


def reader():
    # Same assembly reader with its source at offset zero.
    text = compose.reader.TEXT+"\ndef opcode(s:readbuf, w:mutbuf) -> u64:\n"
    text = compose.rewrite(text,"funcs == 128","funcs == 192")
    for i,key in enumerate(compose.TAGS[6:],6):
        text += f'    if take(s, w, "{key}(") == 1:\n        return {i}\n'
    nodes = ast.parse(text+"    fail(w)\n    return 0\n")
    for node in ast.walk(nodes):
        if isinstance(node,ast.Call) and node.func.id in ("take","want"):
            compose.literals(node,2,"eat" if node.func.id=="take" else "must",32)
    return nodes.body


def ordinary(a,b,src):
    return src[:src.index(a)]+src[src.index(b):]


def compiler():
    # Keep the live block arguments within the original selfhost limit
    # of sixteen. Read four immutable packet fields after the slot loop.
    nodes = compose.compiler_input()
    original, = (n for n in nodes if n.name=="index_rows")
    loop, = (n for n in original.body if isinstance(n,ast.While))
    fields = [n for n in loop.body if isinstance(n,ast.Assign) and n.targets[0].id in ("tag","d","imm","width")]
    need(len(fields)==4,"packet row fields")
    for n in fields:
        loop.body.remove(n)
    i = next(i for i,n in enumerate(loop.body) if isinstance(n,ast.While))
    loop.body[i+1:i+1] = fields
    return nodes


def source(edited=False):
    # The HIA entry always consumes raw assembly and returns an executable.
    body = ordinary("    if length(s) < 40","    k = widen",cold.START)
    body = ordinary("    if mode == 1","    store_word(w, 1048568",body)
    body = ordinary("    if mode == 2","    used = 8192",body)
    rec = bind(cold.records,observer=SimpleNamespace(program=program))
    run = bind(cold.runtime,records=rec)
    nodes = [*ast.parse(body).body,*ast.parse(compose.MAIN).body[1:3],*reader(),*compiler(),
             *ast.parse(cold.ASSEMBLE).body,*run()]
    need(len({n.name for n in nodes})==len(nodes),"unique symbols")
    text = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return cold.author.source(edited=edited,text=text,module="native64_cli")


def standalone(text):
    spec = SimpleNamespace(program=program,START=observer.START,TEXT=observer.TEXT)
    independent = bind(layout.entry,observer=spec)
    return bind(layout.expected,entry=independent)(text)[0]


def product(source,edited=False):
    typed = r.wide.admit(source)
    text = r.n.encoding.reference(typed,edited=edited)
    return standalone(text),text
