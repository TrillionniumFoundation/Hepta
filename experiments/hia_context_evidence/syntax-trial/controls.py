"""Regression cases for parsing, authority, diagnostics, and byte locations."""
from hepta import hia_agent_assembly as official
from evaluate import digest,check,extract,positions
import trial


def run(raw, root):
    base = trial.compress(raw)
    positives,negatives = [],[]
    for name,source in (
            ("canonical_v1",official.render_assembly(official.assemble_program(raw)).encode()),
            ("unchanged_v2",raw),
            ("v2_unicode_comments",("# 试验 wrap u64 {\r\n"+raw.decode().replace("\n","\r\n")).encode()),
            ("wrap_is_not_reserved",raw.replace(b"product",b"wrap")),
            ("outside_trial_v2_u8",raw.replace(b"u64",b"u8"))):
        p,mapping = official.assemble_program_with_map(source)
        for enabled in (False,True):
            q,copied,locations = trial.translate(source,opt_in=enabled)
            check(copied==source and p.canonical_bytes==q.canonical_bytes and locations==mapping,
                  "old spelling or positions changed")
        positives.append({"case":name,"source_sha256":digest(source),"core":p.sha256,"unchanged":True})

    unicode_source = ("# 中文注释，保留 UTF-8\n"+raw.decode().replace("gain)\n","gain) # 乘法\n")
                      .replace("  result:","  # 费用\n  result:")).replace("\n","\r\n").encode()
    p,m = official.assemble_program_with_map(unicode_source)
    utf = trial.compress(unicode_source)
    q,expanded,locations = trial.translate(utf,opt_in=True)
    check(expanded==unicode_source and p.canonical_bytes==q.canonical_bytes and
          len(positions(unicode_source,utf,m,locations))==3,"CRLF mapping")
    positives.append({"case":"CRLF_and_unicode","trial":utf.decode(),"source_sha256":digest(utf),
                      "roundtrip":True,"mapped_nodes":len(locations["pairs"])})

    for name,literal in (("zero",b"0"),("largest",b"18446744073709551615")):
        text = base.replace(b"x * gain",literal)
        p,expanded,mapping = trial.translate(text,opt_in=True)
        check(text==trial.compress(expanded),"boundary literal round trip")
        attr, = [r["authored"] for r in mapping["pairs"] if r["authored"]["kind"]=="expanded_attributes"]
        check(extract(text,attr)==literal.decode(),"wrong constant span")
        positives.append(dict(case=name,core_sha256=p.sha256,source_sha256=digest(text)))

    def reject(name,subject,code,*,focus=None,prior=None,enabled=True):
        result = trial.diagnose(subject,opt_in=enabled)
        check(not result["accepted"] and not result["native_artifact_created"] and not result["deployment_authority"]
              and not result["safety_certificate"],"unexpected admission "+name)
        d = result["diagnostic"]
        check(d["code"]==code,f"wrong refusal {name}, received {d}")
        if focus:
            check(extract(subject,d["span"])==focus,"wrong primary source span "+name)
        if prior:
            check(any(extract(subject,r)==prior and r["line"]<d["line"] for r in d["related"]),
                  "wrong related source span "+name)
        if d["phase"]=="core_verification":
            check(d["source_sha256"]==digest(subject) and
                  d["official_expanded_diagnostic"]["code"]==d["code"],"semantic error was reclassified")
            for related in d["related"]:
                extract(subject,related)
        negatives.append({"case":name,"source_sha256":digest(subject),"code":code,"phase":d["phase"],
                          "line":d.get("line"),"column":d.get("column")})
        return result

    reject("not_opted_in",base,"E_HIA_ASSEMBLY",enabled=False)
    for label,old,new,code in (
            ("older_header",b"hia-asm.v2",b"hia-asm.v1","E_HEADER"),
            ("unreviewed_schema",b"program.v8",b"program.v7","E_HEADER"),
            ("wrong_result_width",b"-> (u64)",b"-> (u32)","E_SIGNATURE"),
            ("effect",b"effects()",b"effects(write)","E_SIGNATURE"),
            ("extra_arguments",b"charge:u64)",b"charge:u64,t:u64,s:u64,r:u64)","E_SIGNATURE"),
            ("checked_group",b"wrap u64",b"wrap checked","E_GROUP"),
            ("narrow_group",b"wrap u64",b"wrap u32","E_GROUP"),
            ("two_groups",b"    total",b"  }\n  wrap u64 {\n    total","E_EXPRESSION"),
            ("nested_group",b"    total",b"  wrap u64 {\n    total","E_EXPRESSION"),
            ("unclosed",b"  }\n",b"","E_CLOSE"),
            ("extra_statement",b"  ret(",b"  t:u64 = const 7\n  ret(","E_CLOSE"),
            ("multiple_results",b"ret(result)",b"ret(result,total)","E_RETURN"),
            ("not_entry",b"block entry(*)",b"block entry(x:u64)","E_BLOCK"),
            ("commented_open",b"wrap u64 {",b"wrap u64 { # marker","E_GROUP")):
        check(base.count(old)==1,"missing test fixture marker "+label)
        reject(label,base.replace(old,new),code)
    reject("empty",base[:base.index(b"    product")]+base[base.index(b"  }\n"):],"E_EMPTY")
    for name,value in (("signed",b"-1"),("plus_signed",b"+1"),("leading_zero",b"001"),
                       ("hex",b"0xff"),("bare_reference",b"gain"),("implicit_literal",b"x + 2"),
                       ("expression_chain",b"x * gain + bias"),("type_ascription",b"x:u64 * gain"),
                       ("nested",b"(x * gain)"),("call",b"call eval(x)"),("load",b"load(x)"),
                       ("mixed_opcode",b"int.add.wrap(x,gain)"),("comment_before_value",b"# no value")):
        reject(name,base.replace(b"x * gain",value),"E_EXPRESSION")
    reject("overflow",base.replace(b"x * gain",b"18446744073709551616"),"E_LITERAL",
           focus="18446744073709551616")
    reject("division",base.replace(b"x * gain",b"x / gain"),"E_OPERATOR",focus="/")
    reject("unknown_operator",base.replace(b"x * gain",b"x ? gain"),"E_OPERATOR",focus="?")
    reject("operator_typo",base.replace(b"x * gain",b"x ** gain"),"E_OPERATOR",focus="**")
    reject("forward_reference",base.replace(b"x * gain",b"total * gain"),"E_HIA_SSA",
           focus="product = total * gain")
    reject("wrong_return",base.replace(b"ret(result)",b"ret(absent)"),"E_HIA_SSA",focus="ret(absent)")
    duplicate = utf.replace(b"    total =",b"    product =")
    error = reject("duplicate_definition_with_CRLF",duplicate,"E_HIA_SSA",focus="product",prior="product")
    undefined = utf.replace(b"product + bias",b"product + undefined")
    error2 = reject("undefined_with_CRLF",undefined,"E_HIA_SSA",
                    focus="total = product + undefined",prior="product")
    reject("definition_budget",base.replace(b"    product",
           b"".join(f"    extra{k} = {k}\n".encode() for k in range(62))+b"    product"),"E_LIMIT")
    original = b"    product = x * gain"
    padded = original+b" #"+b"x"*(official.MAX_LINE_BYTES-len(original)-2)
    reject("expanded_line_budget",base.replace(original,padded),"E_EXPANDED_LIMIT")
    reject("source_budget",base+b"#"*official.MAX_SOURCE_BYTES,"E_HIA_ASSEMBLY_LIMIT")
    reject("invalid_encoding",base+b"#\xff","E_HIA_ASSEMBLY")
    reject("control",base.replace(b"gain\n",b"gain\0\n"),"E_HIA_ASSEMBLY")

    # Scan tracked existing assembly files for a trial marker at the start of a line.
    # This does not claim that the external fixture set consists of admitted programs.
    import subprocess
    files = subprocess.check_output(["git","--no-optional-locks","-C",str(root),"ls-files","-z","--","*.hepta"],
                                    timeout=15).split(b"\0")[:-1]
    collisions = [path for path in files if trial.MARKER.search((root/path.decode()).read_bytes())]
    check(not collisions and len(files)>0,"existing line marker collision")
    return {"positive":positives,"negative":negatives,
            "tracked_hepta_files_scanned":len(files),"marker_collisions":len(collisions),
            "mapped_diagnostics":[{"trial":duplicate.decode(),"result":error},
                                  {"trial":undefined.decode(),"result":error2}]}
