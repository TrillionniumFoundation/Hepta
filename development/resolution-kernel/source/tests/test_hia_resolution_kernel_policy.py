"""Compare the new fixed HIA policy with the independent resolution checker.

This is a source-policy development control, not an installed/native result.
Every exercised request/reply can be retained for later byte-exact native replay.
"""
from __future__ import annotations

import base64
import hashlib
import itertools
import json
import os
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.generate_hia_resolution_kernel import CONSTANTS, policy_source
from tools.hia_resolution_kernel_reference import (
    InvalidCertificate, MAX_VARIABLES, Resolution, check,
    encode_certificate, encode_formula, parse_formula,
)


def bounded(view, offset, amount):
    if type(offset) is not int or type(amount) is not int:
        raise AssertionError('nonintegral memory access')
    if offset < 0 or amount < 0 or offset > len(view) or amount > len(view)-offset:
        raise AssertionError(('out-of-bounds policy access', offset, amount, len(view)))
    return memoryview(view)[offset:offset+amount]


def load_word(view, offset):
    return int.from_bytes(bounded(view, offset, 8), 'little')


def load_word_be(view, offset):
    return int.from_bytes(bounded(view, offset, 8), 'big')


def store_word(view, offset, value):
    assert type(value) is int and 0 <= value < 1 << 64
    bounded(view, offset, 8)[:] = value.to_bytes(8, 'little')


def read_byte(view, offset):
    return bounded(view, offset, 1)[0]


def store_byte(view, offset, value):
    assert type(value) is int and 0 <= value < 256
    bounded(view, offset, 1)[0] = value


def fill(view, offset, amount, value):
    assert type(value) is int and 0 <= value < 256
    bounded(view, offset, amount)[:] = bytes((value,))*amount
    return 0


POLICY = policy_source()
assert hashlib.sha256(POLICY.encode()).hexdigest() == '5ea9d8925adb1aa5821e7fad2bcd65c016434da65c12b4989d087117412cf83c'
ENVIRONMENT = {'readbuf':bytes, 'mutbuf':bytearray, 'u32':int, 'u64':int,
               'length':len, 'byte':read_byte, 'store':store_byte,
               'word_load':load_word, 'word_load_be':load_word_be,
               'word_store':store_word, 'fill_range':fill}
# This executes only the fixed authored policy above, never certificate content.
exec(compile(POLICY, '<fixed-resolution-kernel-policy>', 'exec'), ENVIRONMENT)
ENTRY = ENVIRONMENT['resolution_kernel']
GUARD = b'\x5a'*16
WORKSPACE_BYTES = bytearray(GUARD + bytes(CONSTANTS['WORKSPACE']) + GUARD)
WORKSPACE = memoryview(WORKSPACE_BYTES)[16:-16]
CASES = []


def packet(raw, proof, budget=CONSTANTS['MAX_VISITS']):
    return b'HIARKQ01' + struct.pack('<3Q', len(raw), len(proof), budget) + raw + proof


def patch_word(raw, at, value):
    return raw[:at] + struct.pack('<Q', value) + raw[at+8:]


