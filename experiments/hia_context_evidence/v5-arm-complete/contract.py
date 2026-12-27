"""Closed, typed expression language for proof-only contracts on one pure scalar leaf."""
import re

HEADER = "hia-leaf-contract.v1"
# (result sort, left-to-right operand sorts). b = predicate, w = unsigned 64-bit word.
SIG = {"add": "www", "sub": "www", "mul": "www", "and": "www", "or": "www", "xor": "www",
       "eq": "bww", "ult": "bww", "ule": "bww", "all": "bbb", "any": "bbb", "not": "bb",
       "ite": "wbww"}
X64 = "x86_64-unknown-linux-gnu"
MAXWORD = (1 << 64) - 1


class Error(ValueError):
    def __init__(self, code, line=0, **context):
        self.details = dict(code=code, phase="contract", line=line, **context)
        super().__init__(str(self.details))


def require(ok, code, line=0, **context):
    if not ok:
        raise Error(code, line, **context)


def natural(token, line, lower=0, upper=MAXWORD):
    require(re.fullmatch("0|[1-9][0-9]{0,19}", token), "decimal", line)
    n = int(token)
    require(lower <= n <= upper, "range", line, minimum=lower, maximum=upper)
    return n


def expression(tokens, params, sort, line, z):
    """Prefix notation, no implicit casts, SMT injection, or result reference."""
    require(1 <= len(tokens) <= 96, "expression_size", line)
    operators = {
        "add": lambda x, y: x+y, "sub": lambda x, y: x-y, "mul": lambda x, y: x*y,
        "and": lambda x, y: x & y, "or": lambda x, y: x | y, "xor": lambda x, y: x ^ y,
        "eq": lambda x, y: x == y, "ult": z.ULT, "ule": z.ULE, "all": z.And, "any": z.Or,
        "not": z.Not, "ite": z.If,
    }

    def parse(pos, expected, depth):
        require(depth <= 16 and pos < len(tokens), "expression_shape", line, token=pos+1)
        tok = tokens[pos]
        pos += 1
        if tok in SIG:
            ret, *argtypes = SIG[tok]
            require(ret == expected, "sort", line, token=pos, expected=expected)
            terms = []
            for arg in argtypes:
                val, pos = parse(pos, arg, depth+1)
                terms.append(val)
            return operators[tok](*terms), pos
        if tok in ("true", "false"):
            require(expected == "b", "sort", line, token=pos)
            return z.BoolVal(tok == "true"), pos
        require(expected == "w", "sort", line, token=pos)
        if tok.startswith("$"):
            require(tok[1:] in params, "unbound_input", line, token=pos, allowed=list(params))
            return params[tok[1:]], pos
        return z.BitVecVal(natural(tok, line), 64), pos

    result, end = parse(0, sort, 0)
    require(end == len(tokens), "extra_operands", line, token=end+1)
    return result


def parse(source, identity, params, z):
    require(type(source) is str and 0 < len(source) <= 4096 and source.isascii()
            and source.endswith("\n") and "\r" not in source, "contract_format")
    lines = source[:-1].split("\n")
    require(len(lines) == 9 and lines[0] == HEADER, "header", 1)
    require(lines[1] == "core "+identity, "core", 2, required=identity)
    require(lines[2] == "effects none", "effects", 3, allowed=["none"])
    require(lines[3] == "stack-local 0", "stack", 4, allowed=[0])

    def field(index, label):
        first, *tail = lines[index-1].split(" ")
        require(first == label and tail and all(tail), "field", index, required=label)
        return tail

    caps = {}
    for row, target in [(5, "x86_64"), (6, "aarch64")]:
        pair = field(row, target)
        require(len(pair) == 2, "caps", row)
        caps[target] = (natural(pair[0], row, 1, 4096), natural(pair[1], row, 1, 1024))
    pre = expression(field(7, "requires"), params, "b", 7, z)
    post = expression(field(8, "ensures-return"), params, "w", 8, z)
    witness = [natural(t, 9) for t in field(9, "witness")]
    require(len(witness) == len(params), "witness_arity", 9, required=len(params))
    substitutions = [(arg, z.BitVecVal(n, 64)) for arg, n in zip(params.values(), witness, strict=True)]
    require(z.is_true(z.simplify(z.substitute(pre, *substitutions))), "witness_invalid", 9)
    return pre, post, caps, witness
