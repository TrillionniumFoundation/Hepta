"""Private exact opcode dispatch profile. Does not edit any frozen source."""
from __future__ import annotations
import ast,copy,hashlib,json
from collections import OrderedDict
def need(ok,message):
    if not ok:raise ValueError(message)
def text(node):return ast.dump(node,include_attributes=False)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def dispatch_function(old):
    need(isinstance(old,ast.FunctionDef) and old.name=="instruction","original instruction function")
    need(len(old.args.args)==4 and [x.arg for x in old.args.args]==["s","w","o","ins"],"original instruction parameters")
    need(not old.decorator_list and not old.args.defaults and not old.args.kwonlyargs,"ordinary original instruction signature")
    need(len(old.body)>3,"nonempty original dispatch")
    first=old.body[0]
    need(isinstance(first,ast.Assign) and len(first.targets)==1 and isinstance(first.targets[0],ast.Name) and first.targets[0].id=="op","original op binding")
    need(isinstance(first.value,ast.Call) and isinstance(first.value.func,ast.Name) and first.value.func.id=="field","original field read")
    need([text(x) for x in first.value.args[:2]]==[text(ast.Name(id="w",ctx=ast.Load())),text(ast.Name(id="ins",ctx=ast.Load()))] and len(first.value.args)==3 and not first.value.keywords,"original field arguments")
    clauses=[];tail=[];tail_started=False
    words=set()
    for node in old.body[1:]:
        if isinstance(node,ast.If) and not tail_started:
            test=node.test
            need(isinstance(test,ast.Compare) and len(test.ops)==1 and isinstance(test.ops[0],ast.NotEq) and len(test.comparators)==1 and isinstance(test.comparators[0],ast.Constant) and type(test.comparators[0].value) is int and test.comparators[0].value==0,"exact dispatch comparison")
            call=test.left
            need(isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=="text_is" and not call.keywords,"exact original text comparator")
            need(len(call.args)==6 and [text(x) for x in call.args[:2]]==[text(ast.Name(id="w",ctx=ast.Load())),text(ast.Name(id="op",ctx=ast.Load()))],"exact original text operands")
            need(all(isinstance(x,ast.Constant) and type(x.value) is int and 0<=x.value<1<<64 for x in call.args[2:]),"complete original packed literal")
            width,a,b,c=[x.value for x in call.args[2:]]
            need(0<width<=24,"bounded original opcode literal")
            raw=b"".join(v.to_bytes(8,"little") for v in (a,b,c))
            need(not any(raw[width:]) and raw[:width] not in words,"unique exact zero-padded original opcode")
            words.add(raw[:width])
            need(not node.orelse and len(node.body)==1 and isinstance(node.body[0],ast.Return),"original direct dispatch return")
            returned=node.body[0].value
            need(isinstance(returned,ast.Call) and isinstance(returned.func,ast.Name) and returned.func.id=="local_types" and not returned.keywords,"original local_types admission remains")
            clauses.append((width,copy.deepcopy(node),raw[:width].decode("ascii")))
        else:
            tail_started=True;tail.append(copy.deepcopy(node))
    need(len(clauses)>=40 and len(tail)==2 and isinstance(tail[-1],ast.Return) and isinstance(tail[-1].value,ast.Constant) and tail[-1].value.value==0,"complete original opcode inventory and refusal tail")
    need(isinstance(tail[0],ast.Expr) and isinstance(tail[0].value,ast.Call),"original complete unknown opcode diagnostic")
    new_names={"opcode_start","opcode_size"}
    bound={x.id for x in ast.walk(old) if isinstance(x,ast.Name)}
    bound.update(x.arg for x in ast.walk(old) if isinstance(x,ast.arg))
    need(not new_names.intersection(bound),"private scalar names must be fresh")
    by_width=OrderedDict()
    for width,clause,name in clauses:
        by_width.setdefault(width,[]).append((clause,name))
    arm=ast.parse("if kind(w, op) == 4:\n    opcode_start = get(w, 64 + op * 56 + 24)\n    opcode_size = count(w, op)\n").body[0]
    records=[]
    for width in sorted(by_width):
        group=ast.If(test=ast.Compare(left=ast.Name(id="opcode_size",ctx=ast.Load()),ops=[ast.Eq()],comparators=[ast.Constant(width)]),body=[],orelse=[])
        for original_clause,name in by_width[width]:
            clause=copy.deepcopy(original_clause)
            call=clause.test.left
            call.func=ast.Name(id="same",ctx=ast.Load())
            call.args=[copy.deepcopy(call.args[0]),ast.Name(id="opcode_start",ctx=ast.Load()),ast.Name(id="opcode_size",ctx=ast.Load()),*copy.deepcopy(call.args[2:])]
            group.body.append(clause);records.append({"opcode":name,"width":width,"original_return_ast":text(clause.body[0])})
        arm.body.append(group)
    new=copy.deepcopy(old);new.body=[copy.deepcopy(first),arm,*tail]
    ast.fix_missing_locations(new)
    # Independent projection: each new successful branch is one original
    # branch with only text_is(w,op,...) changed to same(w,start,size,...).
    projected=[]
    for group in new.body[1].body[2:]:
        need(isinstance(group,ast.If) and not group.orelse,"plain exact width group")
        for clause in group.body:
            restored=copy.deepcopy(clause);call=restored.test.left
            need(call.func.id=="same" and len(call.args)==7,"exact new same operands")
            call.func=ast.Name(id="text_is",ctx=ast.Load())
            call.args=[copy.deepcopy(call.args[0]),ast.Name(id="op",ctx=ast.Load()),*copy.deepcopy(call.args[3:])]
            projected.append(text(restored))
    need(sorted(projected)==sorted(text(x[1]) for x in clauses),"complete dispatch branch inverse")
    for width in by_width:
        old_order=[text(x[1]) for x in clauses if x[0]==width]
        new_order=[]
        group=next(x for x in new.body[1].body[2:] if x.test.comparators[0].value==width)
        for clause in group.body:
            restored=copy.deepcopy(clause);call=restored.test.left;call.func.id="text_is"
            call.args=[copy.deepcopy(call.args[0]),ast.Name(id="op",ctx=ast.Load()),*copy.deepcopy(call.args[3:])]
            new_order.append(text(restored))
        need(old_order==new_order,"original order within each exact width")
    need(text(new.body[0])==text(old.body[0]) and [text(x) for x in new.body[2:]]==[text(x) for x in old.body[1+len(clauses):]],"first field read and complete refusal tail unchanged")
    return new,{"clauses":len(clauses),"widths":sorted(by_width),"opcode_order":[x[2] for x in clauses],"groups":records,"first_read_order":["field(w,ins,K_op)","kind(w,op)","get(w,64+op*56+24)","count(w,op)"],"whole_original_refusal_tail_preserved":True}
