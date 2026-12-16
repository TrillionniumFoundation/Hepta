"""Bind private locations using complete original caller bytes and call records.

Only pinned, previously reviewed data parsers are imported. There is no HIA,
compiler, native target, assembler, disassembler, or proof-checker invocation.
The resulting map is conditional on the explicit pinned producer contract.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import stat
import sys
import time

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'platform-private-offset-001'
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
          'st_size', 'st_mtime_ns', 'st_ctime_ns')
captured = {}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def take(path):
    assert path.is_absolute() and all(not p.is_symlink() for p in (path, *path.parents))
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    raw = path.read_bytes()
    after = path.lstat()
    physical = [getattr(after, key) for key in FIELDS]
    assert [getattr(before, key) for key in FIELDS] == physical and len(raw) == after.st_size
    row = {**pin(raw), 'physical': physical}
    assert str(path) not in captured or captured[str(path)] == row
    captured[str(path)] = row
    return raw


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def data_module(name, path, expected):
    raw = take(path)
    assert pin(raw)['git_blob'] == expected
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def lean_data(calls):
    head = '''import Lean.Elab.Tactic.Omega

/- Exact call bytes from complete, separately pinned original caller ranges.
The byte-framing reader and source-call association are explicit trusted
bridges. These values do not execute machine code or prove compiler correctness.
-/
namespace HiaPrivateCalls
set_option maxRecDepth 8192
set_option maxHeartbeats 400000

def modulus32 : Nat := 4294967296
def modulus64 : Nat := 18446744073709551616
def textBytes : Nat := 263382

structure ObservedCall where
  caller : String
  callee : String
  pc : Nat
  bytes : List Nat
  target : Nat
  deriving DecidableEq, Repr

def callField : List Nat → Option Nat
  | [232, a, b, c, d] =>
      if a < 256 ∧ b < 256 ∧ c < 256 ∧ d < 256
      then some (a + 256*b + 65536*c + 16777216*d) else none
  | _ => none

def signed32 (field : Nat) : Int :=
  if field < 2147483648 then Int.ofNat field else Int.ofNat field - Int.ofNat modulus32

def signedTarget (pc field : Nat) : Int := Int.ofNat (pc + 5) + signed32 field

def relativeField (pc target : Nat) : Nat := (target + modulus32 - (pc + 5)) % modulus32

def subtract64 (left right : Nat) : Nat := (left + modulus64 - right) % modulus64

/- The actual f15 fixup writes four low bytes of two wrapping subtractions.
The object header is 64 bytes and the immediate starts one byte after E8. -/
def sourceField32 (pc target : Nat) : Nat :=
  (subtract64 (subtract64 (64 + target) (64 + pc + 1)) 4) % modulus32

def ObservationValid (call : ObservedCall) (field : Nat) : Prop :=
  call.pc + 5 ≤ textBytes ∧ call.target < textBytes ∧ field < modulus32 ∧
  signedTarget call.pc field = Int.ofNat call.target ∧ relativeField call.pc call.target = field

def validObservation (call : ObservedCall) : Bool :=
  match callField call.bytes with
  | none => false
  | some field => decide (ObservationValid call field)

def observations : List ObservedCall := [
'''
    def record(row):
        return '{ caller := "' + row['caller'] + '", callee := "' + row['callee'] + '", pc := ' + str(row['offset']) + ', bytes := [' + ', '.join(str(x) for x in bytes.fromhex(row['hex'])) + '], target := ' + str(row['target']) + ' }'
    text = head + ',\n'.join('  ' + record(row) for row in calls) + '\n]\n\n'
    for name in ('f32','f33','f34','f116'):
        row = next(row for row in calls if row['callee'] == name)
        text += 'def ' + name + 'Witness : ObservedCall := ' + record(row) + '\n'
    text += '''
theorem all_observed_calls_valid : observations.all validObservation = true := by decide

theorem actual_new_witnesses_present :
    f32Witness ∈ observations ∧ f33Witness ∈ observations ∧
    f34Witness ∈ observations ∧ f116Witness ∈ observations := by decide

#print axioms all_observed_calls_valid
#print axioms actual_new_witnesses_present
end HiaPrivateCalls
'''
    return text.encode()


def main():
    if not __debug__:
        raise RuntimeError('data verification requires assertions enabled')
    sys.dont_write_bytecode = True
    started = time.monotonic_ns()
    take(Path(__file__).resolve())
    old_reader = data_module('fixed_private_metadata_data', BASE/'check_private_successor.py',
                             'af55d21620585ac7136028e48c97b7ca1601925e')
    framer = data_module('closed_call_framing_data', ROOT/'explore_call_boundaries.py',
                         'd34ba9b14f9aafdae27bd36791d8a3eddbd533d1')
    baseline = old_reader.inspect_actual(BASE, lambda path: take(BASE/path))
    assert baseline['status'] == 'PASS' and baseline['all_object_text_relocations'] == 0
    old_original = json.loads(take(BASE/'attempt001/RESULT.json'))
    for key in ('actual_packet_source','actual_producer_source','packet_pin','object_pin',
                'linked_elf_pin','source_relation','linked_relation','emitter_expressions'):
        # The finite symbolic reader returns tuples; the retained JSON stores
        # those same expression sequences as arrays. Compare their exact JSON
        # representation without changing an opcode, edge, value or ordering.
        assert encoded(baseline[key]) == encoded(old_original[key]), key
    pkt_raw = take(BASE/'recovered/actual/inline8724/02-frontend1/output.bin')
    obj_raw = take(BASE/'recovered/actual/inline8724/04-object1/output.bin')
    image = take(BASE/'recovered/actual/inline8724/06-inspect/linked-image.elf')
    pkt, obj = old_reader.packet(pkt_raw), old_reader.object_metadata(obj_raw)
    definitions = pkt['functions']
    order = [row['name'] for row in definitions]
    by_name = {row['name']:row for row in definitions}
    known = dict(baseline['source_relation']['known_starts'])
    assert len(known) == 60 and set(order)-set(known) == {'f32','f33','f34','f116'}
    whole_text = obj['text']
    starts = dict(known)
    all_calls, callers, full_instructions = [], [], []
    for caller in ('f27','f30','f111'):
        following = order[order.index(caller)+1]
        begin, end = known[caller], known[following]
        decoded=[]
        at=begin
        while at < end:
            instruction=framer.parse_one(whole_text,at)
            assert instruction['offset'] == at and at+instruction['width'] <= end
            decoded.append(instruction)
            at += instruction['width']
        assert at == end and bytes.fromhex(''.join(row['hex'] for row in decoded)) == whole_text[begin:end]
        boundaries = {row['offset'] for row in decoded}
        for row in decoded:
            if row['kind'] in ('branch','conditional-branch'):
                assert row['target'] in boundaries
        calls = [row for row in decoded if row['kind']=='direct-call']
        source_calls=[]
        blocks=old_reader.block_table(by_name[caller])
        for block,info in blocks.items():
            for line in info['lines']:
                match=re.fullmatch(r'(\w+):\w+ = call\(([^()]*)\) \{"function":"(f\d+)"\}',line)
                if match:
                    source_calls.append({'block':block,'source':line,'callee':match[3]})
        assert len(calls) == len(source_calls)
        associations=[]
        for call,source in zip(calls,source_calls,strict=True):
            callee=source['callee'];target=call['target']
            assert callee in by_name and 0 <= target < len(whole_text)
            assert call['width']==5 and bytes.fromhex(call['hex'])[0]==232
            if callee in starts:
                assert starts[callee]==target
            else:
                starts[callee]=target
            row={'caller':caller,'call_ordinal':len(associations),'callee_definition_ordinal':order.index(callee),
                 **source,**call}
            associations.append(row);all_calls.append(row)
        caller_info={'function':caller,'start':begin,'end':end,'instructions':len(decoded),
            'calls':len(calls),'source_body':by_name[caller]['raw'].decode(),
            'source_pin':pin(by_name[caller]['raw']),'machine_pin':pin(whole_text[begin:end]),
            'source_and_machine_calls':associations,'all_branch_targets_are_instruction_boundaries':True}
        callers.append(caller_info)
        full_instructions.append({'caller':caller,'instructions':decoded})
    assert len(all_calls)==32 and sum(row['instructions'] for row in callers)==3855
    assert sum(row['end']-row['start'] for row in callers)==25162
    assert len(starts)==64 and all(starts[a]<starts[b] for a,b in zip(order,order[1:]))
    expected={'f32':79075,'f33':79681,'f34':106778,'f116':220539}
    assert {name:starts[name] for name in expected}==expected
    ranges=[]
    for ordinal,name in enumerate(order):
        begin=starts[name]
        end=starts[order[ordinal+1]] if ordinal+1<len(order) else len(whole_text)
        assert end>begin
        span=old_reader.linked_span(image,whole_text,begin,end)
        ranges.append({'name':name,'definition_ordinal':ordinal,'start':begin,'end':end,'bytes':end-begin,
            'source_pin':pin(by_name[name]['raw']),'machine_pin':pin(whole_text[begin:end]),
            'anchor_kind':'existing typed metadata' if name in known else 'named internal call under producer contract',
            'linked_span':span})

    producer_hia=take(BASE/'recovered/inputs/source/examples/hia_bootstrap/current_budgeted_core_object.hepta')
    _,producer_fns=old_reader.functions(producer_hia)
    functions={row['name']:row for row in producer_fns}
    emit=old_reader.symbolic_path(functions['f12'],['b35'])
    opcode=[i for i,row in enumerate(emit['calls']) if row[1]=='f68' and row[2][-1]==232]
    assert len(opcode)==1
    i=opcode[0]
    V,A,M,S,G=old_reader.V,old_reader.A,old_reader.M,old_reader.S,old_reader.G
    assert emit['calls'][i][2]==(V('v540'),V('v541'),232)
    assert emit['calls'][i+1][1:] == ('f14',(V('v540'),V('v541'),1,V('v546')))
    relocation=old_reader.symbolic_path(functions['f14'],['b8','b10'])
    w,n=V('v66'),V('v69');record=A(570368,M(n,24))
    stores=[row[2] for row in relocation['calls'] if row[1]=='f50']
    assert stores==[(w,record,G(w,56)),(w,A(record,8),V('v67')),
                    (w,A(record,16),V('v68')),(w,224,A(n,1))]
    assert relocation['calls'][-1][1:] == ('f69',(V('v65'),w,0))
    fixup=old_reader.symbolic_path(functions['f15'],['b9'])
    expected_patch=(V('v91'),V('v94'),S(S(G(V('v92'),A(4096,M(V('v95'),320))),V('v94')),4))
    assert fixup['calls'][-1][1:] == ('f72',expected_patch)
    rule={'schema':'hepta.private-call-emitter-source-rule.v1',
        'producer_hia_pin':pin(producer_hia),'packet_source':baseline['actual_packet_source'],
        'producer_source':baseline['actual_producer_source'],
        'actual_emitter_functions':{name:{'source':functions[name]['raw'].decode(),
            'pin':pin(functions[name]['raw'])} for name in ('f12','f14','f15','f65','f68','f69','f71','f72')},
        'internal_call_opcode_path':emit,'relocation_record_path':relocation,'function_patch_path':fixup,
        'previous_start_before_prologue_rule':baseline['emitter_expressions'],
        'text_offset':64,'call_opcode':232,'field_bytes':4,'field_start_is_call_pc_plus_one':True,
        'relocation_kind':1,'fixup_expression':'low32(sub64(sub64(start[target], immediate_start),4))',
        'explicit_premises':['accepted source names map to their declaration ordinals',
          'each source call is emitted once in source block/instruction order',
          'no additional internal E8 is introduced by other source operations',
          'the actual native producer preserves the captured HIA emitter',
          'recorded full output bytes are the product of that producer',
          'the closed byte-framing reader implements the accepted x86 instruction lengths'],
        'unconditional_compiler_refinement':False}
    lean=lean_data(all_calls)
    formal=ROOT/'source/formal'
    formal.mkdir(parents=True,exist_ok=True)
    with (formal/'HiaPrivateCallData.lean').open('xb') as handle:handle.write(lean)
    assert take(formal/'HiaPrivateCallData.lean')==lean
    frozen=dict(captured)
    for path in frozen:take(Path(path))
    assert captured==frozen
    result={'schema':'hepta.private-call-conditional-location-map.v1','passed':True,
        'packet_source':baseline['actual_packet_source'],'producer_source':baseline['actual_producer_source'],
        'packet_pin':pin(pkt_raw),'object_pin':pin(obj_raw),'linked_elf_pin':pin(image),
        'text_bytes':len(whole_text),'typed_exports':52,'source_definitions':64,
        'previous_metadata_starts':60,'additional_call_derived_starts':4,
        'conditional_known_starts':64,'conditional_unresolved_starts':[],
        'previous_metadata_record_preserved':True,'all_prior_boundaries_preserved':True,
        'source_calls_matched':32,'full_caller_instructions':3855,'full_caller_bytes':25162,
        'callers':callers,'ranges':ranges,'new_private_ranges':{r['name']:r for r in ranges if r['name'] in expected},
        'generated_lean_data':pin(lean),'generated_lean_data_has_been_checked':False,
        'new_native_calls':0,'new_hia_calls':0,'new_lean_calls':0,
        'whole_vm_semantics_proved':False,'unconditional_compiler_refinement':False,
        'source_call_order_and_emitter_are_explicit_premises':True,
        'full_decoder_formally_proved':False,'normal_or_cold_qualification_granted':False,
        'current_input_files':len(captured),'current_input_bytes':sum(row['bytes'] for row in captured.values()),
        'current_inputs_unchanged':True,'elapsed_ns':time.monotonic_ns()-started}
    for name,value in (('RESULT.json',result),('EMITTER_RULE.json',rule),('CALLS.json',all_calls),
                       ('FULL_INSTRUCTION_FRAMING.json',full_instructions),
                       ('LOCAL_INPUTS.json',{'before':frozen,'after':dict(captured)})):
        with (ROOT/name).open('xb') as handle:handle.write(encoded(value))
    print(json.dumps({key:result[key] for key in ('passed','conditional_known_starts','source_calls_matched',
        'full_caller_instructions','full_caller_bytes','new_native_calls','current_input_files',
        'current_input_bytes','elapsed_ns')},sort_keys=True))


if __name__=='__main__':
    main()
