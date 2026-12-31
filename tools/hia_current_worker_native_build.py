"""Complete replay of current compiler and fixed native construction calls.

Compilation uses the unchanged one-MiB compiler transport. Wider original
object/link/packer views have a separate closed loader and an original
20-second process owner with three-second descendant cleanup. Read admission
replays complete retained bytes and never executes a product.
"""
from __future__ import annotations
from dataclasses import dataclass
import os
from pathlib import Path
import stat
import sys

from tools import hia_current_worker_producer_prelude as c
from tools import hia_current_worker_product_child as child
from tools import hia_selfhost_process_owner as owner

ROOT = Path(__file__).resolve().parents[1]
DRIVER = 'tools/hia_current_worker_native_build.py'
CHILD = 'tools/hia_current_worker_product_child.py'
OWNER = 'tools/hia_selfhost_process_owner.py'
SOURCES = (DRIVER, CHILD, OWNER, c.READER,
           'tools/hia_current_worker_products.py',
           'tools/hia_current_worker_controller_products.py',
           'tools/hia_current_worker_manifest.py',
           'tools/qualify_hia_selfhost.py', 'tools/hia_selfhost_child.py')
ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'TZ': 'UTC',
       'GIT_OPTIONAL_LOCKS': '0'}
SCHEMA = 'hepta.hia.current-worker-native-construction.v1'
SCOPE = {'worker_installation_qualified': False, 'worker_request_qualified': False,
         'worker_recovery_qualified': False, 'requires_original_process_owner': True,
         'original_receipts_rewritten': False}

def fixed_name(name):
    c.require(type(name) is str and name and len(name) <= 127
              and all(x in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_. ' for x in name)
              and ' ' not in name and name not in ('.', '..'), 'fixed private construction name required')
    return name

def inventory(folder):
    result = set()
    def walk(path):
        for item in os.scandir(path):
            p = Path(item.path); st = p.lstat()
            c.require(not stat.S_ISLNK(st.st_mode), 'construction tree contains a symbolic link')
            if stat.S_ISDIR(st.st_mode):
                c.require(stat.S_IMODE(st.st_mode) == 0o700, 'private construction directory mode changed')
                walk(p)
            else:
                c.require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.geteuid()
                          and not st.st_mode & 0o022, 'construction tree contains an unowned or shared input')
                result.add(p.relative_to(folder).as_posix())
    walk(folder)
    return result

def checked_owner(capture, folder, command, result, implementation):
    raw = c.read_bounded(capture, folder / 'owner.json', 1 << 20)
    persisted = c.document(raw)
    request_raw = c.read_bounded(capture, folder / 'owner.json.request.json', 1 << 20)
    request = c.document(request_raw)
    fields = {'schema', 'command', 'cwd', 'env', 'stdout_path', 'stderr_path', 'receipt_path',
              'parent_pid', 'started_ns', 'deadline_ns', 'qualification_seconds',
              'cleanup_seconds', 'implementation_sha256'}
    c.require(type(request) is dict and set(request) == fields
      and request['schema'] == owner.SCHEMA and request['command'] == command
      and request['cwd'] == str(folder) and c.same(request['env'], ENV)
      and all(request[k + '_path'] == str(folder / v) for k, v in
              (('stdout', 'stdout.bin'), ('stderr', 'stderr.bin'), ('receipt', 'owner.json')))
      and type(request['parent_pid']) is int and request['parent_pid'] > 0
      and type(request['started_ns']) is int and request['started_ns'] > 0
      and request['deadline_ns'] - request['started_ns'] == 20_000_000_000
      and c.same(request['qualification_seconds'], 20)
      and c.same(request['cleanup_seconds'], 3)
      and request['implementation_sha256'] == c.digest(implementation),
      'original construction owner request differs')
    c.require(type(result) is dict and type(persisted) is dict
      and set(result) == set(persisted) | {'supervisor_returncode', 'receipt_sha256'}
      and all(c.same(result[k], v) for k, v in persisted.items())
      and result['receipt_sha256'] == c.digest(raw)
      and type(result['supervisor_returncode']) is int and result['supervisor_returncode'] == 0
      and result['schema'] == owner.SCHEMA and result['status'] == 'OWNED_PROCESS_COMPLETED'
      and type(result['returncode']) is int and result['returncode'] == 0
      and result['request_sha256'] == c.digest(request_raw)
      and result['implementation_sha256'] == c.digest(implementation)
      and result['parent_pid'] == request['parent_pid']
      and result['timed_out'] is False and result['exit_observed_before_deadline'] is True
      and result['qualification_seconds'] == 20 and result['cleanup_seconds'] == 3
      and result['cleanup']['complete'] is True and result['cleanup']['observed_echild'] is True
      and result['cleanup']['remaining_direct_children'] == []
      and result['cleanup']['deadline_exceeded'] is False,
      'construction owner did not finish with confirmed descendant cleanup')
    for name in ('owner.json.stdout.log', 'owner.json.stderr.log'):
        c.require(c.read_bounded(capture, folder / name, 1 << 20) == b'',
                  'construction supervisor stream differs')
    return {'request': c.pin(folder / 'owner.json.request.json', request_raw),
            'receipt': c.pin(folder / 'owner.json', raw), 'returned': result}

