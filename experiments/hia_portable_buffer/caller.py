"""Build the freestanding replay caller from deterministic test records."""
from hashlib import sha256
from fixtures import expected, vectors

DRIVER = r"""
typedef unsigned char byte;
typedef unsigned long long u64;
extern long protect(byte *, u64, unsigned);
enum { SPAN = 65536 };
static byte pages[SPAN * 3] __attribute__((aligned(SPAN)));
struct record {
    unsigned fn, length, mode, trap, args[4];
    u64 prefix, answer;
};
"""
MAIN = r"""
static byte datum(const struct record *r, unsigned i) {
    if (r->mode == 1) return 10;
    if (r->mode == 2) return 128;
    if (i < 8) return (byte)(r->prefix >> (8*i));
    return (byte)(197*i + 10);
}

int check_all(const char *arg) {
    unsigned trap = 0;
    for (; *arg; ++arg) trap = 10*trap + (unsigned)(*arg - '0');
    byte *data = pages + SPAN, *end = data + SPAN;
    if (protect(pages, SPAN, 0) || protect(end, SPAN, 0)) return 1;
    if (!trap) {
        const byte *last = (const byte *)~0ULL;
        for (unsigned i = 0; i < FN_COUNT; ++i) {
            const struct record r = {.fn = i};
            if (invoke(&r, 0, 1) != (2ULL<<32)
                || invoke(&r, last, 1) != (3ULL<<32)
                || invoke(&r, 0, SPAN) != (1ULL<<32)
                || invoke(&r, last, ~0ULL) != (1ULL<<32)) return 2;
        }
    }
    for (unsigned i=0; i < sizeof(samples)/sizeof(*samples); ++i) {
        const struct record *r = &samples[i];
        if (trap != r->trap) continue;
        unsigned n = r->length;
        unsigned layouts = trap ? 1 : (n ? 2 : 3);
        for (unsigned j=0; j < layouts; ++j) {
            byte *p = j == 2 ? 0 : (j == 1 ? data : end-n);
            if (protect(data, SPAN, 3)) return 3;
            for (unsigned k=0; k < n; ++k) p[k] = datum(r, k);
            if (protect(data, SPAN, 1)) return 4;
            u64 value = invoke(r,p,n);
            if (trap || value != r->answer) return 5+(int)r->fn;
        }
    }
    return trap ? 63 : 0;
}
"""


def vm_cases(program, name):
    from hepta.hia_agent_buffers import reference_observation
    records = []
    for data, args in vectors(name):
        case = dict(function=name, arguments=[dict(bytes_hex=data.hex()), *args])
        result = reference_observation(program, case, ((name, 65535),), steps=3_000_000, heap=4 << 20)
        status = result["status"]
        if status not in ("returned", "trapped"):
            raise ValueError((name, status))
        answer = result["values"][0] if status == "returned" else result["trap_code"]
        digest = sha256(data).hexdigest()
        if result["buffers"][0]["sha256"] != digest or answer != expected(name, data, args):
            raise ValueError((name, len(data), args, answer))
        n = len(data)
        mode = 1 if data == b"\n"*n else 2 if data == b"\x80"*n else 0
        prefix = int.from_bytes(data[:8], "little")
        if mode == 0 and data[8:] != bytes((197*i+10) & 255 for i in range(8, n)):
            raise ValueError("unrepresentable sample")
        records.append((name, n, mode, prefix, digest, args, answer))
    return records


def caller(arities, records):
    lines = [DRIVER, f"enum {{ FN_COUNT = {len(arities)} }};"]
    names = list(arities)
    for name, arity in arities.items():
        lines.append(f"extern u64 {name}(const byte*, u64" + ", unsigned"*arity + ");")
    lines += ["static u64 invoke(const struct record *r, const byte *p, u64 n) {",
              "    switch (r->fn) {"]
    for index, (name, arity) in enumerate(arities.items()):
        call = name+"(p,n"+"".join(f",r->args[{j}]" for j in range(arity))+")"
        lines.append(f"    case {index}: return {call};")
    lines += ["    default: return ~0ULL;", "    }", "}", "static const struct record samples[] = {"]
    traps = []
    regular = 0
    for name, n, mode, prefix, _, args, answer in records:
        target = names.index(name)
        if len(args) != arities[name]:
            raise ValueError(name)
        trap = 0
        if isinstance(answer, str):
            traps.append([name, n, list(args), answer])
            trap, answer = len(traps), 0
        else:
            regular += 2 + (n == 0)
        padded = ",".join(f"{v}u" for v in (*args, *([0]*(4-len(args)))))
        lines.append(f"    {{{target},{n},{mode},{trap},{{{padded}}},{prefix}ULL,{answer}ULL}},")
    lines += ["};", MAIN]
    return "\n".join(lines), dict(vm_snapshots=len(records), normal=regular,
                                   rejected_descriptors=4*len(names), traps=traps,
                                   total=regular+4*len(names)+len(traps))