def build():
    from tools import generate_hia_core_admission as author
    from tools import generate_hia_seed_front_bulk as profile
    from tools import hia_seed_front_hot as hot
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    original_program=author.source_program()
    nodes=ast.parse(original_program).body
    names={node.name:"f"+str(i) for i,node in enumerate(nodes)}
    need(len(names)==len(nodes),"unique original functions")
    changed=copy.deepcopy(nodes);index=next(i for i,node in enumerate(nodes) if node.name=="instruction")
    changed[index],witness=dispatch_function(nodes[index])
    need(all(text(a)==text(b) for i,(a,b) in enumerate(zip(nodes,changed)) if i!=index),"every other author function unchanged")
    def compile_nodes(items):
        signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in items}
        total=author.total_scalar_functions(items);functions=[]
        for node in items:
            b=author.Builder(node,names,signatures,total);b.statements(node.body)
            functions.append({"name":names[node.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
        return author.compact_authoring_cfg({"schema":"hepta.hia.program.v9","module":"core_admission","functions":functions})
    baseline=compile_nodes(nodes);candidate=compile_nodes(changed)
    need(baseline==author.document(),"complete current author recreation")
    need(len(baseline["functions"])==len(candidate["functions"]),"function domain unchanged")
    need(all(a==b for i,(a,b) in enumerate(zip(baseline["functions"],candidate["functions"])) if i!=index),"only instruction Core function changed")
    def bulk(doc):
        doc=json.loads(assemble_program(render_assembly(doc)).canonical_bytes)
        patterns=profile.replacements();changes=[]
        for i,fn in enumerate(doc["functions"]):
            found=patterns.get(profile.fingerprint(fn))
            if found is None:continue
            name,new=found;new=copy.deepcopy(new);new["name"]=fn["name"];new["effects"]=fn["effects"];doc["functions"][i]=new
            changes.append((fn["name"],name))
        changes.extend(hot.rewrite(doc,"core_admission.hepta"))
        doc["schema"]="hepta.hia.program.v9"
        raw=render_assembly(doc).encode()
        assemble_program(raw)
        return doc,raw,changes
    before,raw_before,changes_before=bulk(baseline)
    after,raw_after,changes_after=bulk(candidate)
    need(changes_before==changes_after,"all existing word/key transformations unchanged")
    need(len(before["functions"])==len(after["functions"]) and all(a==b for i,(a,b) in enumerate(zip(before["functions"],after["functions"])) if i!=index),"exactly one final Core function changed")
    root=author.Path(author.__file__).resolve().parents[1]
    need(render_assembly(baseline).encode()==(root/"examples/hia_bootstrap/core_admission.hepta").read_bytes(),"whole original unprofiled authored source")
    selected=(root/"examples/hia_bootstrap/seed_front_bulk/core_admission.hepta").read_bytes()
    selected_doc=json.loads(assemble_program(selected).canonical_bytes)
    need(pin(selected)=={"bytes":464026,"sha256":"68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c"},"exact D93 selected source authority")
    need(render_assembly(selected_doc).encode()==selected,"actual selected full source renders byte-for-byte")
    replayed_before=raw_before
    need(pin(replayed_before)=={"bytes":465236,"sha256":"29e4bd8e881487a3f35889c024fef64404be7496f7accb15ac6075672015d158"},"exact observed unprofiled author replay")
    need(len(selected_doc["functions"])==len(before["functions"]),"actual selected function inventory")
    drift=[i for i,(x,y) in enumerate(zip(selected_doc["functions"],before["functions"])) if x!=y]
    need(drift==[70] and index!=70,"only separately retained prior cursor author drift")
    need(selected_doc["functions"][index]==before["functions"][index],"actual instruction is the complete original author function")
    new_instruction=copy.deepcopy(after["functions"][index])
    before=selected_doc
    after=copy.deepcopy(selected_doc);after["functions"][index]=new_instruction
    need(all(a==b for i,(a,b) in enumerate(zip(before["functions"],after["functions"])) if i!=index),"every actual other function preserved including f70")
    raw_before=selected;raw_after=render_assembly(after).encode();assemble_program(raw_after)
    drift_report={"actual_selected":pin(selected),"unprofiled_author_replay":pin(replayed_before),"differing_functions":drift,"prior_failure_runs":[47116540181,47117281151],"actual_selected_function_preserved":True,"generated_other_functions_adopted":False}
    def counts(doc):
        return {"functions":len(doc["functions"]),"blocks":sum(len(f["blocks"]) for f in doc["functions"]),"operations":sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"]),"max_block_parameters":max(len(b["params"]) for f in doc["functions"] for b in f["blocks"])}
    facts={"schema":"hepta.qualification-assembly.opcode-length-source-profile.v1","passed":True,"native_executed":False,"default_source_modified":False,"whole_cold_qualified":False,"instruction_function":names["instruction"],"instruction_index":index,"baseline":pin(raw_before),"candidate":pin(raw_after),"baseline_counts":counts(before),"candidate_counts":counts(after),"complete_branch_inverse":witness,"other_final_functions_byte_structure_equal":True,"original_header_and_unknown_diagnostic_equal":True,"existing_author_replay_difference":drift_report}
    return {"replayed-profile.hepta":replayed_before,"baseline.hepta":raw_before,"candidate.hepta":raw_after,"original-instruction.py":(ast.unparse(nodes[index])+"\n").encode(),"candidate-instruction.py":(ast.unparse(changed[index])+"\n").encode(),"report.json":(json.dumps(facts,indent=2,sort_keys=True)+"\n").encode()},nodes[index],changed[index]