def read_call(capture, folder, view, image, image_bytes, wire, implementation):
    c.require(view in child.VIEWS and type(wire) is bytes and 0 < len(wire) <= child.VIEWS[view][0],
              'closed native construction view required')
    expected = {'schema': child.SCHEMA, 'view': view, 'image': str(image),
        'image_sha256': c.digest(image_bytes), 'input': str(folder / 'input.bin'),
        'input_sha256': c.digest(wire), 'output_directory': str(folder)}
    request_raw = c.read_bounded(capture, folder / 'request.json', 65536)
    c.require(c.same(c.document(request_raw), expected)
              and c.read_bounded(capture, folder / 'input.bin', child.VIEWS[view][0]) == wire
              and c.read_bounded(capture, image, c.CAPACITY) == image_bytes,
              'construction selected image or complete input differs')
    result = c.document(c.read_bounded(capture, folder / 'OWNER_RETURN.json', 1 << 20))
    command = [sys.executable, '-I', '-S', '-B', str(ROOT / CHILD), str(folder / 'request.json')]
    owned = checked_owner(capture, folder, command, result, implementation)
    stdout = c.read_bounded(capture, folder / 'stdout.bin', 1 << 20)
    c.require(c.read_bounded(capture, folder / 'stderr.bin', 1 << 20) == b'',
              'construction child stderr is nonempty')
    receipt_raw = c.read_bounded(capture, folder / 'CALL.json', 1 << 20)
    receipt = c.document(receipt_raw)
    wire_limit, capacity, workspace_size = child.VIEWS[view]
    result_size = receipt.get('result_u64')
    c.require(type(result_size) is int and 0 < result_size <= capacity and result_size < 1 << 32,
              'native construction result is not a bounded successful u32')
    full = c.read_bounded(capture, folder / 'output.bin', capacity)
    after = c.read_bounded(capture, folder / 'source-after.bin', wire_limit)
    workspace = c.read_bounded(capture, folder / 'workspace.bin', max(1, workspace_size))
    limits = {'cpu_seconds': 10, 'address_bytes': 256 << 20, 'stack_bytes': 8 << 20,
              'input_limit': wire_limit, 'output_capacity': capacity, 'workspace_bytes': workspace_size}
    expected_fields = {'schema', 'status', 'view', 'request_sha256', 'image_sha256',
      'input_sha256', 'input_bytes', 'result_u64', 'abi_status', 'core_u32', 'native_elapsed_ns',
      'input_unchanged', 'all_canaries_unchanged', 'output_tail_zero',
      'forbidden_compiler_modules_loaded', 'limits', 'files', 'native_input_identity',
      'installation_qualified'}
    c.require(set(receipt) == expected_fields and receipt['schema'] == child.SCHEMA
      and receipt['status'] == 'returned' and receipt['view'] == view
      and receipt['request_sha256'] == c.digest(request_raw)
      and receipt['image_sha256'] == c.digest(image_bytes) and receipt['input_sha256'] == c.digest(wire)
      and type(receipt['input_bytes']) is int and receipt['input_bytes'] == len(wire)
      and type(receipt['abi_status']) is int and receipt['abi_status'] == 0
      and type(receipt['core_u32']) is int and receipt['core_u32'] == result_size
      and type(receipt['native_elapsed_ns']) is int and 0 < receipt['native_elapsed_ns'] < 20_000_000_000
      and all(receipt[k] is True for k in ('input_unchanged', 'all_canaries_unchanged', 'output_tail_zero'))
      and receipt['forbidden_compiler_modules_loaded'] == [] and receipt['installation_qualified'] is False
      and c.same(receipt['limits'], limits) and len(full) == capacity
      and full[result_size:] == bytes(capacity - result_size) and after == wire
      and len(workspace) == workspace_size, 'complete native construction receipt or buffers differ')
    files = {name: c.pin(folder / path, raw) for name, path, raw in
      (('output', 'output.bin', full), ('source_after', 'source-after.bin', after),
       ('workspace', 'workspace.bin', workspace))}
    native = {'request': capture.held[str(folder / 'request.json')][1],
              'image': capture.held[str(image)][1], 'input': capture.held[str(folder / 'input.bin')][1]}
    c.require(c.same(receipt['files'], files) and c.same(receipt['native_input_identity'], native)
      and c.same(c.document(stdout), {'schema': child.SCHEMA, 'status': 'returned',
        'result_u64': result_size, 'receipt': str(folder / 'CALL.json')}),
      'native construction full-file identity or stdout differs')
    expected_names = {'request.json', 'input.bin', 'output.bin', 'source-after.bin', 'workspace.bin',
      'CALL.json', 'OWNER_RETURN.json', 'owner.json', 'owner.json.request.json',
      'owner.json.stdout.log', 'owner.json.stderr.log', 'stdout.bin', 'stderr.bin'}
    c.require(inventory(folder) == expected_names, 'native construction output domain differs')
    return full[:result_size], {'view': view, 'request': c.pin(folder / 'request.json', request_raw),
        'receipt': c.pin(folder / 'CALL.json', receipt_raw), 'owner': owned,
        'complete_files': files, 'stdout': c.pin(folder / 'stdout.bin', stdout)}

