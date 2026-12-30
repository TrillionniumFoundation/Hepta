"""The replay accepts only these test programs and byte snapshots."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX = (1 << 32) - 1
MAX64 = (1 << 64) - 1
FILES = ("slice", "prefix", "mix", "word", "stamp", "paint", "commit", "indirect", "clamp", "reverse", "pixel")


def corpus():
    for stem in FILES:
        yield (HERE / (stem+".hepta")).read_bytes()


def negatives():
    raw = next(corpus())
    changes = {
        "export": (b"fn copy_slice", b"exports(copy_slice)\nfn copy_slice"),
        "wrong_version": (b"program.v9", b"program.v7"),
        "missing_effect": (b"read,write,trap", b"read,trap"),
        "extra_effect": (b"read,write,trap", b"alloc,read,write,trap"),
        "extra_read": (b"output:mutbuf", b"output:mutbuf,second:readbuf"),
        "extra_write": (b"output:mutbuf", b"output:mutbuf,second:mutbuf"),
        "wrong_order": (b"input:readbuf,output:mutbuf", b"output:mutbuf,input:readbuf"),
        "third_scalar": (b"count:u32", b"count:u32,extra:u32"),
        "wrong_scalar": (b"start:u32", b"start:u8"),
        "two_mut": (b"input:readbuf", b"input:mutbuf"),
        "two_shared": (b"output:mutbuf", b"output:readbuf"),
        "write_readonly": (b"copy_range(output,input", b"copy_range(input,input"),
        "read_alias": (b"copy_range(output,input", b"copy_range(output,output"),
        "bad_count": (b"source,n)", b"source,count)"),
        "bad_target": (b"entry(init)", b"entry(missing)"),
        "checked_cast": (b'"wrap"', b'"checked"'),
        "reserved": (b"copy_slice", b"main"),
        "private": (b"copy_slice", b"_copy"),
        "long_symbol": (b"copy_slice", b"x"*64),
        "bad_arity": (b"source,n)", b"source)"),
        "wrong_return": (b"ret(count)", b"ret(output)"),
        "trailing_text": (b"end\n", b"end\nbad\n"),
    }
    for label, (old, new) in changes.items():
        if old not in raw:
            raise ValueError(label)
        yield label, raw.replace(old, new)
    data = (HERE/"mix.hepta").read_bytes()
    yield "missing_read", data.replace(b"buffer.load(data,index)", b"buffer.load(target,index)")
    yield "missing_write", data.replace(b"  _ = buffer.store(target,index,added)\n", b"")
    yield "swapped_loans", data.replace(b"body(dst,i,src", b"body(src,i,dst")
    yield "store_to_input", data.replace(b"store(target,index", b"store(data,index")
    yield "cross_block", data.replace(b"store(target,index", b"store(output,index")
    yield "has_output", data.replace(b"_ = buffer.store", b"result2:u32 = buffer.store")
    yield "embedded_tag", b"linux64\n" + raw
    yield "empty", b""


def values(n, m, *args):
    return (bytes((197*i+10) & 255 for i in range(n)),
            bytes((61*i+251) & 255 for i in range(m)), args)


def vectors(name):
    sizes = (0, 1, 2, 7, 8, 9, 15, 16, 17, 31, 63, 256, 65535)
    for n in sizes:
        if name == "copy_slice":
            yield values(n, min(n+1, 65535), n//2, n-n//2)
        elif name == "copy_prefix":
            yield values(n, n, n)
        elif name == "mix_bytes":
            yield values(n, n, MAX, MAX)
        elif name == "transfer_word":
            yield values(n, n, max(n-8, 0), max(n-8, 0))
        elif name == "stamp_bytes":
            yield values(1, n, n//2, n-n//2)
        elif name == "paint_bytes":
            yield values(1, n)
        elif name == "commit_word":
            yield values(8, n, 1)
        elif name == "indirect_copy":
            i, m = n//2, n-n//2
            raw, output, args = values(max(n, 8), n, m)
            yield i.to_bytes(8, "little")+raw[8:], output, args
        elif name == "guarded_byte":
            yield values(n, n, 0, max(n-1, 0))
        elif name == "reverse_bytes":
            yield values(n, n)
        elif name == "mix_sample":
            yield values(n, n, max(0, n-1), n//2)
    extra = {
        "copy_slice": [(0, 0, 0, 0), (0, 1, 0, 0), (3, 4, 3, 0), (3, 4, 4, 0),
                       (8, 8, 3, 5), (8, 8, 4, 5), (8, 8, 0, 8), (9, 9, MAX, 0),
                       (9, 9, 0, MAX), (65535, 65535, 1, 65534)],
        "copy_prefix": [(0, 4, 0), (4, 0, 0), (8, 9, 9), (9, 8, 9), (8, 9, 3), (1, 1, MAX)],
        "mix_bytes": [(0, 8, 0, 0), (8, 0, 0, 123), (7, 13, 0x98765432, 99), (13, 7, 1, 512)],
        "transfer_word": [(9, 12, 1, 2), (17, 21, 3, 11), (15, 8, 8, 0), (8, 15, 0, 8),
                          (8, 8, MAX, 0), (8, 8, 0, MAX)],
        "stamp_bytes": [(0, 8, 1, 3), (1, 8, 8, 0), (1, 8, 9, 0), (1, 8, 7, 2),
                        (1, 8, MAX, 0), (1, 8, 0, MAX)],
        "paint_bytes": [(0, 0), (0, 10)],
        "commit_word": [(0, 8, 0), (1, 8, 0), (8, 8, MAX), (8, 8, 0)],
        "indirect_copy": [(0, 0, 0), (7, 9, 1)],
        "guarded_byte": [(0, 1, 0, 0), (1, 0, 0, 0), (4, 8, 2, 3), (1, 1, MAX, MAX)],
        "mix_sample": [(1, 0, 0, 0), (0, 1, 0, 0), (2, 4, MAX, 0),
                       (8, 2, 1, MAX), (8, 2, 7, 1), (65535, 65535, 65534, 65534)],
        "reverse_bytes": [(5, 0), (0, 5), (6, 7), (7, 6), (256, 127)],
    }
    for v in extra[name]:
        yield values(*v)
    if name == "mix_sample":
        yield b"\x80", b"\x80", (0, 0)
        yield b"\xff", b"\xff", (0, 0)
    if name == "indirect_copy":
        for value, count in ((8, 0), (9, 0), (7, 2), (1 << 32, 1), (MAX64, 0), (MAX64, 1)):
            yield value.to_bytes(8, "little"), b"\x9b"*8, (count,)


def expected(name, data, output, args):
    """The direct model keeps any prior committed writes if a later operation traps."""
    n, m = len(data), len(output)
    out = bytearray(output)
    answer = "bounds"
    if name == "copy_slice":
        start, count = args
        if start+count <= n and 1+count <= m:
            out[1:1+count] = data[start:start+count]
            answer = count
    elif name == "copy_prefix":
        count, = args
        if count <= min(n, m):
            out[:count] = data[:count]
            answer = count
    elif name == "mix_bytes":
        mask, seed = args
        for i in range(min(n, m)):
            out[i] = (out[i]+(data[i] ^ mask)) & 255
        answer = (seed + sum(out[:min(n, m)])) & MAX
    elif name == "transfer_word":
        src, dest = args
        if src+8 <= n and dest+8 <= m:
            out[dest:dest+8] = data[src:src+8]
            answer = int.from_bytes(data[src+4:src+8], "little")
    elif name == "stamp_bytes":
        start, count = args
        if n and start+count <= m:
            out[start:start+count] = data[:1]*count
            answer = count
    elif name == "paint_bytes":
        if n:
            out[:] = data[:1]*m
            answer = m
    elif name == "commit_word":
        offset, = args
        if n and m:
            out[0] = data[0]
            if n >= 8 and offset+8 <= m:
                out[offset:offset+8] = data[:8]
                answer = offset
    elif name == "indirect_copy":
        count, = args
        if n >= 8:
            index = int.from_bytes(data[:8], "little")
            if index+count <= m and count <= n:
                out[index:index+count] = data[:count]
                answer = count
    elif name == "guarded_byte":
        src, dest = args
        answer = int(src < n and dest < m)
        if answer:
            out[dest] = data[src]
    elif name == "mix_sample":
        i, j = args
        answer = MAX
        if i < n and j < m:
            x, y = data[i], out[j]
            answer = (255-x) if x == y else (x-(x ^ y)*y) & 255
            out[j] = answer
    elif name == "reverse_bytes":
        count = min(n, m)
        out[:count] = data[::-1][:count]
        if count == n:
            answer = count
    else:
        raise ValueError(name)
    if len(out) != m:
        raise ValueError(name)
    return answer, bytes(out)
