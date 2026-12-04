"""Author an isolated nominal-publication diagnostic candidate from exact F23 bytes.

No executable is built or run here. Complete old function bodies and exact edits
are retained so the source delta is independently reversible.
"""
from pathlib import Path
import difflib
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
BASE_COMMIT = '9bc700ad066756e89f02071f6796804fd7fb21d9'
BASE_TREE = '3bec677c931562458f2351f4bb98c9ef02bd0c32'
PROGRAM = 'examples/hia_bootstrap/core_edit/publication_program.hepta'
POLICY = 'examples/hia_bootstrap/core_edit/publication_policy.hepta'
ADAPTER = 'tools/hia_core_edit_publish_program.S'
RENDER = 'examples/hia_bootstrap/core_edit/publication_render.hepta'
PINS = {
    PROGRAM: 'd92c89af5afee97e144f70fdaeb577535afe1b74',
    POLICY: 'a20cae8f5a78e79b10e00ecdc5f86cf92eb5186c',
    ADAPTER: 'd79fbab0f441ddecfdac3a2b059972e07232507d',
    RENDER: 'fb39ecf3033d382f1f4392e576de195dc6e087ea',
}
MODE_OFFSET = 232
MODE_MAGIC = int.from_bytes(b'HIAPDG01', 'little')
OBSERVATION_MAGIC = int.from_bytes(b'HIAPEX01', 'little')
edits = []


def pin(body):
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest()}


def original(path):
    raw = (ROOT / 'before' / path).read_bytes()
    assert pin(raw)['git_blob'] == PINS[path], path
    return raw.decode()


def replace(path, source, before, after):
    assert source.count(before) == 1, (path, before[:100], source.count(before))
    assert before != after
    edits.append({'path': path, 'before': before, 'after': after})
    return source.replace(before, after, 1)


def function(source, name):
    start = source.index('fn ' + name + '(')
    end = source.find('\nfn ', start)
    return source[start:] if end == -1 else source[start:end + 1]


program = original(PROGRAM)
policy = original(POLICY)
adapter = original(ADAPTER)
render = original(RENDER)

# Reuse the already published language-side symlink classifier. Numeric helper
# names differ by exactly 57; the original parent body is otherwise identical
# except for the stat continuation and its explicitly typed refusal.
old_parent = function(program, 'f10')
new_parent = function(render, 'f67')
new_parent = re.sub(r'\bf([0-9]+)\b', lambda m: 'f' + str(int(m[1]) - 57), new_parent)
new_parent = new_parent.replace('assembly_parent_', 'program_parent_')
old_probe = '''  first_stat:u64 = const() {"value":10}
  stat_stage:bool = compare.ge(v248,first_stat)
  branch stat_stage stat_result(v246,v247,v248,v249) open_result(v245,v246,v247,v248,v249)
'''
new_probe = f'''  first_stat:u64 = const() {{"value":10}}
  final_stat:u64 = const() {{"value":11}}
  first_stage:bool = compare.eq(v248,first_stat)
  final_stage:bool = compare.eq(v248,final_stat)
  observed_stat_stage:bool = bool.or(first_stage,final_stage)
  mode_offset:u64 = const() {{"value":{MODE_OFFSET}}}
  mode:u64 = call(v247,mode_offset) {{"function":"f21"}}
  nominal_mode:u64 = const() {{"value":{MODE_MAGIC}}}
  nominal:bool = compare.eq(mode,nominal_mode)
  stat_stage:bool = bool.and(observed_stat_stage,nominal)
  branch stat_stage stat_result(v246,v247,v248,v249) open_result(v245,v246,v247,v248,v249)
'''
assert new_parent.count(old_probe) == 1
new_parent = new_parent.replace(old_probe, new_probe, 1)
old_open = '''  inspect:bool = bool.and(is_open,not_directory)
  branch inspect stat_request(failed_output,failed_workspace) b45(failed_output,failed_workspace)
'''
new_open = f'''  inspect_open:bool = bool.and(is_open,not_directory)
  diagnostic_offset:u64 = const() {{"value":{MODE_OFFSET}}}
  diagnostic_mode:u64 = call(failed_workspace,diagnostic_offset) {{"function":"f21"}}
  required_mode:u64 = const() {{"value":{MODE_MAGIC}}}
  enabled:bool = compare.eq(diagnostic_mode,required_mode)
  inspect:bool = bool.and(inspect_open,enabled)
  branch inspect stat_request(failed_output,failed_workspace) b45(failed_output,failed_workspace)
'''
assert new_parent.count(old_open) == 1
new_parent = new_parent.replace(old_open, new_open, 1)
program = replace(PROGRAM, program, old_parent, new_parent)
parent_helpers = render[render.index('fn assembly_parent_probe('):]
parent_helpers = re.sub(r'\bf([0-9]+)\b', lambda m: 'f' + str(int(m[1]) - 57), parent_helpers)
parent_helpers = parent_helpers.replace('assembly_parent_', 'program_parent_')

