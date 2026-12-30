"""Emit the C ABI test caller on the SDK host. The packet supplies data, never C code for the tests."""
import re


def need(value, msg):
    if not value:
        raise ValueError(msg)


SUPPORT = """
struct test_case {
    uint64_t args[6], expected;
    const char *input, *output, *after;
    unsigned n, m;
};
"""

BUFFERS = """
enum { HIA_SDK_GUARD=16, HIA_SDK_CAPACITY=65536+2*HIA_SDK_GUARD };
static void HIA_SDK_reset_bytes(uint8_t *block, const char *HIA_SDK_src, unsigned n) {
    memset(block, 0xa5, HIA_SDK_CAPACITY);
    memcpy(block+HIA_SDK_GUARD, HIA_SDK_src, n);
}
static int HIA_SDK_differs(const uint8_t *block, const char *expected, unsigned n) {
    if (memcmp(block+HIA_SDK_GUARD, expected, n)) return 1;
    for (unsigned i=0; i<HIA_SDK_GUARD; ++i) if (block[i]!=0xa5) return 1;
    for (unsigned i=n+HIA_SDK_GUARD; i<HIA_SDK_CAPACITY; ++i) if (block[i]!=0xa5) return 1;
    return 0;
}
"""


def caller(programs):
    headers = ["#include <stdint.h>", "#include <string.h>"]
    literals, groups, totals = {}, [], {}
    borrowed = False

    def ref(raw):
        data = bytes.fromhex(raw)
        need(len(data) <= 65535, "buffer extent")
        if data not in literals:
            literals[data] = "HIA_SDK_DATA_"+str(len(literals))
        return literals[data]

    def word(val):
        need(type(val) is int and 0 <= val < 1 << 64, "test data domain")
        return "UINT64_C("+str(val)+")"

    total = 0
    for idx, spec in enumerate(programs):
        api = spec["api"]
        name = api["name"]
        need(re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,62}", name) and name not in ("main","kit_example"),
             "test symbol")
        headers.append('#include "'+name+'.h"')
        params = api["params"]
        nbuf = params.count("readbuf")+params.count("mutbuf")
        need(0 <= nbuf <= 2 and params[:nbuf] == ["readbuf","mutbuf"][:nbuf], "roots")
        borrowed |= nbuf > 0
        narg = len(params)-nbuf
        need(0 <= narg <= 6-2*nbuf and spec["calls"], "parameters and test count")
        prefix = ["HIA_SDK_src+HIA_SDK_GUARD","HIA_SDK_v->n","HIA_SDK_dst+HIA_SDK_GUARD","HIA_SDK_v->m"][:2*nbuf]
        arguments = prefix+["HIA_SDK_v->args["+str(i)+"]" for i in range(narg)]
        invoke = name+"("+",".join(arguments)+")"
        lines = [f"static int HIA_SDK_TEST_{idx}(void) {{",
                 "    static const struct test_case HIA_SDK_cases[] = {"]
        for case in spec["calls"]:
            roots = case["bytes"]
            need(len(roots)==(0,1,3)[nbuf] and len(case["args"]) == narg, "argument count")
            if nbuf == 2:
                need(len(roots[1]) == len(roots[2]), "postimage extent")
            fields = ["{"+(",".join(map(word, case["args"])) or "0")+"}", word(case["value"])]
            fields += [ref(x) for x in roots]+["0"]*(3-len(roots))
            fields += [str(len(x)//2) for x in roots[:2]]+["0"]*(2-nbuf)
            lines.append("        {"+", ".join(fields)+"},")
        lines.append("    };")
        if nbuf:
            lines.append("    uint8_t HIA_SDK_src[HIA_SDK_CAPACITY];")
        if nbuf == 2:
            lines.append("    uint8_t HIA_SDK_dst[HIA_SDK_CAPACITY];")
        lines.extend(("    for (unsigned HIA_SDK_j=0; HIA_SDK_j<sizeof(HIA_SDK_cases)/sizeof(HIA_SDK_cases[0]); ++HIA_SDK_j) {",
                      "        const struct test_case *HIA_SDK_v = &HIA_SDK_cases[HIA_SDK_j];"))
        if nbuf:
            lines.append("        HIA_SDK_reset_bytes(HIA_SDK_src, HIA_SDK_v->input, HIA_SDK_v->n);")
        if nbuf == 2:
            lines.append("        HIA_SDK_reset_bytes(HIA_SDK_dst, HIA_SDK_v->output, HIA_SDK_v->m);")
        tests = [invoke+" != HIA_SDK_v->expected"]
        if nbuf:
            tests.append("HIA_SDK_differs(HIA_SDK_src, HIA_SDK_v->input, HIA_SDK_v->n)")
        if nbuf == 2:
            tests.append("HIA_SDK_differs(HIA_SDK_dst, HIA_SDK_v->after, HIA_SDK_v->m)")
        lines.extend(("        if ("+" || ".join(tests)+") return 1;", "    }"))
        statuses = []
        if nbuf:
            lines.append('    HIA_SDK_reset_bytes(HIA_SDK_src, "", 0);')
            statuses.extend([(1, ["HIA_SDK_src+HIA_SDK_GUARD","65536"]), (2, ["0","1"])])
        if nbuf == 2:
            lines.append('    HIA_SDK_reset_bytes(HIA_SDK_dst, "", 0);')
            statuses = [(code, xs+["HIA_SDK_dst+HIA_SDK_GUARD","1"]) for code,xs in statuses]
            statuses.extend([(1, ["HIA_SDK_src+HIA_SDK_GUARD","1","HIA_SDK_dst+HIA_SDK_GUARD","65536"]),
                             (2, ["HIA_SDK_src+HIA_SDK_GUARD","1","0","1"]),
                             (4, ["HIA_SDK_src+HIA_SDK_GUARD","1","HIA_SDK_src+HIA_SDK_GUARD","1"])])
        for code, xs in statuses:
            invoke = name+"("+",".join(xs+["0"]*narg)+")"
            lines.append(f"    if ({invoke} != (UINT64_C({code}) << 32)) return 1;")
            if nbuf:
                lines.append('    if (HIA_SDK_differs(HIA_SDK_src, "", 0)) return 1;')
            if nbuf == 2:
                lines.append('    if (HIA_SDK_differs(HIA_SDK_dst, "", 0)) return 1;')
        lines.extend(("    return 0;", "}"))
        groups.append("\n".join(lines))
        totals[name] = {"vm": len(spec["calls"]), "descriptor": [code for code, _ in statuses]}
        total += len(spec["calls"]) + len(statuses)

    parts = headers + [SUPPORT]
    if borrowed:
        parts.append(BUFFERS)
    for data, label in literals.items():
        parts.append("static const char "+label+"[] =")
        for off in range(0, len(data), 64):
            parts.append('    "'+"".join("\\x%02x"%x for x in data[off:off+64])+'"')
        parts.append('    "";')
    parts += groups
    parts.append("int kit_example(void) {")
    for idx in range(len(groups)):
        parts.append(f"    if (HIA_SDK_TEST_{idx}()) return {idx+1};")
    parts += ["    return 0;", "}", "#ifdef HIA_LOCAL_MAIN", "#include <stdio.h>",
              "int main(void) {", "    int code = kit_example();", "    if (code) return code;",
              f'    puts("passed {total} calls");', "    return 0;", "}", "#endif", ""]
    return "\n".join(parts).encode(), totals