class Session:
    def __init__(self, folder, context, compiler, cold_report, source_names, *, execute=False):
        c.require(type(execute) is bool, 'explicit construction execution selection required')
        self.capture, self.root, self.rows, self.sources, self.seed, self.cold = c.current_context(context, compiler, cold_report)
        self.folder = c.canonical_path(folder, fresh=execute)
        c.require(self.root == ROOT and not self.folder.is_relative_to(ROOT), 'construction source/output relation differs')
        self.context, self.compiler, self.cold_report, self.execute = context, compiler, cold_report, execute
        self.held = {name: self.capture.read(ROOT / name) for name in dict.fromkeys((*SOURCES, *source_names))}
        c.require(all(self.sources.get(n) == c.digest(raw) for n, raw in self.held.items()),
                  'construction implementation or input is outside current cold source')
        self.stages, self.calls, self.products, self.expected = {}, {}, {}, {'BUILD.json'}
        if execute:
            self.folder.mkdir(mode=0o700)
        self.output_handles = c.modules()[0].Outputs()

    def compile(self, label, source):
        fixed_name(label)
        c.require(label not in self.stages and source in self.held, 'unique admitted compile stage required')
        api = c.modules()[0].compiler_api
        if self.execute:
            api.compile_stage(self.folder, label, Path(self.compiler['path']), self.held[source])
        path, raw, receipt, files = c.native_stage(self.capture, self.folder, label,
            Path(self.compiler['path']), self.seed, self.held[source], c.digest(self.held['tools/hia_selfhost_child.py']))
        self.expected.update(Path(row['path']).name for row in files.values())
        self.stages[label] = {'source': source, 'image': c.pin(path, raw), 'receipt': receipt, 'files': files}
        return path, raw

    def call(self, label, view, image, raw, wire):
        fixed_name(label)
        c.require(label not in self.calls and view in child.VIEWS and type(wire) is bytes
          and 0 < len(wire) <= child.VIEWS[view][0], 'unique bounded construction call required')
        image = c.canonical_path(image)
        folder = self.folder / label
        if self.execute:
            folder.mkdir(mode=0o700)
            request = {'schema': child.SCHEMA, 'view': view, 'image': str(image),
              'image_sha256': c.digest(raw), 'input': str(folder / 'input.bin'),
              'input_sha256': c.digest(wire), 'output_directory': str(folder)}
            c.modules()[0].write_new(folder / 'input.bin', wire)
            c.modules()[0].write_new(folder / 'request.json', c.encoded(request))
            result = owner.run_owned([sys.executable, '-I', '-S', '-B', str(ROOT / CHILD), str(folder / 'request.json')],
              cwd=folder, env=ENV, stdout_path=folder / 'stdout.bin', stderr_path=folder / 'stderr.bin',
              receipt_path=folder / 'owner.json', qualification_seconds=20, cleanup_seconds=3)
            c.modules()[0].write_new(folder / 'OWNER_RETURN.json', c.encoded(result))
        product, evidence = read_call(self.capture, folder, view, image, raw, wire, self.held[OWNER])
        self.calls[label] = evidence
        self.expected.update(label + '/' + name for name in inventory(folder))
        return product

    def publish(self, name, raw, mode=0o500):
        fixed_name(name)
        c.require(name not in self.products and type(raw) is bytes and 0 < len(raw) <= 64 << 20
                  and mode in (0o400, 0o500), 'closed native product publication required')
        path = self.folder / name
        if self.execute:
            c.modules()[0].write_new(path, raw, mode, outputs=self.output_handles)
        observed = c.read_bounded(self.capture, path, max(c.CAPACITY, len(raw)))
        c.require(observed == raw and stat.S_IMODE(path.lstat().st_mode) == mode,
                  'published complete native product differs')
        self.products[name] = c.pin(path, observed); self.expected.add(name)
        return path

    def finish(self, kind, details):
        c.require(type(kind) is str and type(details) is dict, 'explicit producer kind and construction evidence required')
        self.recheck()
        expected = {'schema': SCHEMA, 'status': 'CURRENT_NATIVE_PRODUCTS_BUILT', 'kind': kind,
          'context': self.context, 'compiler': self.compiler, 'cold_report': self.cold_report,
          'source_sha256': {name: c.digest(raw) for name, raw in self.held.items()},
          'compilations': self.stages, 'native_calls': self.calls,
          'products': self.products, 'details': details, **SCOPE}
        if self.execute:
            c.modules()[0].write_new(self.folder / 'BUILD.json', c.encoded(expected), outputs=self.output_handles)
        raw = self.capture.read(self.folder / 'BUILD.json', limit=8 << 20)
        c.require(c.same(c.document(raw), expected) and inventory(self.folder) == self.expected,
                  'complete construction report or file domain differs')
        self.recheck()
        return {'schema': 'hepta.hia.current-worker-product-admission.v1', 'kind': kind,
          'context': self.context, 'compiler': self.compiler, 'cold_report': self.cold_report,
          'original_report': c.pin(self.folder / 'BUILD.json', raw), 'construction': expected,
          'products': self.products, **SCOPE}

    def recheck(self):
        self.output_handles.close(); self.capture.close()
        c.require(c.same(c.modules()[0].compiler_api.source_manifest(), self.sources),
                  'complete construction source changed')

    def failure(self, error):
        if self.execute and self.folder.exists() and not (self.folder / 'BUILD.json').exists():
            try:
                c.modules()[0].write_new(self.folder / 'FAILURE.json', c.encoded({
                    'schema': SCHEMA, 'status': 'FAIL', 'error': {'type': type(error).__name__, 'message': str(error)},
                    'context': self.context, 'compiler': self.compiler, 'cold_report': self.cold_report,
                    'completed_compilations': self.stages, 'completed_native_calls': self.calls,
                    'completed_products': self.products, **SCOPE}))
            finally:
                self.recheck()

def prelude(records):
    from tools.hia_release_prelude_recipe import PreludeRecipe
    recipe = PreludeRecipe()
    for name, ref in records.items():
        fixed_name(name)
        data = recipe.import_product('current-producer-' + name)
        recipe.node(8, (recipe.length(data), recipe.q(ref['bytes'])))
        recipe.node(9, (data,), bytes.fromhex(ref['sha256']))
        recipe.publish(name, data, ref['sha256'])
    return recipe