# A distinct 16-byte observation packet is read only by the native public
# nominal adapter. All original hash, frame and parent-protocol entry bodies
# remain callable without changing their original accepted inputs.
old_entry = function(program, 'f0')
entry = '''fn f0(input:readbuf,output:mutbuf,workspace:mutbuf) -> (u32) effects(read,write,trap) entry(check)
block check(input:readbuf,output:mutbuf,workspace:mutbuf)
  extent:usize = buffer.len(workspace)
  observation_extent:usize = const() {"value":16}
  is_observation:bool = compare.eq(extent,observation_extent)
  branch is_observation input_check(input,output,workspace) original(input,output,workspace)
block input_check(input_bytes:readbuf,report:mutbuf,observation:mutbuf)
  input_extent:usize = buffer.len(input_bytes)
  empty_extent:usize = const() {"value":0}
  empty:bool = compare.eq(input_extent,empty_extent)
  branch empty observe(report,observation) original(input_bytes,report,observation)
block observe(report_bytes:mutbuf,observation_bytes:mutbuf)
  diagnostic:u32 = call(report_bytes,observation_bytes) {"function":"render_publication_observation"}
  ret(diagnostic)
block original(source:readbuf,destination:mutbuf,state:mutbuf)
  result:u32 = call(source,destination,state) {"function":"program_entry"}
  ret(result)
end
'''
program = replace(PROGRAM, program, old_entry,
                  entry + old_entry.replace('fn f0(', 'fn program_entry(', 1))

messages = (
    ('destination', 'E_HIA_EDIT: destination must be a new file'),
    ('parent', 'E_HIA_EDIT: output parent must not traverse symlinks'),
)
payloads = {}
for name, message in messages:
    value = {'ok': False, 'status': 'error',
             'diagnostics': [{'code': 'E_DRIVER', 'message': message, 'phase': 'driver'}]}
    payloads[name] = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()
assert [len(payloads[name]) for name, _ in messages] == [188, 198]
observer = f'''fn render_publication_observation(output:mutbuf,observation:mutbuf) -> (u32) effects(read,write,trap) entry(check)
block check(output:mutbuf,observation:mutbuf)
  extent:usize = buffer.len(observation)
  required_extent:usize = const() {{"value":16}}
  complete:bool = compare.eq(extent,required_extent)
  branch complete decode(output,observation) no_diagnostic()
block decode(report:mutbuf,packet:mutbuf)
  magic_offset:u64 = const() {{"value":0}}
  status_offset:u64 = const() {{"value":8}}
  magic:u64 = call(packet,magic_offset) {{"function":"f21"}}
  status:u64 = call(packet,status_offset) {{"function":"f21"}}
  expected_magic:u64 = const() {{"value":{OBSERVATION_MAGIC}}}
  correct_packet:bool = compare.eq(magic,expected_magic)
  branch correct_packet classify(report,status) no_diagnostic()
block classify(report_bytes:mutbuf,observed_status:u64)
  present:u64 = const() {{"value":0}}
  exists:bool = compare.eq(observed_status,present)
  branch exists destination_capacity(report_bytes) parent_probe(report_bytes,observed_status)
block parent_probe(parent_report:mutbuf,parent_status:u64)
  parent_link:u64 = const() {{"value":{(1 << 64) - 4096}}}
  is_parent_link:bool = compare.eq(parent_status,parent_link)
  branch is_parent_link parent_capacity(parent_report) no_diagnostic()
block no_diagnostic()
  empty:u32 = const() {{"value":0}}
  ret(empty)
'''
for name, _message in messages:
    raw = payloads[name]
    observer += f'''block {name}_capacity({name}_output:mutbuf)
  {name}_available:usize = buffer.len({name}_output)
  {name}_required:usize = const() {{"value":{len(raw)}}}
  {name}_enough:bool = compare.ge({name}_available,{name}_required)
  branch {name}_enough {name}_write({name}_output) no_diagnostic()
block {name}_write({name}_bytes:mutbuf)
'''
    for at in range(0, len(raw), 8):
        piece = raw[at:at + 8]
        if len(piece) == 8:
            observer += (f'  {name}_offset{at}:u64 = const() {{"value":{at}}}\n'
                         f'  {name}_word{at}:u64 = const() {{"value":{int.from_bytes(piece, "little")}}}\n'
                         f'  {name}_stored{at}:u64 = call({name}_bytes,{name}_offset{at},{name}_word{at}) {{"function":"f22"}}\n')
        else:
            for delta, value in enumerate(piece):
                observer += (f'  {name}_index{at + delta}:usize = const() {{"value":{at + delta}}}\n'
                             f'  {name}_byte{at + delta}:u8 = const() {{"value":{value}}}\n'
                             f'  _ = buffer.store({name}_bytes,{name}_index{at + delta},{name}_byte{at + delta})\n')
    observer += f'  {name}_extent:u32 = const() {{"value":{len(raw)}}}\n  ret({name}_extent)\n'
