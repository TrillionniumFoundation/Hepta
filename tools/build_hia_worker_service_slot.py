"""Construct eleven retained Service-slot products with the current cold B3.

Original native children keep their 20-second, one-MiB, CPU10 and 256-MiB
limits. Late entry configuration and installation remain separate owner work.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
import re
import struct
from tools import hia_current_worker_producer_prelude as c
from tools import hia_current_worker_products as products
from tools.hia_current_worker_controller_products import Capture
from tools.hia_native_adapter_binding import read_adapter_binding, verify_adapter
from tools.build_hia_source_build import _check_call_receipt
from tools import generate_hia_native_filter as filters

ROOT = Path(__file__).resolve().parents[1]
DRIVER = 'tools/build_hia_worker_service_slot.py'
BUILD_SCHEMA = 'hepta.hia.current-native-worker-service-slot-products.v1'
CAPACITY = 1 << 20
PRODUCTS = {
 'hia-service-slot-lease-launcher': {
  'sources': ('launcher', 'capsule'), 'packer': 'launcher_packer', 'magic': b'HIASLP01',
  'adapter': 'tools/hia_service_slot_lease_launcher.S'},
 'hia-service-slot-lease-install-bind': {
  'sources': ('install_bind',), 'packer': 'install_bind_packer', 'magic': b'HIASBP01',
  'filter': (64 << 20, 32 << 20, 2 << 20), 'filter_profile': 'service-install-bind-v1'},
 'hia-service-slot-lease-capsule-check': {
  'sources': ('capsule_check',), 'packer': 'capsule_check_packer', 'magic': b'HIASCKP1',
  'filter': ((8 << 20) + 64, 128, 2 << 20), 'filter_profile': 'service-capsule-check-v1'},
 'hia-service-slot-lease-entry-pack': {
  'sources': ('entry_packer',), 'packer': 'native_filter_packer', 'magic': b'HIAFLT01',
  'filter': (8 << 20, 8 << 20, 16 << 20)},
 'service-slot-lease-entry.image.bin': {'sources': ('entry',), 'mode': 0o400},
 'hia-service-slot-lease-worker-carrier': {
  'sources': ('flow',), 'packer': 'flow_packer', 'magic': b'HIADPK01',
  'adapter': 'tools/hia_service_slot_lease_flow_syscalls.S'},
 'hia-service-slot-lease-filter': {
  'sources': ('filter',), 'packer': 'typed_filter_packer', 'magic': b'HIADPK01',
  'adapter': 'tools/hia_service_slot_lease_typed_filter.S'},
 'hia-service-slot-lease-store-unique': {
  'sources': ('store_transport',), 'packer': 'store_packer', 'magic': b'HIADPK01',
  'adapter': 'tools/hia_service_slot_lease_store_unique.S'},
 'hia-service-slot-lease-invoke-filter': {
  'sources': ('invoke_filter',), 'packer': 'invoke_packer', 'magic': b'HIASLI01',
  'filter': ((16 << 20) + 4096, 8192, 64 << 20), 'filter_profile': 'service-invoke-v1'},
 'hia-service-slot-lease-buffer-filter': {
  'sources': ('buffer_filter',), 'packer': 'buffer_packer', 'magic': b'HIASLB01',
  'filter': (8192, 8192, 0), 'filter_profile': 'service-buffer-v1'},
 'hia-service-slot-lease-call': {
  'sources': ('call',), 'packer': 'call_packer', 'magic': b'HIASLCP1',
  'adapter': 'tools/hia_service_slot_lease_call.S'},
}

def source_path(stem):
    allowed = {s for spec in PRODUCTS.values() for s in spec['sources']}
    allowed.update(spec['packer'] for spec in PRODUCTS.values() if 'packer' in spec)
    c.require(type(stem) is str and stem in allowed, 'unknown Service-slot source selection')
    return ('examples/hia_bootstrap/' + ('' if stem == 'native_filter_packer' else 'service_slot_lease_')
            + stem + '.hepta')

POLICY_INPUTS = tuple(sorted({source_path(s) for spec in PRODUCTS.values()
    for s in (*spec['sources'], *((spec['packer'],) if 'packer' in spec else ())) }))
ADAPTERS = tuple(sorted({spec['adapter'] for spec in PRODUCTS.values() if 'adapter' in spec}
                        | {'tools/hia_service_slot_lease_entry.S'}))
FLOW_PORTS = ('tools/hia_worker_descriptor_ports.S', 'tools/hia_worker_peer_ports.S')
SOURCE_INPUTS = (*POLICY_INPUTS, *ADAPTERS, *FLOW_PORTS, DRIVER,
 'tools/hia_current_worker_service_products.py', 'tools/hia_current_worker_producer_prelude.py',
 'tools/hia_current_worker_products.py', 'tools/hia_current_worker_controller_products.py',
 'tools/hia_native_adapter_binding.py', 'tools/generate_hia_native_filter.py',
 'tools/build_hia_source_build.py', 'tools/build_hia_json_preflight.py',
 'tools/qualify_hia_selfhost.py', 'tools/hia_selfhost_child.py')

def pin(raw):
    c.require(type(raw) is bytes, 'complete Service-slot bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def adapter_source(spec, held):
    """Keep the original Service carrier's complete, source-visible transport.

    The retained flow packer binds the rollback variant with WORKER_SERVICE,
    descriptor ports and peer ports after the original local-label projection.
    Its binding never names only the unexpanded flow file.
    """
    c.require(any(spec is actual for actual in PRODUCTS.values()) and 'adapter' in spec,
              'closed Service adapter selection required')
    flow = held[spec['adapter']]
    if spec['adapter'] != 'tools/hia_service_slot_lease_flow_syscalls.S':
        return flow
    c.require(all(type(held[name]) is bytes and held[name] for name in FLOW_PORTS),
              'complete original descriptor and peer ports required')
    flow = b'.equ WORKER_SERVICE, 1\n' + flow
    flow = flow.replace(b'call hia_worker_', b'call .Lhia_worker_')
    ports = held[FLOW_PORTS[0]] + b'\n.text\n' + held[FLOW_PORTS[1]]
    ports = ports.replace(b'call hia_worker_', b'call .Lhia_worker_')
    ports = re.sub(br'(?m)^\.section \.note\.GNU-stack[^\n]*$', b'.text', ports)
    ports = re.sub(br'^(hia_worker_[a-z_]+):$', br'\1:\n.L\1:', ports, flags=re.MULTILINE)
    ports = ports.replace(b'.section .rodata', b'.text')
    variant = (b'.equ WORKER_COST, 1\n.equ WORKER_STORED_READ, 1\n.equ WORKER_ARTIFACT, 1\n'
               b'.equ WORKER_CONTEXT, 1\n.equ WORKER_INSPECTION, 1\n.equ WORKER_ROLLBACK, 1\n')
    return variant + flow + b'\n' + ports

def product_frame(spec, parts):
    c.require(any(spec is actual for actual in PRODUCTS.values()) and 'packer' in spec
      and type(parts) is tuple and len(parts) == len(spec['sources'])
      and all(type(raw) is bytes and 0 < len(raw) <= CAPACITY for raw in parts),
      'exact Service-slot product inputs required')
    frame = spec['magic'] + struct.pack('<'+'Q'*len(parts), *(len(raw) for raw in parts)) + b''.join(parts)
    c.require(0 < len(frame) <= CAPACITY, 'Service-slot pack input exceeds original one MiB')
    return frame

def _check_pack_output(receipt, output, *, artifact, source, capacity=CAPACITY):
    c.require(type(capacity) is int and capacity == CAPACITY and type(output) is bytes
      and len(output) == capacity and type(receipt) is dict
      and type(receipt.get('core_u32')) is int and 0 < receipt['core_u32'] <= capacity,
      'original complete one-MiB native output required')
    size = receipt['core_u32']
    _check_call_receipt(receipt, artifact=artifact, source=source, size=size)
    c.require(type(receipt.get('result_u64')) is int and receipt['result_u64'] == size
      and receipt.get('return_encoding') == 'zero-extended-u32'
      and receipt.get('output_sha256') == c.digest(output) and c.same(receipt.get('limits'), c.LIMITS)
      and output[size:] == b'\xa5' * (capacity - size),
      'Service-slot native return, resource limits or complete output tail differs')
    return output[:size]

def filter_layout(spec):
    c.require('filter' in spec and any(spec is actual for actual in PRODUCTS.values()),
              'explicit retained filter profile required')
    if 'filter_profile' in spec:
        prefix, hole = filters.retained_template(spec['filter_profile'])
    else:
        wire, output, workspace = spec['filter']
        prefix, hole = filters.template(wire_bytes=wire, output_bytes=output, workspace_bytes=workspace)
    c.require(type(prefix) is bytes and len(prefix) == 489
      and type(hole) is int and 176 < hole <= len(prefix) - 4
      and prefix[hole-1:hole+4] == b'\xe8\0\0\0\0' and prefix[96:112] == bytes(16),
      'retained Service-slot filter layout differs')
    return prefix, hole

def verify_product(name, binary, parts, held):
    c.require(type(name) is str and name in PRODUCTS and type(binary) is bytes
      and 0 < len(binary) <= CAPACITY and type(parts) is tuple
      and len(parts) == len(PRODUCTS[name]['sources'])
      and all(type(raw) is bytes and 0 < len(raw) <= CAPACITY for raw in parts),
      'complete Service-slot product comparison required')
    spec = PRODUCTS[name]
    if 'packer' not in spec:
        c.require(binary == parts[0], 'flat entry differs from its native compilation')
        return {'kind': 'flat-current-B3-entry', **pin(binary)}
    if 'adapter' in spec:
        binding = read_adapter_binding(held[source_path(spec['packer'])], adapter_source(spec,held), calls=len(parts))
        offsets, cursor = [], 0
        for raw in parts:
            offsets.append(cursor); cursor += len(raw)
        verify_adapter(binary, b''.join(parts), binding, entries=tuple(offsets))
        return {'kind': 'complete-source-bound-adapter', **pin(binary),
          'adapter_source': spec['adapter'], 'adapter_sha256': binding[0].hex(),
          'adapter_bytes': binding[1], 'call_holes': list(binding[2]), 'application_offsets': offsets}
    prefix, hole = filter_layout(spec)
    expected = bytearray(prefix + parts[0])
    struct.pack_into('<2Q', expected, 96, len(expected), len(expected))
    struct.pack_into('<i', expected, hole, len(prefix) - hole - 4)
    c.require(binary == bytes(expected), 'complete retained Service-slot filter ELF differs')
    return {'kind': 'complete-retained-filter', **pin(binary), 'wire_bytes': spec['filter'][0],
      'output_bytes': spec['filter'][1], 'workspace_bytes': spec['filter'][2], 'call_hole': hole}

def _produce(output, compiler, captured, seed, held, outputs, compiled, records, evidence):
    runner = c.digest(captured.read(products.compiler_api.CHILD))
    images = {}
    for index, path in enumerate(POLICY_INPUTS):
        label = f'source-{index:02d}'
        image, receipt = products.compiler_api.compile_stage(output, label, compiler, held[path])
        observed_image, raw, observed_receipt, _ = c.native_stage(
            captured, output, label, compiler, seed, held[path], runner)
        c.require(image == observed_image and c.same(receipt, observed_receipt),
                  'actual Service-slot compile and retained receipt differ')
        images[path] = raw
        compiled[path] = {'source': pin(held[path]), 'image': c.pin(image, raw), 'native_receipt': receipt}
    for index, (name, spec) in enumerate(PRODUCTS.items()):
        parts = tuple(images[source_path(stem)] for stem in spec['sources'])
        if 'packer' not in spec:
            product, details = parts[0], {}
        else:
            label = f'pack-{index:02d}'
            packer_source = source_path(spec['packer'])
            packer = Path(compiled[packer_source]['image']['path'])
            wire = product_frame(spec, parts)
            receipt, full = products.compiler_api.invoke(output, label, packer, wire)
            product = _check_pack_output(receipt, full, artifact=images[packer_source], source=wire)
            from tools.hia_current_worker_service_products import pack_stage
            observed, observed_receipt, observed_full, _ = pack_stage(
                captured, output, label, packer, images[packer_source], wire, runner)
            c.require(observed == product and observed_full == full and c.same(observed_receipt, receipt),
                      'actual Service-slot pack and retained receipt differ')
            request_path, full_path = output/(label+'.request.bin'), output/(label+'.complete-output.bin')
            products.write_new(request_path, wire, 0o400, outputs=outputs)
            products.write_new(full_path, full, 0o400, outputs=outputs)
            details = {'request': c.pin(request_path, wire), 'complete_output': c.pin(full_path, full),
                       'packer_source': packer_source, 'native_pack_receipt': receipt}
        details['complete_product_comparison'] = verify_product(name, product, parts, held)
        details['application_sources'] = {source_path(stem): compiled[source_path(stem)] for stem in spec['sources']}
        if name == 'service-slot-lease-entry.image.bin':
            binding = read_adapter_binding(held[source_path('entry_packer')],
                held['tools/hia_service_slot_lease_entry.S'], calls=3)
            details['deferred_configuration_adapter'] = {'adapter_bytes': binding[1],
                'adapter_sha256': binding[0].hex(), 'call_holes': list(binding[2]),
                'entry_configuration_built': False}
        products.write_new(output/name, product, spec.get('mode',0o500), outputs=outputs)
        records[name], evidence[name] = c.pin(output/name, product), details

def build(output, compiler, cold_report):
    output = c.canonical_path(output, fresh=True)
    compiler, cold_report = c.canonical_path(compiler), c.canonical_path(cold_report)
    c.require(not output.is_relative_to(ROOT) and products.compiler_api.ROOT.resolve(strict=True) == ROOT
      and products.compiler_api.NATIVE_OBSERVER is None,
      'Service-slot requires the same current Core and original disposable child')
    captured = Capture()
    seed, cold = captured.read(compiler), captured.read(cold_report)
    compiler_pin, cold_pin = c.pin(compiler,seed), c.pin(cold_report,cold)
    admitted = products.admit_cold_build(seed,cold)
    c.require(c.same(products.compiler_api.source_manifest(), admitted), 'complete current cold source differs')
    for name, expected in admitted.items():
        c.modules()[3].relative_name(name)
        c.require(c.digest(captured.read(ROOT/name)) == expected, 'complete cold source bytes differ: '+name)
    held = {name:captured.read(ROOT/name) for name in SOURCE_INPUTS}
    c.require(all(admitted.get(name)==c.digest(raw) for name,raw in held.items()),
              'Service-slot construction source is outside the admitted current cold')
    for spec in PRODUCTS.values():
        if 'adapter' in spec:
            read_adapter_binding(held[source_path(spec['packer'])],adapter_source(spec,held),calls=len(spec['sources']))
        if 'filter' in spec:filter_layout(spec)
    read_adapter_binding(held[source_path('entry_packer')],held['tools/hia_service_slot_lease_entry.S'],calls=3)
    output.mkdir(mode=0o700)
    outputs = products.Outputs()
    compiled, records, evidence, errors = {}, {}, {}, []
    primary = None
    try:
        _produce(output,compiler,captured,seed,held,outputs,compiled,records,evidence)
    except BaseException as error:
        primary = error
    finally:
        for label, close in (('captured-inputs',captured.close),('published-products',outputs.close)):
            try:close()
            except BaseException as error:errors.append({'scope':label,'error':repr(error)})
        try:
            c.require(c.same(products.compiler_api.source_manifest(),admitted),'complete final Core source differs')
        except BaseException as error:errors.append({'scope':'complete-source','error':repr(error)})
    if primary is not None or errors:
        failure={'schema':BUILD_SCHEMA,'status':'FAIL','compiler':compiler_pin,'cold_report':cold_pin,
          'error':None if primary is None else {'type':type(primary).__name__,'message':str(primary)},
          'closure_errors':errors,'completed_compilations':compiled,'completed_products':records,
          'worker_installation_qualified':False}
        products.write_new(output/'FAILURE.json',c.encoded(failure))
        raise ValueError({'service_slot_build_failed':str(output/'FAILURE.json')}) from primary
    report={'schema':BUILD_SCHEMA,'status':'PASS_CURRENT_SERVICE_SLOT_PRODUCTS',
      'compiler':compiler_pin,'cold_report':cold_pin,
      'sources':{name:pin(held[name]) for name in SOURCE_INPUTS},'products':records,
      'construction':{'compilations':compiled,'products':evidence,
                      'native_compilations':len(compiled),'native_packs':len(PRODUCTS)-1},
      'inputs_closed':True,'worker_installation_qualified':False,'subject_published':False,
      'service_slot_invocation_qualified':False,'worker_recovery_qualified':False}
    report_outputs=products.Outputs()
    try:products.write_new(output/'BUILD.json',c.encoded(report),outputs=report_outputs)
    finally:report_outputs.close()
    captured.close()
    c.require(c.same(products.compiler_api.source_manifest(),admitted),'Core source changed during report publication')
    return output/'BUILD.json'

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler',type=Path,required=True)
    parser.add_argument('--cold-report',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(argv)
    print(build(args.output,args.compiler,args.cold_report))

if __name__=='__main__':main()
