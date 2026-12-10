"""Execute the original query fixtures and exact old/new argv refusals."""
from __future__ import annotations
import json,os,subprocess,unittest
from hashlib import sha256
from pathlib import Path
from tests import test_hia_core_edit_runtime as original
from tests.test_hia_edit_batch import selected
from tests.test_hia_program_tools import scalar_program

ROOT=Path(__file__).resolve().parents[1]
def pin(raw):return sha256(raw).hexdigest()
def identity(path):
    st=path.stat()
    return [getattr(st,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')]

class QueryArgumentCallerNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release=Path(os.environ['HIA_QUERY_ARGUMENT_NATIVE_RELEASE']).resolve(strict=True)
        cls.new=cls.release/'hia-prepare-edit-query'
        cls.old=Path(os.environ['HIA_QUERY_ARGUMENT_PREDECESSOR_QUERY']).resolve(strict=True)
        cls.output=Path(os.environ['HIA_QUERY_ARGUMENT_CALLER_EVIDENCE']).absolute()
        cls.output.mkdir(mode=0o700);cls.rows=[];cls.groups={}
        paths=[cls.new,cls.old,ROOT/'tests/test_hia_core_edit_runtime.py',
         ROOT/'tools/hia_core_edit_query.S',ROOT/'examples/hia_bootstrap/core_edit/query.hepta',
         Path(__file__).resolve(),ROOT/'tools/generate_hia_core_query_arguments.py']
        cls.captured={path:(path.read_bytes(),identity(path)) for path in paths}
        cls.raw=original.wire([scalar_program(),selected('answer','attrs','increment')])
        (cls.output/'START.json').write_text(json.dumps({'inputs':{str(path):{'bytes':len(raw),'sha256':pin(raw),'identity':before} for path,(raw,before) in cls.captured.items()}},sort_keys=True,indent=2)+'\n')

    @classmethod
    def tearDownClass(cls):
        unchanged=all(path.read_bytes()==raw and identity(path)==before for path,(raw,before) in cls.captured.items())
        report={'schema':'hepta.hia.query-argument-native-caller-controls.v1','source_and_inputs_unchanged':unchanged,
          'whole_cold_qualified':False,'installed_qualified':False,'component_only':True,'original_groups':cls.groups,
          'inputs':{str(path):{'bytes':len(raw),'sha256':pin(raw),'identity':before} for path,(raw,before) in cls.captured.items()},
          'actual_calls':cls.rows}
        (cls.output/'observations.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('query caller source or input changed')

    def paired(self,args=(),raw=None,*,name='hia-prepare-edit-query',expected_status=None):
        raw=self.raw if raw is None else raw
        number=len(self.rows)//2
        (self.output/f'pair-{number}.input').write_bytes(raw)
        results=[]
        for kind,binary in (('old',self.old),('new',self.new)):
            actual=subprocess.run([name,*args],executable=binary,input=raw,capture_output=True,
                                  env={'PATH':''},timeout=20,check=False)
            (self.output/f'pair-{number}.{kind}.stdout').write_bytes(actual.stdout)
            (self.output/f'pair-{number}.{kind}.stderr').write_bytes(actual.stderr)
            row={'test':self._testMethodName,'pair':number,'implementation':kind,'argv':[name,*args],
             'input_bytes':len(raw),'input_sha256':pin(raw),'returncode':actual.returncode,
             'stdout_bytes':len(actual.stdout),'stdout_sha256':pin(actual.stdout),
             'stderr_bytes':len(actual.stderr),'stderr_sha256':pin(actual.stderr)}
            self.rows.append(row)
            with (self.output/'native-calls.jsonl').open('a') as stream:stream.write(json.dumps(row,sort_keys=True)+'\n')
            results.append((actual.returncode,actual.stdout,actual.stderr))
        self.assertEqual(results[1],results[0],(args,name,results[0][0],results[1][0],results[0][1][:160],results[1][1][:160]))
        if expected_status is not None:self.assertEqual(results[1][0],expected_status)
        return results[1]

    def test_original_complete_core_edit_and_impact_fixtures(self):
        count=original.check_release(self.release)
        self.assertGreater(count,40)
        self.groups['check_release']={'passed':True,'cases':count,
          'original_source_sha256':pin((ROOT/'tests/test_hia_core_edit_runtime.py').read_bytes())}

    def test_original_agent_diagnostic_fixtures_use_the_native_owner(self):
        count=original.check_agent_diagnostics(self.new)
        self.assertEqual(count,8)
        self.groups['check_agent_diagnostics']={'passed':True,'cases':count,
          'original_source_sha256':pin((ROOT/'tests/test_hia_core_edit_runtime.py').read_bytes())}

    def test_exact_argument_count_option_and_origin_refusals(self):
        bad=[('unexpected',),('',),('--agent-compac',),('--agent-compactx',),('--AGENT-compact',),
          ('--agent-compact',''),('--agent-compact','a'*63),('--agent-compact','a'*65),
          ('--agent-compact','A'*64),('--agent-compact','g'*64),('--agent-compact','/'*64),
          ('--agent-compact','0'*64,'extra'),('a','b','c','d')]
        for args in bad:
            with self.subTest(args=args):self.paired(args,expected_status=64)
        self.paired(expected_status=0)
        self.paired(('--agent-compact',),expected_status=0)

    def test_origin_all_nibble_values_and_positions_match_full_query_bytes(self):
        for at in range(64):
            value=bytearray(b'0'*64);value[at]=b'0123456789abcdef'[at%16]
            result=self.paired(('--agent-compact',value.decode()),expected_status=0)
            parsed=json.loads(result[1]);self.assertEqual(parsed['input_sha256'],value.decode())

    def test_alias_diagnostics_and_nonaliases_match_exact_existing_errors(self):
        doc=scalar_program();site=selected('answer','attrs','increment');site['function']='missing'
        invalid=original.wire([doc,site])
        aliases=('hia-prepare-agent-edit-query','hia-prepare-agent-edit-quer',
         'hia-prepare-agent-edit-queryx','/tmp/hia-prepare-agent-edit-query')
        for name in aliases:
            for raw in (self.raw,invalid):
                for args in ((),('--agent-compact',),('--agent-compact','a'*64)):
                    with self.subTest(name=name,args=args,valid=raw==self.raw):
                        self.paired(args,raw,name=name,expected_status=0 if raw==self.raw else 2)

    def test_capture_bounds_preserve_long_argv_refusals(self):
        for args in (('x'*10000,),('--agent-compact','a'*10000),('--agent-compact','f'*64+'x'*10000)):
            self.paired(args,expected_status=64)
        self.paired(('--agent-compact',),name='x'*10000,expected_status=0)

    def test_original_input_byte_limit_and_malformed_core_still_match(self):
        for raw in (b'',b'[{},{}]invalid',b'[]',b'\0',b' '*(16777219+1)):
            result=self.paired(raw=raw)
            self.assertIn(result[0],(2,3))
        self.paired(('--agent-compact','a'*64),b'[{},{}]invalid',expected_status=2)

    def test_nominal_original_inputs_and_origin_selection_match_complete_bytes(self):
        for document,site,expected in original.nominal_query_fixtures():
            raw=b' \t[  '+original.wire(document,pretty=True)+b' , '+original.wire(site)+b']  \n'
            result=self.paired(raw=raw,expected_status=0)
            self.assertEqual(json.loads(result[1]),expected)
