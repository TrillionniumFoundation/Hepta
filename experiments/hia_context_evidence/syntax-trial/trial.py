"""A local spelling for pure named u64 wrapping SSA operations. No semantic evaluator."""
from dataclasses import dataclass
from hashlib import sha256
import re
from hepta import hia_agent_assembly as official

NAME = r"[A-Za-z_][A-Za-z_0-9]{0,127}"
OPS = {"+":"add","-":"sub","*":"mul"}
SIGNS = {name:sign for sign,name in OPS.items()}
OPEN = "  wrap u64 {"
CLOSE = "  }"
PLAIN_OP = re.compile(rf"  ({NAME}):u64 = int\.(add|sub|mul)\.wrap\(({NAME}),({NAME})\)")
PLAIN_CONST = re.compile(rf"  ({NAME}):u64 = const (0|[1-9][0-9]{{0,19}})")
SHORT_OP = re.compile(rf"    ({NAME}) = ({NAME}) ([+*-]) ({NAME})")
SHORT_CONST = re.compile(rf"    ({NAME}) = (0|[1-9][0-9]{{0,19}})")
MARKER = re.compile(rb"(?m)^[ \t]*wrap[ \t]+[A-Za-z_0-9]+[ \t]*\{")
LANG = "hia.external.wrap-u64.v1"


def digest(raw):
    return sha256(raw).hexdigest()


@dataclass(frozen=True)
class Line:
    index: int
    offset: int
    text: str
    eol: str

    @property
    def code(self):
        # The trial has no strings. Official sources are never rewritten through this method.
        return self.text.partition("#")[0].rstrip(" \t")

    @property
    def exact(self):
        return self.text+self.eol

    def span(self, start, end):
        if not 0<=start<=end<=len(self.text):
            raise ValueError("unmapped code point")
        return {"line":self.index,"end_line":self.index,"column":start+1,"end_column":end+1,
                "byte_start":self.offset+len(self.text[:start].encode()),
                "byte_end":self.offset+len(self.text[:end].encode())}

    def cover(self):
        begin = len(self.text)-len(self.text.lstrip(" \t"))
        return self.span(begin,max(begin,len(self.code)))


class Refused(ValueError):
    def __init__(self, code, why, row, cut=None):
        location = row.span(*cut) if cut else row.cover()
        self.details = {"code":code,"message":why,"phase":"trial_syntax",
                        "span":location,"related":[],"line":location["line"],"column":location["column"]}
        super().__init__(why)


def lines(raw):
    # Match the upstream limits and reject invalid UTF-8 and controls before inspecting markers.
    _,items = official._source(raw)
    result = []
    offset = 0
    for index,line in enumerate(items,1):
        plain = line.removesuffix("\r")
        eol = line[len(plain):]+("\n" if index<len(items) else "")
        result.append(Line(index,offset,plain,eol))
        offset += len((plain+eol).encode())
    if offset!=len(raw):
        raise ValueError("line length mismatch")
    return result


def frame(records):
    """Narrow explicit outer form shared by compression and trial expansion."""
    used = [r for r in records if r.code]
    if len(used)<5:
        raise Refused("E_FRAME","incomplete function",records[0])
    header = re.fullmatch(rf"hia-asm\.v2 hepta\.hia\.program\.v[89] ({NAME})",used[0].code)
    if not header:
        raise Refused("E_HEADER","expected hia-asm.v2 and primitive v8 or v9",used[0])
    name = header[1]
    function = re.fullmatch(rf"fn {name}\(({NAME}:u64(?:,{NAME}:u64){{0,5}})\) -> \(u64\) effects\(\) entry\(entry\)",
                            used[1].code)
    if function is None:
        raise Refused("E_SIGNATURE","expected same-name pure function and 1..6 u64 parameters",used[1])
    if used[2].code!="block entry(*)":
        raise Refused("E_BLOCK","expected single entry block",used[2])
    if used[-1].code!="end":
        raise Refused("E_END","missing function end",used[-1])
    if not re.fullmatch(rf"  ret\({NAME}\)",used[-2].code):
        raise Refused("E_RETURN","expected one named result",used[-2])
    return used


