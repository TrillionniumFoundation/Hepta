"""Author explicit v7 record/enum workspace binding in HIA; never a runtime resolver.

The checked-in assembly is the semantic owner. Python here only uses the
existing F4 authoring lowerer to emit that assembly. No host implementation of
name resolution is provided as a fallback.
"""
import ast
import argparse
from pathlib import Path

MAGIC = int.from_bytes(b'HIATYP02', 'little')
RESULT = int.from_bytes(b'HIATYR02', 'little')
NESTED_MAGIC = int.from_bytes(b'HIATYP03', 'little')
NESTED_RESULT = int.from_bytes(b'HIATYR03', 'little')
ENUM_MAGIC = int.from_bytes(b'HIATYP07', 'little')
ENUM_RESULT = int.from_bytes(b'HIATYR07', 'little')
NONE = (1 << 64) - 1


def source_program():
    policy = r'''
def resolve(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if valid(s) == 0:
        return 4294967295
    size = result_size(s)
    work = state_at(s, 3) + uint(s, 64) * 8
    if length(o) < size or length(w) < work:
        return 4294967294
    i = 0
    while i < work:
        store(w, i, 0)
        i = i + 1
    status = declarations(s)
    if status != 0:
        return status
    entry = find_module(s, uint(s, 88), uint(s, 96))
    if entry == NONE:
        return 4294967280
    status = exports(s, w, entry)
    if status != 0:
        return status
    status = imports(s, w)
    if status != 0:
        return status
    status = references(s, w)
    if status != 0:
        return status
    if uint(s, 0) != MAGIC:
        status = layouts(s, w)
        if status != 0:
            return status
        status = exported_fields(s, w)
        if status != 0:
            return status
    status = signatures(s, w)
    if status != 0:
        return status
    status = order(s, w)
    if status != 0:
        return status
    put(w, 0, RESULT)
    if uint(s, 0) == NESTED_MAGIC:
        put(w, 0, NESTED_RESULT)
    if uint(s, 0) == ENUM_MAGIC:
        put(w, 0, ENUM_RESULT)
    put(w, 8, uint(s, 8))
    put(w, 16, uint(s, 16))
    put(w, 24, uint(s, 24))
    put(w, 32, uint(s, 32))
    put(w, 40, uint(s, 40))
    put(w, 48, uint(s, 48))
    put(w, 56, uint(s, 56))
    put(w, 64, entry)
    i = 0
    while i < uint(s, 16):
        put(w, out_at(s, 1) + i * 8, 4096 + i)
        i = i + 1
    # Only this final loop writes the public output. Refusals publish nothing.
    i = 0
    while i < size:
        store(o, i, byte(w, i))
        i = i + 1
    return size

def valid(s:readbuf) -> u64:
    if length(s) < 128 or length(s) > 8388608:
        return 0
    if uint(s, 0) != ENUM_MAGIC:
        return 0
    if uint(s, 104) != 0 or uint(s, 112) != 0 or uint(s, 120) != 0:
        return 0
    if uint(s, 8) == 0 or uint(s, 8) > 1024 or uint(s, 16) > 128:
        return 0
    if uint(s, 24) > 4096 or uint(s, 32) > 128 or uint(s, 40) > 65536:
        return 0
    if uint(s, 48) == 0 or uint(s, 48) > 128 or uint(s, 56) > 128:
        return 0
    if uint(s, 64) > 4096 or uint(s, 72) > 2048 or uint(s, 80) > 8388608:
        return 0
    if uint(s, 40) < uint(s, 72) or table(s, 9) + uint(s, 80) != length(s):
        return 0
    if name(s, uint(s, 88), uint(s, 96)) == 0:
        return 0
    i = 0
    while i < uint(s, 8):
        if name(s, row(s, 0, i, 0), row(s, 0, i, 1)) == 0:
            return 0
        i = i + 1
    if valid_types(s) == 0 or valid_functions(s) == 0:
        return 0
    i = 0
    while i < uint(s, 24):
        if row(s, 2, i, 0) >= uint(s, 8):
            return 0
        j = 1
        while j < 7:
            if name(s, row(s, 2, i, j), row(s, 2, i, j + 1)) == 0:
                return 0
            j = j + 2
        i = i + 1
    kind = 3
    while kind < 8:
        if kind != 5:
            i = 0
            while i < uint(s, 8 + kind * 8):
                if row(s, kind, i, 0) >= uint(s, 8):
                    return 0
                if name(s, row(s, kind, i, 1), row(s, kind, i, 2)) == 0:
                    return 0
                i = i + 1
        kind = kind + 1
    return 1

def valid_types(s:readbuf) -> u64:
    i = 0
    end = 0
    while i < uint(s, 16):
        if row(s, 1, i, 0) >= uint(s, 8):
            return 0
        if name(s, row(s, 1, i, 1), row(s, 1, i, 2)) == 0:
            return 0
        if name(s, row(s, 1, i, 3), row(s, 1, i, 4)) == 0:
            return 0
        count = row(s, 1, i, 6)
        if count > 16 or row(s, 1, i, 5) != end:
            return 0
        if count > uint(s, 72) - end:
            return 0
        stop = end + count
        while end < stop:
            if row(s, 8, end, 0) != i or row(s, 8, end, 3) != end:
                return 0
            if name(s, row(s, 8, end, 1), row(s, 8, end, 2)) == 0:
                return 0
            if row(s, 4, end, 0) != row(s, 1, i, 0):
                return 0
            end = end + 1
        i = i + 1
    if end != uint(s, 72):
        return 0
    return 1

def valid_functions(s:readbuf) -> u64:
    i = 0
    while i < uint(s, 48):
        if row(s, 5, i, 0) >= uint(s, 8):
            return 0
        if name(s, row(s, 5, i, 1), row(s, 5, i, 2)) == 0:
            return 0
        j = 3
        while j < 7:
            start = row(s, 5, i, j)
            count = row(s, 5, i, j + 1)
            limit = 16
            if j == 5:
                limit = 6
            if count > limit or start < uint(s, 72) or start > uint(s, 40):
                return 0
            if count > uint(s, 40) - start:
                return 0
            k = 0
            while k < count:
                if row(s, 4, start + k, 0) != row(s, 5, i, 0):
                    return 0
                k = k + 1
            j = j + 2
        i = i + 1
    return 1

def declarations(s:readbuf) -> u64:
    i = 0
    while i < uint(s, 8):
        j = 0
        while j < i:
            if equal(s, row(s, 0, i, 0), row(s, 0, i, 1), row(s, 0, j, 0), row(s, 0, j, 1)) != 0:
                return 4294967293
            j = j + 1
        i = i + 1
    i = 0
    while i < uint(s, 16):
        if reserved(s, row(s, 1, i, 1), row(s, 1, i, 2)) != 0:
            return 4294967291
        declaration_kind = token(s, row(s, 1, i, 3), row(s, 1, i, 4))
        if declaration_kind != RECORD and declaration_kind != ENUM_KIND:
            return 4294967274
        j = 0
        while j < i:
            if row(s, 1, i, 0) == row(s, 1, j, 0):
                if equal(s, row(s, 1, i, 1), row(s, 1, i, 2), row(s, 1, j, 1), row(s, 1, j, 2)) != 0:
                    return 4294967292
            j = j + 1
        i = i + 1
    i = 0
    while i < uint(s, 72):
        owner = row(s, 8, i, 0)
        # Enum fields occupy one occurrence stream. Repeated names in distinct
        # variants are legal; complete nominal admission checks each variant.
        if token(s, row(s, 1, owner, 3), row(s, 1, owner, 4)) == RECORD:
            j = row(s, 1, owner, 5)
            while j < i:
                if equal(s, row(s, 8, i, 1), row(s, 8, i, 2), row(s, 8, j, 1), row(s, 8, j, 2)) != 0:
                    return 4294967290
                j = j + 1
        i = i + 1
    i = 0
    while i < uint(s, 48):
        j = 0
        while j < i:
            if row(s, 5, i, 0) == row(s, 5, j, 0):
                if equal(s, row(s, 5, i, 1), row(s, 5, i, 2), row(s, 5, j, 1), row(s, 5, j, 2)) != 0:
                    return 4294967275
            j = j + 1
        i = i + 1
    return 0

def exports(s:readbuf, w:mutbuf, entry:u64) -> u64:
    i = 0
    while i < uint(s, 32):
        target = find_type(s, row(s, 3, i, 0), row(s, 3, i, 1), row(s, 3, i, 2))
        if target == NONE:
            return 4294967284
        if get(w, state_at(s, 0) + target * 8) != 0:
            return 4294967283
        put(w, state_at(s, 0) + target * 8, 1)
        i = i + 1
    i = 0
    while i < uint(s, 56):
        target = find_function(s, row(s, 6, i, 0), row(s, 6, i, 1), row(s, 6, i, 2))
        if target == NONE:
            return 4294967279
        if get(w, state_at(s, 1) + target * 8) != 0:
            return 4294967278
        put(w, state_at(s, 1) + target * 8, 1)
        visible = NONE
        if row(s, 6, i, 0) == entry:
            visible = target
        put(w, out_at(s, 4) + i * 8, visible)
        i = i + 1
    return 0

def imports(s:readbuf, w:mutbuf) -> u64:
    i = 0
    while i < uint(s, 24):
        origin = row(s, 2, i, 0)
        a = row(s, 2, i, 1)
        n = row(s, 2, i, 2)
        if reserved(s, a, n) != 0 or find_type(s, origin, a, n) != NONE:
            return 4294967288
        j = 0
        while j < i:
            if row(s, 2, j, 0) == origin:
                if equal(s, a, n, row(s, 2, j, 1), row(s, 2, j, 2)) != 0:
                    return 4294967288
            j = j + 1
        target_module = find_module(s, row(s, 2, i, 3), row(s, 2, i, 4))
        if target_module == NONE:
            return 4294967287
        target = find_type(s, target_module, row(s, 2, i, 5), row(s, 2, i, 6))
        if target == NONE:
            return 4294967286
        if get(w, state_at(s, 0) + target * 8) == 0:
            return 4294967285
        put(w, out_at(s, 2) + i * 8, 4096 + target)
        at = state_at(s, 2) + origin * 8
        put(w, at, get(w, at) + 1)
        i = i + 1
    i = 0
    while i < uint(s, 64):
        target = find_module(s, row(s, 7, i, 1), row(s, 7, i, 2))
        if target == NONE:
            return 4294967287
        put(w, state_at(s, 3) + i * 8, target)
        at = state_at(s, 2) + row(s, 7, i, 0) * 8
        put(w, at, get(w, at) + 1)
        i = i + 1
    return 0

def references(s:readbuf, w:mutbuf) -> u64:
    i = 0
    while i < uint(s, 40):
        origin = row(s, 4, i, 0)
        a = row(s, 4, i, 1)
        n = row(s, 4, i, 2)
        identity = scalar(s, a, n)
        if identity == 0:
            target = find_type(s, origin, a, n)
            if target != NONE:
                identity = 4096 + target
            else:
                j = 0
                while j < uint(s, 24):
                    if row(s, 2, j, 0) == origin:
                        if equal(s, a, n, row(s, 2, j, 1), row(s, 2, j, 2)) != 0:
                            identity = get(w, out_at(s, 2) + j * 8)
                    j = j + 1
        if identity == 0:
            return 4294967282
        if uint(s, 0) == MAGIC and i < uint(s, 72) and identity >= 4096:
            return 4294967289
        put(w, out_at(s, 3) + i * 8, identity)
        i = i + 1
    return 0

def layouts(s:readbuf, w:mutbuf) -> u64:
    # Reuse the private declaration result array, before publishing identities.
    # Zero is unresolved; low ten bits hold width+1 and the rest holds depth.
    done = 0
    while done < uint(s, 16):
        progressed = 0
        i = 0
        while i < uint(s, 16):
            at = out_at(s, 1) + i * 8
            if get(w, at) == 0:
                ready = 1
                width = 0
                # Existing composite enum layout is one u32 tag followed by
                # every variant payload, in declaration order, not a max union.
                if token(s, row(s, 1, i, 3), row(s, 1, i, 4)) == ENUM_KIND:
                    width = 1
                depth = 0
                start = row(s, 1, i, 5)
                count = row(s, 1, i, 6)
                j = 0
                while j < count and ready != 0:
                    identity = get(w, out_at(s, 3) + (start + j) * 8)
                    slots = 1
                    child_depth = 0
                    if identity >= 4096:
                        memo = get(w, out_at(s, 1) + (identity - 4096) * 8)
                        if memo == 0:
                            ready = 0
                        else:
                            slots = (memo & 1023) - 1
                            child_depth = memo >> 10
                    if ready != 0:
                        if slots > 512 or width > 512 - slots:
                            return 4294967271
                        width = width + slots
                        if child_depth >= 32:
                            return 4294967271
                        if child_depth + 1 > depth:
                            depth = child_depth + 1
                    j = j + 1
                if ready != 0:
                    put(w, at, (depth << 10) | (width + 1))
                    done = done + 1
                    progressed = progressed + 1
            i = i + 1
        if progressed == 0:
            return 4294967272
    return 0

def exported_fields(s:readbuf, w:mutbuf) -> u64:
    i = 0
    while i < uint(s, 16):
        if get(w, state_at(s, 0) + i * 8) != 0:
            start = row(s, 1, i, 5)
            count = row(s, 1, i, 6)
            j = 0
            while j < count:
                identity = get(w, out_at(s, 3) + (start + j) * 8)
                if identity >= 4096:
                    if get(w, state_at(s, 0) + (identity - 4096) * 8) == 0:
                        return 4294967270
                j = j + 1
        i = i + 1
    return 0

def signatures(s:readbuf, w:mutbuf) -> u64:
    i = 0
    while i < uint(s, 48):
        part = 3
        while part < 7:
            start = row(s, 5, i, part)
            count = row(s, 5, i, part + 1)
            width = 0
            j = 0
            while j < count:
                identity = get(w, out_at(s, 3) + (start + j) * 8)
                slots = 1
                if identity >= 4096:
                    slots = row(s, 1, identity - 4096, 6)
                    if uint(s, 0) != MAGIC:
                        slots = (get(w, out_at(s, 1) + (identity - 4096) * 8) & 1023) - 1
                width = width + slots
                j = j + 1
            limit = 16
            if part == 5:
                limit = 6
            if width > limit:
                return 4294967276
            part = part + 2
        i = i + 1
    i = 0
    while i < uint(s, 56):
        target = find_function(s, row(s, 6, i, 0), row(s, 6, i, 1), row(s, 6, i, 2))
        public = get(w, out_at(s, 4) + i * 8)
        # Keep the existing native scalar export ABI: zero/one result and
        # no unit parameters. Internal signatures retain six results.
        if public != NONE and row(s, 5, target, 6) > 1:
            return 4294967277
        part = 3
        while part < 7:
            j = 0
            while j < row(s, 5, target, part + 1):
                at = row(s, 5, target, part) + j
                identity = get(w, out_at(s, 3) + at * 8)
                if public != NONE:
                    if identity > 12 or (part == 3 and identity == 12):
                        return 4294967277
                if identity >= 4096:
                    # Export authority belongs to the original declaration,
                    # not an intermediate alias or the function's module.
                    if get(w, state_at(s, 0) + (identity - 4096) * 8) == 0:
                        return 4294967273
                j = j + 1
            part = part + 2
        i = i + 1
    return 0

def order(s:readbuf, w:mutbuf) -> u64:
    done = 0
    while done < uint(s, 8):
        chosen = NONE
        i = 0
        while i < uint(s, 8) and chosen == NONE:
            if get(w, state_at(s, 2) + i * 8) == 0:
                chosen = i
            i = i + 1
        if chosen == NONE:
            return 4294967281
        put(w, state_at(s, 2) + chosen * 8, NONE)
        put(w, out_at(s, 0) + done * 8, chosen)
        i = 0
        while i < uint(s, 24):
            target = get(w, out_at(s, 2) + i * 8) - 4096
            if row(s, 1, target, 0) == chosen:
                at = state_at(s, 2) + row(s, 2, i, 0) * 8
                if get(w, at) == 0 or get(w, at) == NONE:
                    return 4294967295
                put(w, at, get(w, at) - 1)
            i = i + 1
        i = 0
        while i < uint(s, 64):
            if get(w, state_at(s, 3) + i * 8) == chosen:
                at = state_at(s, 2) + row(s, 7, i, 0) * 8
                if get(w, at) == 0 or get(w, at) == NONE:
                    return 4294967295
                put(w, at, get(w, at) - 1)
            i = i + 1
        done = done + 1
    return 0

def find_module(s:readbuf, a:u64, n:u64) -> u64:
    i = 0
    while i < uint(s, 8):
        if equal(s, a, n, row(s, 0, i, 0), row(s, 0, i, 1)) != 0:
            return i
        i = i + 1
    return NONE

def find_type(s:readbuf, origin:u64, a:u64, n:u64) -> u64:
    i = 0
    while i < uint(s, 16):
        if row(s, 1, i, 0) == origin:
            if equal(s, a, n, row(s, 1, i, 1), row(s, 1, i, 2)) != 0:
                return i
        i = i + 1
    return NONE

def find_function(s:readbuf, origin:u64, a:u64, n:u64) -> u64:
    i = 0
    while i < uint(s, 48):
        if row(s, 5, i, 0) == origin:
            if equal(s, a, n, row(s, 5, i, 1), row(s, 5, i, 2)) != 0:
                return i
        i = i + 1
    return NONE

def scalar(s:readbuf, a:u64, n:u64) -> u64:
    value = token(s, a, n)
SCALAR_CASES
    # The separate version-07 owner admits the existing sixteen primitive
    # spellings; its valid() guard rejects all earlier fact protocol magics.
    if uint(s, 0) == ENUM_MAGIC:
CHAIN_TYPE_CASES
    return 0

def reserved(s:readbuf, a:u64, n:u64) -> u64:
    if scalar(s, a, n) != 0:
        return 1
    value = token(s, a, n)
CHAIN_CASES
    return 0

def token(s:readbuf, a:u64, n:u64) -> u64:
    if n > 8:
        return 0
    x = 0
    i = 0
    while i < n:
        x = x | (byte(s, table(s, 9) + a + i) << (i * 8))
        i = i + 1
    return x

def name(s:readbuf, a:u64, n:u64) -> u64:
    if n == 0 or n > 96 or a > uint(s, 80):
        return 0
    if n > uint(s, 80) - a:
        return 0
    start = table(s, 9) + a
    i = 0
    while i < n:
        ch = byte(s, start + i)
        if ch != 95 and (ch < 65 or ch > 90) and (ch < 97 or ch > 122):
            if i == 0 or ch < 48 or ch > 57:
                return 0
        i = i + 1
    if n >= 6:
        if byte(s, start) == 95 and byte(s, start + 1) == 95 and byte(s, start + 2) == 104:
            if byte(s, start + 3) == 105 and byte(s, start + 4) == 97 and byte(s, start + 5) == 95:
                return 0
    return 1

def equal(s:readbuf, a:u64, n:u64, b:u64, m:u64) -> u64:
    if n != m:
        return 0
    i = 0
    while i < n:
        if byte(s, table(s, 9) + a + i) != byte(s, table(s, 9) + b + i):
            return 0
        i = i + 1
    return 1

def stride(kind:u64) -> u64:
    if kind == 0:
        return 16
    if kind == 1 or kind == 2 or kind == 5:
        return 56
    if kind == 8:
        return 32
    return 24

def table(s:readbuf, kind:u64) -> u64:
    base = 128
    i = 0
    while i < kind:
        base = base + uint(s, 8 + i * 8) * stride(i)
        i = i + 1
    return base

def row(s:readbuf, kind:u64, index:u64, field:u64) -> u64:
    return uint(s, table(s, kind) + index * stride(kind) + field * 8)

def out_at(s:readbuf, kind:u64) -> u64:
    base = 80
    if kind >= 1:
        base = base + uint(s, 8) * 8
    if kind >= 2:
        base = base + uint(s, 16) * 8
    if kind >= 3:
        base = base + uint(s, 24) * 8
    if kind >= 4:
        base = base + uint(s, 40) * 8
    return base

def result_size(s:readbuf) -> u64:
    return out_at(s, 4) + uint(s, 56) * 8

def state_at(s:readbuf, kind:u64) -> u64:
    base = result_size(s)
    if kind >= 1:
        base = base + uint(s, 16) * 8
    if kind >= 2:
        base = base + uint(s, 48) * 8
    if kind >= 3:
        base = base + uint(s, 8) * 8
    return base

def uint(s:readbuf, at:u64) -> u64:
    x = 0
    i = 0
    while i < 8:
        x = x | (byte(s, at + i) << (i * 8))
        i = i + 1
    return x

def get(w:mutbuf, at:u64) -> u64:
    x = 0
    i = 0
    while i < 8:
        x = x | (byte(w, at + i) << (i * 8))
        i = i + 1
    return x

def put(w:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(w, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''
    scalars = ('u8', 'u16', 'u32', 'u64', 'usize', 'i8', 'i16', 'i32', 'i64', 'isize', 'bool', 'unit')
    cases = '\n'.join(f'    if value == {int.from_bytes(name.encode(), "little")}:\n        return {i + 1}'
                      for i, name in enumerate(scalars))
    resources = '\n'.join(f'    if value == {int.from_bytes(name.encode(), "little")}:\n        return 1'
                          for name in ('readbuf', 'mutbuf', 'buffer', 'chain'))
    resource_types = '\n'.join(f'        if value == {int.from_bytes(name.encode(), "little")}:\n            return {13 + i}'
                               for i, name in enumerate(('buffer', 'readbuf', 'mutbuf', 'chain')))
    return (policy.replace('SCALAR_CASES', cases).replace('CHAIN_CASES', resources)
            .replace('CHAIN_TYPE_CASES', resource_types)
            .replace('RECORD', str(int.from_bytes(b'record', 'little')))
            .replace('ENUM_KIND', str(int.from_bytes(b'enum', 'little')))
            .replace('ENUM_RESULT', str(ENUM_RESULT)).replace('ENUM_MAGIC', str(ENUM_MAGIC))
            .replace('NESTED_RESULT', str(NESTED_RESULT)).replace('NESTED_MAGIC', str(NESTED_MAGIC))
            .replace('RESULT', str(RESULT)).replace('MAGIC', str(MAGIC)).replace('NONE', str(NONE)))


def document():
    from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8', 'module': 'enum_workspace',
                                  'functions': functions})


if __name__ == '__main__':
    from hepta.hia_agent_assembly import render_assembly
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    target = args.output or Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_enum_workspace.hepta'
    raw = render_assembly(document()).encode()
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('checked-in typed workspace HIA differs from its authoring source')
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
    print(target.name, len(raw))
