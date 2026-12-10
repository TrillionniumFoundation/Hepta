"""Complete source-domain inverses and actual physical-descriptor controls."""
import json
from pathlib import Path
import subprocess,tempfile,unittest
from tools import hia_native_final_source_profile as current
ROOT=Path(__file__).resolve().parents[1]
RETIRED='fdadac93b8c1f569af15cc5a53bcd821c45b1fdd'
BASE='cc7edff0f9a79455a87b25fd57d2c0da7e65cc88'

class NativeFinalSourceCompositionTests(unittest.TestCase):
    def read(self,name):return (ROOT/name).read_bytes()
    def retained(self,head,name):
        return subprocess.check_output(['git','--no-replace-objects','-C',str(ROOT),'show',head+':'+name])

    def test_authority_whole_inverse_reaches_original_1934_reader(self):
        raw=self.read(current.AUTHORITY);retired=current.inverse_authority(raw)
        self.assertEqual(retired,self.retained(RETIRED,current.AUTHORITY))
        old=current.previous.inverse_authority(retired)
        self.assertEqual(old,self.retained(BASE,current.AUTHORITY))
        self.assertEqual(current.compose_authority(retired),raw)
        self.assertEqual(current.compose_authority(raw),raw)
        self.assertEqual(tuple(len(json.loads(r)['paths']) for r in (raw,retired,old)),(1878,1876,1934))
        with self.assertRaises(ValueError):current.previous.inverse_authority(raw)

    def test_cold_inverse_matches_authority_minus_contract(self):
        raw=self.read(current.COLD_FILES);retired=current.inverse_cold(raw)
        self.assertEqual(retired,self.retained(RETIRED,current.COLD_FILES))
        self.assertEqual(current.previous.inverse_cold(retired),self.retained(BASE,current.COLD_FILES))
        self.assertEqual(current.compose_cold(retired),raw)
        self.assertEqual(current.compose_cold(raw),raw)
        self.assertEqual(set(json.loads(raw)['files']),
            set(json.loads(self.read(current.AUTHORITY))['paths'])-{current.CONTRACT})
        self.assertEqual(len(json.loads(raw)['files']),1877)
        with self.assertRaises(ValueError):current.previous.inverse_cold(raw)

    def test_missing_readded_unknown_reordered_duplicate_noncanonical_domains_refuse(self):
        for path,key,inverse in ((current.AUTHORITY,'paths',current.inverse_authority),
                                 (current.COLD_FILES,'files',current.inverse_cold)):
            value=json.loads(self.read(path));names=value[key]
            variants=(names[:-1],sorted([*names,current.RETIRED[0]]),
                      sorted([*names,'examples/hia_bootstrap/unknown.hepta']),
                      list(reversed(names)),[*names,names[-1]])
            for selected in variants:
                with self.subTest(path=path,count=len(selected)),self.assertRaises(ValueError):
                    inverse(current.canonical(dict(value,**{key:selected})))
            with self.assertRaises(ValueError):inverse(self.read(path)+b'\n')

    def test_ordered_complete_stage_inverses_preserve_old_helpers(self):
        raw=self.read(current.STAGE_TABLE);tables=current.stage_tables()
        old=current.inverse_stage_table(raw,self.read(current.previous.DOCUMENT))
        self.assertEqual(old,self.retained(BASE,current.STAGE_TABLE))
        self.assertEqual(tables['retired_36'],self.retained(RETIRED,current.STAGE_TABLE))
        self.assertEqual(current.compose_stage_table(old),raw)
        self.assertEqual(current.compose_stage_table(raw),raw)
        self.assertEqual(current.proof.source_table_predecessor(tables['proof_37']),old)
        self.assertEqual(current.register.table_predecessor(tables['register_37'],ROOT),old)
        with self.assertRaises(ValueError):current.proof.source_table_predecessor(raw)
        with self.assertRaises(ValueError):current.register.table_predecessor(raw,ROOT)
        with self.assertRaises(ValueError):
            current.previous.inverse_stage_table(raw,self.read(current.previous.DOCUMENT))

    def test_missing_duplicate_alias_and_unregistered_stage_rows_refuse(self):
        raw=self.read(current.STAGE_TABLE)
        proof=current.proof.CONSTANTS['resource_row'].encode()
        register=b'compile\t3\tapplications\tregister_relay.hepta\tcore_cli/register_relay.hepta\n'
        variants=(raw.replace(proof,b'',1),raw.replace(register,b'',1),raw+proof,
                  raw.replace(b'nominal-1\tunit-3.hepta\tcore_cli/register_relay.hepta',
                              b'nominal-1\tunit-4.hepta\tcore_cli/register_relay.hepta',1),
                  raw+b'resource\t18\tdocs/unknown.json\n')
        for changed in variants:
            self.assertNotEqual(changed,raw)
            with self.assertRaises(ValueError):current.inverse_stage_table(changed)

    def test_actual_release_dependency_closure_and_complete_catalog_replay(self):
        result=current.checked_release_sources(ROOT)
        self.assertEqual((result['stages'],result['publications'],result['required_sources']),(36,152,973))
        self.assertEqual(result['native_source_count'],1878)
        self.assertFalse(result['whole_native_delivery_qualified'])
        self.assertNotIn('worker_compat',result['registered_dags'])

    def test_all_1878_sources_are_physical_and_58_retired_sources_absent(self):
        actual=current.current_physical_sources(ROOT)
        self.assertEqual(set(actual),set(json.loads(self.read(current.AUTHORITY))['paths']))
        self.assertEqual(len(actual),1878)
        for name,row in actual.items():
            self.assertEqual(current.pin(self.read(name)),(row['bytes'],row['sha256']))
        for name in current.RETIRED:
            self.assertFalse((ROOT/name).exists())
            self.assertFalse((ROOT/name).is_symlink())
        self.assertEqual({name:(actual[name]['bytes'],actual[name]['sha256'])
                          for name in current.ADDITIONS},current.ADDITION_PINS)

    def test_complete_original_author_checks_and_seven_stage_import_limits_remain(self):
        with current.custody(ROOT) as rows:current._checked_authors(rows)
        graph=current.graph(ROOT)
        self.assertEqual(len(graph.stages),7)
        self.assertLessEqual(max(len(stage.bindings) for stage in graph.stages),64)

    def test_foreign_tree_and_modified_relation_refuse_and_scopes_stay_pending(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):current.current_physical_sources(Path(directory))
        with self.assertRaises(ValueError):current.checked_document(self.read(current.DOCUMENT)+b'\n')
        self.assertFalse(any(current.checked_document()['qualification'].values()))

if __name__=='__main__':unittest.main()