def compress(raw):
    """Offer a trial spelling only for already verified ordinary sources."""
    checked,_ = official.assemble_program_with_map(raw)
    records = lines(raw)
    used = frame(records)
    body = used[3:-2]
    if not body:
        return raw
    if len(body)>64:
        raise Refused("E_LIMIT","more than 64 definitions",body[64])
    first,last = body[0],body[-1]
    result = []
    for row in records:
        if row.index==first.index:
            result.append(OPEN+row.eol)
        if first.index<=row.index<=last.index and row.code:
            if match:=PLAIN_OP.fullmatch(row.code):
                code = f"    {match[1]} = {match[3]} {SIGNS[match[2]]} {match[4]}"
            elif match:=PLAIN_CONST.fullmatch(row.code):
                code = f"    {match[1]} = {match[2]}"
            else:
                raise Refused("E_PLAIN_FORM","only canonical named wrap operations and u64 literals",row)
            result.append(code+row.text[len(row.code):]+row.eol)
        else:
            result.append(row.exact)
        if row.index==last.index:
            result.append(CLOSE+row.eol)
    shorthand = "".join(result).encode()
    program,expanded,_ = translate(shorthand,opt_in=True)
    if expanded!=raw or checked.canonical_bytes!=program.canonical_bytes:
        raise ValueError("lossless spelling check failed")
    return shorthand


def short_statement(row):
    code = row.code
    if m:=SHORT_OP.fullmatch(code):
        op = OPS[m[3]]
        output = f"  {m[1]}:u64 = int.{op}.wrap({m[2]},{m[4]})"
        plain = PLAIN_OP.fullmatch(output)
        match = [(1,1),(3,2),(4,4)]
        token = m.span(3)
    elif m:=SHORT_CONST.fullmatch(code):
        if int(m[2])>=1<<64:
            raise Refused("E_LITERAL","literal exceeds u64",row,m.span(2))
        output = f"  {m[1]}:u64 = const {m[2]}"
        plain = PLAIN_CONST.fullmatch(output)
        match = [(1,1),(2,2)]
        token = None
    else:
        # Give an exact primary error span for a disallowed operator; no precedence or coercion rules.
        other = re.fullmatch(rf"    {NAME} = {NAME} ([^ \t]+) {NAME}",code)
        if other:
            raise Refused("E_OPERATOR","expected +, - or *",row,other.span(1))
        raise Refused("E_EXPRESSION","expected one named binary operation or decimal literal",row)
    pairs = {plain.span(a):m.span(b) for a,b in match}
    pairs[(2,len(output))] = (4,len(code))
    return output+row.text[len(code):]+row.eol,pairs,token


