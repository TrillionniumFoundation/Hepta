"""Ordinary data/FD controls only; these tests do not run an iOS app or HIA."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("_ios_protocol_tested",ROOT/"tools/hia_ios_app_protocol.py")
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
IDENTITY = "c" * 64
NAMESPACE = "a" * 32
INSTANCE = "d" * 32


def request(index=0):
    return p.make_request(IDENTITY,NAMESPACE,index)


def result(index=0, before=104):
    req = request(index)
    byte,length = p.INPUT_PAIRS[index]
    raw = sha256(bytes([byte])*length).digest()
    amount = 4*(2+(length != 0))
    return {
        "schema":p.RESULT_SCHEMA,"status":"completed","request":req,
        "request_sha256":sha256(p.canonical(req)).hexdigest(),"identity_sha256":IDENTITY,
        "execution_id":"f"*32,"started_monotonic_ns":1_000_000,"ended_monotonic_ns":2_000_000,
        "native_words":[int.from_bytes(raw[i:i+8],"little") for i in range(0,32,8)],
        "hia_digest_hex":raw.hex(),"reference_digest_hex":raw.hex(),
        "reference_implementation":"CommonCrypto.CC_SHA256-independent-only",
        "independent_match":True,"native_calls":4,"counters_before":[before,before,0,0],
        "counters_after":[before+amount,before+amount,0,0],
        "resource_custody":"retained-eight-slot-caller-cumulative",
        "actual_mapped_bytes_proved":False,"whole_backend_qualified":False,"whole_runtime_qualified":False,
    }


def original_case():
    rows = []
    for byte,length in p.INPUT_PAIRS:
        answer = sha256(bytes([byte])*length).digest()
        for word in range(4):
            rows.append({"name":"digest","arguments":[byte,length,word],
                         "expected":int.from_bytes(answer[8*word:8*word+8],"little"),"failure":None})
    return {"name":"shipping-sha256-word","relative_directory":"cases/33-shipping-sha256-word",
            "runtime":"multi","leak_control":False,"expected_returncode":0,"exports":["digest"],
            "counters":[104,104,0,0],"rows":rows}


class WireControls(unittest.TestCase):
    def test_all_nine_original_pairs_and_exact_u64_words(self):
        ids = set()
        before = 104
        for index,pair in enumerate(p.INPUT_PAIRS):
            req = request(index); ids.add(req["id"])
            self.assertEqual(p.request_bytes(p.canonical(req),identity_sha256=IDENTITY),req)
            got = result(index,before)
            self.assertEqual(p.result_bytes(p.canonical(got),req),got)
            before = got["counters_after"][0]
        self.assertEqual(len(ids),9)
        self.assertEqual(before,208)

    def test_duplicate_extra_noncanonical_and_nonfinite_json_are_rejected(self):
        raw = p.canonical(request())
        bad = [raw+b"\n",b'{"a":1,"a":1}',b'{"b":0,"a":1}',b'{"a":NaN}',
               b'{"a":Infinity}',b'{"a":-Infinity}',b'{"a":"\\u00e9"}',b"\xff",b"{}",b""]
        for value in bad:
            with self.subTest(value=value),self.assertRaises(ValueError):
                p.request_bytes(value)

    def test_typed_input_booleans_float_strings_and_nonregistered_are_rejected(self):
        for field in ("byte","length"):
            for value in (True,False,1.0,"0",None,-1,1<<64):
                item = request(); item["input"][field] = value
                with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                    p.request_document(item)
        item = request(); item["input"] = {"byte":1,"length":1}
        with self.assertRaises(ValueError): p.request_document(item)

    def test_request_identity_does_not_change_when_transport_session_changes(self):
        req = request(3)
        one = p.envelope(req,"1"*32); two = p.envelope(req,"2"*32)
        self.assertNotEqual(one,two)
        self.assertEqual(p.envelope_bytes(one)["request"],p.envelope_bytes(two)["request"])
        for bad in (IDENTITY.upper(),"0"*64,IDENTITY[:-1],None,True):
            item = request(); item["identity_sha256"] = bad
            with self.assertRaises(ValueError): p.request_document(item)
        with self.assertRaises(ValueError): p.request_document(req,identity_sha256="e"*64)

    def test_frame_bounds_trailing_data_and_partial_frames(self):
        raw = p.canonical(request())
        self.assertEqual(p.unframe(p.frame(raw)),raw)
        for bad in (b"",b"\0",b"\0"*4,p.frame(raw)[:-1],p.frame(raw)+b"x",struct.pack(">I",65537)+b"x"):
            with self.assertRaises(ValueError): p.unframe(bad)
        with self.assertRaises(ValueError): p.frame(b"x"*1025,maximum=1024)

    def test_only_explicit_local_literal_ipv4_and_exact_ports(self):
        for host in ("10.1.2.3","172.16.0.2","192.168.1.1","169.254.1.2","127.0.0.1"):
            self.assertEqual(p.endpoint(host,1234),(host,1234))
        for host in ("example.com","8.8.8.8","224.0.0.1","0.0.0.0","::1","192.168.01.1",None):
            with self.assertRaises(ValueError): p.endpoint(host,1234)
        for port in (True,1.0,"1234",0,65536,None):
            with self.assertRaises(ValueError): p.endpoint("127.0.0.1",port)

    def test_ack_unknown_is_preserved_and_cannot_claim_execution(self):
        req = request()
        for state in ("accepted","replayed","unknown","conflict","refused"):
            ack = {"schema":p.ACK_SCHEMA,"id":req["id"],"request_sha256":sha256(p.canonical(req)).hexdigest(),
                   "state":state,"new_execution":state=="accepted","process_instance":INSTANCE}
            self.assertEqual(p.ack_document(ack,req)["state"],state)
            bad=deepcopy(ack);bad["new_execution"]=not bad["new_execution"]
            with self.assertRaises(ValueError):p.ack_document(bad,req)
        for state in ({},[],None,True,"completed"):
            ack["state"]=state
            with self.assertRaises(ValueError):p.ack_document(ack,req)
        ack["state"]="refused";ack["process_instance"]="0"*32;ack["new_execution"]=False
        with self.assertRaises(ValueError):p.ack_document(ack,req)

    def test_missing_unknown_and_false_completed_results_are_rejected(self):
        for change in ({"status":"unknown"},{"status":"accepted"},{"independent_match":False},
                       {"independent_match":1},{"whole_backend_qualified":True},
                       {"actual_mapped_bytes_proved":True},{"whole_runtime_qualified":True},
                       {"native_calls":True},{"native_calls":4.0},{"native_calls":3}):
            value=result();value.update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):p.result_document(value,request())
        value=result();del value["native_words"]
        with self.assertRaises(ValueError):p.result_document(value,request())
        value=result();value["extra"]="unreviewed"
        with self.assertRaises(ValueError):p.result_document(value,request())

    def test_changed_word_bytes_or_oracle_do_not_pass(self):
        for field in ("hia_digest_hex","reference_digest_hex"):
            value=result(4);value[field]="0"*64
            with self.assertRaises(ValueError):p.result_document(value,request(4))
        for index in range(4):
            value=result(4);value["native_words"][index]^=1
            with self.assertRaises(ValueError):p.result_document(value,request(4))
        for scalar in (True,-1,1<<64,1.0,"1"):
            value=result();value["native_words"][0]=scalar
            with self.assertRaises(ValueError):p.result_document(value,request())

    def test_counter_reset_leak_denial_and_u32_overflow_are_rejected(self):
        for before,after in (([104,104,0,0],[8,8,0,0]),([104,104,0,0],[112,111,1,0]),
                             ([104,104,0,0],[112,112,0,1]),([104,103,0,0],[112,111,0,0]),
                             ([104,104,1,0],[112,112,0,0]),([True,True,0,0],[9,9,0,0]),
                             ([1<<32,1<<32,0,0],[(1<<32)+8,(1<<32)+8,0,0])):
            value=result();value.update(counters_before=before,counters_after=after)
            with self.subTest(before=before,after=after),self.assertRaises(ValueError):
                p.result_document(value,request())

    def test_original_absolute_native_interval_never_resets(self):
        for start,end in ((0,1),(2,1),(1,25_000_000_002),(True,2),(1,2.0),(1,1<<64)):
            value=result();value.update(started_monotonic_ns=start,ended_monotonic_ns=end)
            with self.subTest(start=start,end=end),self.assertRaises(ValueError):p.result_document(value,request())

    def test_different_id_body_or_identity_cannot_replay_terminal(self):
        value=result()
        for mutation in ("id","input","identity_sha256"):
            changed=request()
            if mutation=="id":changed["id"]="e"*64
            elif mutation=="input":changed["input"]={"byte":0,"length":1}
            else:changed["identity_sha256"]="e"*64
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                p.result_document(value,changed)

    def test_complete_36_original_startup_rows_and_counter_observation(self):
        case=original_case();raw=p.expected_startup_stdout(case)
        self.assertEqual(len(raw.splitlines()),37)
        self.assertEqual(p.check_startup_stdout(case,raw)["case_observations"],36)
        for bad in (raw[:-1],raw+b"x",raw.replace(b"104 104",b"104 103"),raw.replace(b"case 0 ",b"case 1 ",1)):
            with self.assertRaises(ValueError):p.check_startup_stdout(case,bad)
        for index in range(36):
            changed=deepcopy(case);changed["rows"][index]["expected"]^=1
            with self.assertRaises(ValueError):p.original_case(changed)
        changed=deepcopy(case);changed["rows"].pop()
        with self.assertRaises(ValueError):p.original_case(changed)


if __name__=="__main__":
    unittest.main()