observer += 'end\n'
program = replace(PROGRAM, program, program[-420:], program[-420:] + parent_helpers + observer)

# Only an actual linkat EEXIST at the commit step gets the public collision
# status. f5 records it before the existing identity-checked cleanup chain;
# every later cleanup step and first-error rule is kept byte-for-byte.
old_negative = '''block b37(v300:readbuf,v301:mutbuf,v302:mutbuf,v303:u64,v304:u64)
  v334:u64 = const() {"value":9223372036854775807}
  v335:bool = compare.gt(v304,v334)
  branch v335 b40(v300,v301,v302) b41(v300,v301,v302,v303,v304)
'''
new_negative = f'''block b37(v300:readbuf,v301:mutbuf,v302:mutbuf,v303:u64,v304:u64)
  commit_phase:u64 = const() {{"value":14}}
  exists_errno:u64 = const() {{"value":{(1 << 64) - 17}}}
  at_commit:bool = compare.eq(v303,commit_phase)
  already_exists:bool = compare.eq(v304,exists_errno)
  collision:bool = bool.and(at_commit,already_exists)
  mode_offset:u64 = const() {{"value":{MODE_OFFSET}}}
  mode:u64 = call(v302,mode_offset) {{"function":"f23"}}
  public_mode:u64 = const() {{"value":{MODE_MAGIC}}}
  enabled:bool = compare.eq(mode,public_mode)
  public_collision:bool = bool.and(collision,enabled)
  branch public_collision publication_collision(v301,v302) original_negative(v300,v301,v302,v303,v304)
block publication_collision(collision_output:mutbuf,collision_workspace:mutbuf)
  collision_status:u64 = const() {{"value":91}}
  cleanup:u32 = call(collision_output,collision_workspace,collision_status) {{"function":"f5"}}
  ret(cleanup)
block original_negative(v300:readbuf,v301:mutbuf,v302:mutbuf,v303:u64,v304:u64)
  v334:u64 = const() {{"value":9223372036854775807}}
  v335:bool = compare.gt(v304,v334)
  branch v335 b40(v300,v301,v302) b41(v300,v301,v302,v303,v304)
'''
# Use distinct SSA names in the added forwarding block: each function has one
# definition per value, including block parameters.
new_negative = new_negative.replace('original_negative(v300:readbuf,v301:mutbuf,v302:mutbuf,v303:u64,v304:u64)',
                                    'original_negative(original_input:readbuf,original_output:mutbuf,original_workspace:mutbuf,original_phase:u64,original_status:u64)')
tail = new_negative.index('block original_negative(')
prefix, suffix = new_negative[:tail], new_negative[tail:]
for name, value in [('v300', 'original_input'), ('v301', 'original_output'), ('v302', 'original_workspace'),
                    ('v303', 'original_phase'), ('v304', 'original_status')]:
    suffix = re.sub(r'\b' + name + r'\b', value, suffix)
new_negative = prefix + suffix
policy = replace(POLICY, policy, old_negative, new_negative)