class Expansion:
    def __init__(self, raw, records):
        self.raw = raw
        used = frame(records)
        if len(used)<7:
            raise Refused("E_GROUP","missing delimiters",used[3])
        first,last = used[3],used[-3]
        if first.text!=OPEN:
            raise Refused("E_GROUP","expected a single wrap u64 group",first)
        if last.text!=CLOSE or last.index<=first.index:
            raise Refused("E_CLOSE","expected closing brace before return",last)
        body = used[4:-3]
        if not body:
            raise Refused("E_EMPTY","group has no definitions",first)
        if len(body)>64:
            raise Refused("E_LIMIT","more than 64 definitions",body[64])
        self.origin = []
        self.header = {"mode":first.span(2,6),"type":first.span(7,10),
                       "open":first.span(11,12),"close":last.span(2,3)}
        self.operators = []
        generated = []
        for row in records:
            if row.index in (first.index,last.index):
                continue
            mapping = None
            if first.index<row.index<last.index and row.code:
                expanded,mapping,token = short_statement(row)
                self.operators.append({"path":f"/functions/0/blocks/0/ops/{len(self.operators)}",
                                       "symbol":row.span(*token) if token else None})
                generated.append(expanded)
            else:
                generated.append(row.exact)
            self.origin.append((row,mapping))
        self.output = "".join(generated).encode()
        # The compact input cannot evade the expanded parser budgets.
        if len(self.output)>official.MAX_SOURCE_BYTES:
            raise Refused("E_EXPANDED_LIMIT","expanded source exceeds the official byte budget",first)
        for i,text in enumerate(generated):
            if len(text.removesuffix("\n").encode())>official.MAX_LINE_BYTES:
                raise Refused("E_EXPANDED_LIMIT","expanded line exceeds the official byte budget",self.origin[i][0])

    def recover(self, node):
        """Project one *actual* official parser node, never guess a nearest source token."""
        if node["line"]!=node["end_line"]:
            raise ValueError("multiline span outside trial")
        row,mapping = self.origin[node["line"]-1]
        cut = (node["column"]-1,node["end_column"]-1)
        if mapping is not None:
            if cut not in mapping:
                raise ValueError("no exact mapping for generated node")
            cut = mapping[cut]
        result = {**node,**row.span(*cut)}
        if node.get("kind")!="instruction" and (
                self.output[node["byte_start"]:node["byte_end"]]!=self.raw[result["byte_start"]:result["byte_end"]]):
            raise ValueError("token text changed across source map")
        return result

    def mapping(self, official_map):
        pairs = [{"authored":self.recover(item),"expanded":item} for item in official_map["nodes"]]
        if [p["authored"]["path"] for p in pairs if p["authored"]["kind"]=="instruction"]!=[
                op["path"] for op in self.operators]:
            raise ValueError("instruction map gap")
        return {"schema":LANG+".map","mode":"expanded","source_sha256":digest(self.raw),
                "expanded_sha256":digest(self.output),"core_sha256":official_map["core_sha256"],
                "byte_offsets":official_map["byte_offsets"],"columns":official_map["columns"],
                "delimiters":self.header,"operators":self.operators,"pairs":pairs,
                "mapping_grants_admission":False}

    def diagnostic(self, exc):
        from hepta.hia_diagnostics import assembly_rejection
        result = assembly_rejection(exc)["diagnostic"]
        expanded = dict(result)
        span = result.get("span")
        if span:
            mapped = self.recover(span)
            result.update(span=mapped,line=mapped["line"],column=mapped["column"])
        elif result.get("line"):
            original,_ = self.origin[result["line"]-1]
            mapped = original.cover()
            result.update(span=mapped,line=mapped["line"],column=mapped["column"])
        result.update(related=[self.recover(x) for x in result.get("related",[])],
                      source_sha256=digest(self.raw),source_bytes=len(self.raw),
                      official_expanded_diagnostic=expanded)
        return result


class CoreRefusal(ValueError):
    def __init__(self, details):
        self.details = details
        super().__init__(details["message"])


def translate(raw, *, opt_in=False):
    """Without an explicit trial selection, invoke only the unchanged official assembler."""
    if type(opt_in) is not bool or type(raw) is not bytes:
        raise TypeError("explicit bool and original bytes required")
    if opt_in and len(raw)<=official.MAX_SOURCE_BYTES and MARKER.search(raw):
        conversion = Expansion(raw,lines(raw))
        try:
            checked,mapping = official.assemble_program_with_map(conversion.output)
        except official.HIAAssemblyRejected as exc:
            raise CoreRefusal(conversion.diagnostic(exc)) from exc
        return checked,conversion.output,conversion.mapping(mapping)
    checked,mapping = official.assemble_program_with_map(raw)
    return checked,raw,mapping


def diagnose(raw, *, opt_in=False):
    try:
        checked,expanded,_ = translate(raw,opt_in=opt_in)
    except (Refused,CoreRefusal) as failure:
        return {"schema":LANG+".diagnostic","accepted":False,"source_sha256":digest(raw),
                "source_bytes":len(raw),"diagnostic":failure.details,
                "deployment_authority":False,"safety_certificate":False,"native_artifact_created":False}
    except official.HIAProgramRejected:
        return official.diagnose_assembly(raw)
    return {"schema":LANG+".diagnostic","accepted":True,"source_sha256":digest(raw),
            "source_bytes":len(raw),"expanded_sha256":digest(expanded),"core_sha256":checked.sha256,
            "diagnostic":None,"deployment_authority":False,"safety_certificate":False,
            "native_artifact_created":False}