class ResolutionPolicyControls(unittest.TestCase):
    def example(self):
        raw = encode_formula(2, ((2,4),(3,4),(2,5),(3,5)))
        proof = encode_certificate(parse_formula(raw), (
            Resolution(0,1,1,(4,)), Resolution(2,3,1,(5,)), Resolution(4,5,2,()),
        ),6)
        return raw, proof

    def execute(self, wire, *, output_size=128, workspace=WORKSPACE, expected_status=None):
        out = bytearray(b'\xa5'*output_size)
        before = bytes(wire)
        returned = ENTRY(wire, out, workspace)
        self.assertEqual(wire, before)
        self.assertEqual(WORKSPACE_BYTES[:16], GUARD)
        self.assertEqual(WORKSPACE_BYTES[-16:], GUARD)
        if output_size < 128:
            self.assertEqual(returned, (1 << 32)-1)
            self.assertEqual(out, b'\xa5'*output_size)
        else:
            self.assertEqual(returned, 128)
            self.assertEqual(out[:8], b'HIARKR01')
            status = struct.unpack_from('<Q',out,8)[0]
            self.assertIn(status,(0,1,2))
            if expected_status is not None:
                self.assertEqual(status,expected_status)
        CASES.append({'test':self.id(),'ordinal':len(CASES),
                      'request_bytes':len(wire),'request_sha256':hashlib.sha256(wire).hexdigest(),
                      'request_base64':base64.b64encode(wire).decode(),
                      'workspace_bytes':len(workspace),'output_bytes':output_size,
                      'return':returned,'reply_base64':base64.b64encode(out).decode(),
                      'reply_sha256':hashlib.sha256(out).hexdigest()})
        return bytes(out)

    def compare(self, raw, proof):
        try:
            accepted = check(raw,proof)
        except InvalidCertificate:
            accepted = None
        out = self.execute(packet(raw,proof), expected_status=int(accepted is not None))
        if accepted is not None:
            self.assertEqual(out[64:96],hashlib.sha256(raw).digest())
            self.assertEqual(out[96:128],hashlib.sha256(proof).digest())
            self.assertEqual(struct.unpack_from('<4Q',out,24),
                             (accepted.initial_clauses,accepted.checked_resolutions,
                              accepted.final_clause,accepted.variables))
        return accepted

    def test_01_real_multistep_empty_initial_and_duplicate_resolvents(self):
        raw,proof=self.example()
        self.assertIsNotNone(self.compare(raw,proof))
        for rows in (((),),()):
            raw=encode_formula(0,rows)
            proof=encode_certificate(parse_formula(raw),(),0)
            self.compare(raw,proof)
        raw=encode_formula(2,((2,4,4),(3,4),(5,)))
        for claim in ((4,),(4,4),(4,4,4)):
            proof=encode_certificate(parse_formula(raw),
                (Resolution(0,1,1,claim),Resolution(3,2,2,())),4)
            self.assertIsNotNone(self.compare(raw,proof))

    def test_02_all_two_variable_pairs_reject_false_empty_claims(self):
        literals=(2,3,4,5)
        clauses=tuple(tuple(lit for bit,lit in enumerate(literals) if mask & (1<<bit))
                      for mask in range(16))
        accepted=0
        for left,right in itertools.product(clauses,repeat=2):
            raw=encode_formula(2,(left,right))
            for pivot in (1,2):
                proof=encode_certificate(parse_formula(raw),(Resolution(0,1,pivot,()),),2)
                result=self.compare(raw,proof)
                if result is not None:
                    accepted+=1
                    for assignment in itertools.product((False,True),repeat=2):
                        satisfied=lambda clause:any(bool(assignment[lit//2-1]) != bool(lit%2)
                                                    for lit in clause)
                        self.assertFalse(satisfied(left) and satisfied(right))
        self.assertEqual(accepted,2)

    def test_03_flip_every_certificate_byte(self):
        raw,proof=self.example()
        for at in range(len(proof)):
            altered=proof[:at]+bytes((proof[at]^1,))+proof[at+1:]
            with self.subTest(byte=at):
                self.compare(raw,altered)

    def test_04_every_truncation_and_trailing_bytes(self):
        raw,proof=self.example()
        for end in range(len(raw)):
            self.compare(raw[:end],proof)
        for end in range(len(proof)):
            self.compare(raw,proof[:end])
        for tail in (b'\0',b'\0'*4,b'\xff'*8):
            self.compare(raw+tail,proof)
            self.compare(raw,proof+tail)
        wire=packet(raw,proof)
        for end in range(32):
            self.execute(wire[:end],expected_status=0)
        for at in (8,16):
            for value in (0,1,(1<<64)-1):
                self.execute(patch_word(wire,at,value),expected_status=0)
        self.execute(b'HIARKQ00'+wire[8:],expected_status=0)

    def test_05_parent_cycles_and_u64_extreme_headers(self):
        raw,proof=self.example()
        for at in (64,72):
            for parent in (4,5,6,(1<<64)-1):
                self.compare(raw,patch_word(proof,at,parent))
        for at in (40,48,56,80,88):
            for value in ((1<<64)-1,1<<63):
                self.compare(raw,patch_word(proof,at,value))
        for at in (8,16,24):
            for value in ((1<<64)-1,1<<63):
                self.compare(patch_word(raw,at,value),proof)

    def test_06_sha_block_boundaries_and_maximum_literal(self):
        for amount in range(33):
            # An initial empty clause is selected; every supplied later byte is
            # nevertheless part of the bound formula and certificate digests.
            raw=encode_formula(1,((),(2,)*amount,(3,)))
            proof=encode_certificate(parse_formula(raw),(),0)
            self.assertIsNotNone(self.compare(raw,proof))
        raw=encode_formula(MAX_VARIABLES,((2*MAX_VARIABLES,),(2*MAX_VARIABLES+1,)))
        proof=encode_certificate(parse_formula(raw),(Resolution(0,1,MAX_VARIABLES,()),),2)
        self.assertIsNotNone(self.compare(raw,proof))

    def test_07_exact_formula_identity_and_unused_bad_step(self):
        raw,proof=self.example()
        for rows in (((3,4),(2,4),(2,5),(3,5)),
                     ((2,2,4),(3,4),(2,5),(3,5))):
            self.assertIsNone(self.compare(encode_formula(2,rows),proof))
        raw=encode_formula(1,((),(2,),(3,)))
        proof=encode_certificate(parse_formula(raw),(Resolution(1,2,1,(2,)),),0)
        self.assertIsNone(self.compare(raw,proof))
        proof=encode_certificate(parse_formula(raw),(Resolution(1,2,1,()),),0)
        self.assertIsNotNone(self.compare(raw,proof))

    def test_08_literal_visit_budgets_fail_closed(self):
        raw,proof=self.example()
        for budget in (1,17,18,32,46,51):
            out=self.execute(packet(raw,proof,budget),expected_status=2)
            self.assertEqual(struct.unpack_from('<Q',out,16)[0],19)
        self.execute(packet(raw,proof,52),expected_status=1)
        for budget in (0,CONSTANTS['MAX_VISITS']+1,(1<<64)-1):
            self.execute(packet(raw,proof,budget),expected_status=0)
        self.assertIsNotNone(self.compare(raw,proof))

    def test_09_short_output_and_workspace_are_bounded(self):
        raw,proof=self.example()
        wire=packet(raw,proof)
        for size in (0,1,7,8,127):
            self.execute(wire,output_size=size)
        for size in (0,1,4095,CONSTANTS['WORKSPACE']-1):
            space=memoryview(WORKSPACE)[:size]
            before=hashlib.sha256(space).digest()
            self.execute(wire,workspace=space,expected_status=0)
            self.assertEqual(hashlib.sha256(space).digest(),before)
        self.assertIsNotNone(self.compare(raw,proof))


def main():
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ResolutionPolicyControls)
    assert suite.countTestCases()==9
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    path=os.environ.get('HIA_RESOLUTION_CONTROL_CASES')
    if path:
        data={'schema':'hepta.resolution-kernel.source-policy-cases.v1',
              'python':sys.version,'policy_sha256':hashlib.sha256(POLICY.encode()).hexdigest(),
              'tests':result.testsRun,'errors':len(result.errors),'failures':len(result.failures),
              'skipped':len(result.skipped),'cases':CASES,
              'native_executed':False,'installed_qualified':False}
        target=Path(path)
        with target.open('x',encoding='utf-8') as stream:
            stream.write(json.dumps(data,sort_keys=True,indent=2)+'\n')
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':
    raise SystemExit(main())