# No instructions or return-code changes enter the original standalone
# publisher. Only the verified in-process nominal entry emits diagnostics.
adapter = replace(ADAPTER, adapter,
''' mov rdi,[rbp+64]
 mov esi,CANON_MAP
 call readonly
 mov esi,4096
''',
''' mov rdi,[rbp+64]
 mov esi,CANON_MAP
 call readonly
.ifdef HIA_VERIFIED_PUBLISH
 call observe_destination
.endif
 mov esi,4096
''')
adapter = replace(ADAPTER, adapter,
''' mov [rax],r12
 ret
effect_release:
''',
f''' mov [rax],r12
.ifdef HIA_VERIFIED_PUBLISH
 # Language-owned diagnostics are a private verified-publication mode.
 movabs rdx,{MODE_MAGIC}
 mov [rax+{MODE_OFFSET}],rdx
.endif
 ret
effect_release:
''')
adapter = replace(ADAPTER, adapter,
''' cmp rdi,255
 ja io_failure
 test rdi,rdi
 jnz exit
 add rsp,8
 ret
write_report:
''',
''' cmp rdi,255
 ja io_failure
.ifdef HIA_VERIFIED_PUBLISH
 cmp rdi,90
 je render_parent_refusal
 cmp rdi,91
 je render_collision_refusal
.endif
 test rdi,rdi
 jnz exit
 add rsp,8
 ret
.ifdef HIA_VERIFIED_PUBLISH
render_parent_refusal:
 # Only the parent policy may classify a symlink that resolves to a directory.
 mov rax,[rbp+352]
 cmp rax,[rbp+336]
 jne io_failure
 mov QWORD PTR [rbp+904],-4096
 jmp render_destination_observation
render_collision_refusal:
 # The byte publisher reaches this terminal after its original full cleanup.
 mov rax,[rbp+352]
 cmp rax,[rbp+344]
 jne io_failure
 mov QWORD PTR [rbp+904],0
 jmp render_destination_observation
observe_destination:
 sub rsp,8
observe_destination_retry:
 mov edi,-100
 mov rsi,[rbp+16]
 lea rdx,[rbp+912]
 mov r10d,256
 mov eax,262
 syscall
 cmp rax,-4
 je observe_destination_retry
 mov [rbp+904],rax
render_destination_observation:
 mov rax,QWORD PTR [rip+destination_observation_magic]
 mov [rbp+896],rax
 mov esi,4096
 call allocate
 mov [rbp+112],rax
 xor edi,edi
 xor esi,esi
 mov rdx,rax
 mov ecx,4096
 lea r8,[rbp+896]
 mov r9d,16
 call QWORD PTR [rbp+336]
 test rax,rax
 jnz destination_refusal
 cmp QWORD PTR [rbp+904],0
 je io_failure
 cmp QWORD PTR [rbp+904],-4096
 je io_failure
 mov rdi,[rbp+112]
 mov esi,4096
 call release
 add rsp,8
 ret
destination_refusal:
 cmp rax,4096
 ja io_failure
 mov [rbp+120],rax
 call write_report
 mov edi,2
 jmp exit
.endif
write_report:
''')
adapter = replace(ADAPTER, adapter,
'''sha_finalize: .byte 2
.section .note.GNU-stack,"",@progbits
''',
'''sha_finalize: .byte 2
.ifdef HIA_VERIFIED_PUBLISH
destination_observation_magic: .ascii "HIAPEX01"
.endif
.section .note.GNU-stack,"",@progbits
''')

after = {PROGRAM: program, POLICY: policy, ADAPTER: adapter}
source_rows = []
patch = ''
for path, text in after.items():
    target = ROOT / 'candidate' / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode())
    before = original(path)
    patch += ''.join(difflib.unified_diff(before.splitlines(True), text.splitlines(True),
                                         fromfile='a/' + path, tofile='b/' + path))
    reverse = text
    for edit in reversed([entry for entry in edits if entry['path'] == path]):
        assert reverse.count(edit['after']) == 1, (path, edit['after'][:100])
        reverse = reverse.replace(edit['after'], edit['before'], 1)
    assert reverse == before, path
    source_rows.append({'path': path, 'before': pin(before.encode()), 'after': pin(text.encode()),
                        'complete_inverse_equal': True})
(ROOT / 'candidate.patch').write_text(patch)
(ROOT / 'inverse-edits.json').write_text(json.dumps(edits, sort_keys=True, indent=2) + '\n')
report = {'schema': 'hepta.hia.nominal-publication-diagnostics-source.v1',
          'base_commit': BASE_COMMIT, 'base_tree': BASE_TREE, 'files': source_rows,
          'reference_parent_source': {'path': RENDER, **pin(render.encode())},
          'mode_offset': MODE_OFFSET, 'mode_magic': MODE_MAGIC,
          'observation_magic': OBSERVATION_MAGIC,
          'full_reference_diagnostics': {name: pin(raw) for name, raw in payloads.items()},
          'native_built': False, 'whole_original_gate_passed': False,
          'contract_regenerated': False, 'static_templates_regenerated': False,
          'source_tests_run': False}
(ROOT / 'source-report.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps(report, sort_keys=True, indent=2))
