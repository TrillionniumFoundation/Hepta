"""Cross-check the retained projections. Run original gates for fresh qualification."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
root = here.parents[1]

def require(ok, text):
    if not ok:
        raise ValueError(text)

def read(name):
    return json.loads((here / name).read_bytes())

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def check_chain(rev, target):
    chain = here / ('hia-m3-chain-'+rev+'.json')
    m = read(chain)
    runpy.run_path(str(root/'docs/evidence/hia-native-f94386a/check.py'))['check_chain'](chain, target)
    a = read('hia-m3-agent-'+rev+'.json')
    require(a['head']==target and a['status']=='M3_TO_PRIVATE_AGENT_PASS' and
            a['chain_sha256']==m['private_chain_sha256'] and not a['active_service_changed'] and
            not a['worker_objects_executed'] and a['connections']==0, 'agent scope or chain')
    require(a['m3_manifest_sha256']==m['steps'][4]['manifest_sha256'] and
            a['release_controls']==dict(positive=4, negative=19, status='PASS'), 'installed selection')
    for worker in m['steps'][-3:]:
        c = worker['compiler']
        require(c['object_sha256']==a['worker_object_sha256'] and
                c['source_sha256']==a['compiler_source_sha256'] and
                not c['full_compiler_execution_claimed'], 'worker object')
    require(a['flat_sha256']==read('cold-'+rev+'.json')['base'][-1]['sha256'], 'cross-host B3')

def main():
    runpy.run_path(str(here/'check_extensions.py'), run_name='__main__')
    cores = {}
    for rev in ('main','d458514','1d4bfca'):
        inventory = read('inventory-'+rev+'.json')
        cold = read('cold-'+rev+'.json')
        require(inventory['head']==cold['head'] and inventory['tree']==cold['tree'], 'tree')
        require(not inventory['support_mismatches'] and inventory['support_pins']==(2191 if rev=='main' else 2197)
                and inventory['author_pins']==220, 'source contract')
        require(set(inventory['author_mismatches'])==({'hepta/hia_agent_contract.py',
                'hepta/hia_native_helpers.py'} if rev=='main' else set()), 'author contract')
        require(cold['status']=='COLD_SELFHOST_REPLAY_PASS' and cold['outer_checks']==11 and
                cold['inner_checks']==5157 and cold['limit_seconds']==180 and
                0<cold['wall_elapsed_ns']<180000000000, 'cold checks')
        a,b,c = [v['sha256'] for v in cold['base']]
        x,y,z = [v['sha256'] for v in cold['modified']]
        require(a==b==c and x!=y==z and c!=z, 'fixed point')
        cores[rev] = cold['head']
    first, second = cores['d458514'], cores['1d4bfca']
    check_chain('d458514',first)
    check_chain('1d4bfca',second)
    retry = read('cold-c53a47f.json')
    earlier = read('cold-1d4bfca.json')
    require(retry['head']=='c53a47f1727609d48b5a8464fc41dfc03d2b9bc7' and
            retry['status']=='COLD_SELFHOST_REPLAY_PASS' and retry['outer_checks']==11 and
            retry['inner_checks']==5157 and retry['limit_seconds']==180 and
            0<retry['wall_elapsed_ns']<180000000000 and
            all(earlier[k]==retry[k] for k in ('base','modified')), 'local cold retry')
    check_chain('c53a47f',retry['head'])
    timings=read('hia-m3-worker-timings-c53a47f.json')
    require(len(timings['tools'])==73 and len(timings['runs'])==3,'timing scope')
    for row,rev in zip(timings['runs'],['d458514','1d4bfca','c53a47f']):
        cname='hia-m3-chain-'+rev+'.json'
        aname='hia-m3-agent-'+rev+'.json'
        chain=read(cname)
        elapsed=row['started_to_exit_observed_ns']
        require(row['chain_projection_sha256']==digest(here/cname) and
                row['agent_report_sha256']==digest(here/aname) and row['head']==chain['head'] and
                row['worker_report_sha256']==chain['steps'][-1]['sha256'] and
                len(elapsed)==73 and all(0<v<45_000_000_000 for v in elapsed) and
                max(elapsed)==elapsed[37] and row['cold_wall_elapsed_ns']==chain['steps'][0]['wall_elapsed_ns'],
                'paired timings '+rev)
    local='hia-m3-chain-local-c53a47f.json'
    runpy.run_path(str(root/'docs/evidence/hia-native-f94386a/check.py'))['check_chain'](
        here/local,retry['head'])
    local_chain=read(local)
    owners=read('hia-m3-owners-local-c53a47f.json')
    require(local_chain['steps'][0]['sha256']==retry['private_report_sha256'] and
            owners['chain_sha256']==local_chain['private_chain_sha256'] and
            owners['head']==retry['head'],'local chain')
    for stage,i in zip(local_chain['steps'][-3:],(34,35,37)):
        calls=owners['stages'][stage['step']]
        require(len(calls)==stage['worker_calls'] and all(0<r['elapsed_ns']<45_000_000_000
                for r in calls) and max(calls,key=lambda r:r['elapsed_ns'])==calls[i] and
                calls[i]['name']=='hia_verify' and
                stage['compiler']['object_sha256']==chain['steps'][-1]['compiler']['object_sha256'],
                'local worker '+stage['step'])
    authors = read('authoring-d458514.json')
    require(authors['head']==first and authors['results']==dict(assembly_accepted=439,
            assembly_round_trip=439,json_accepted=56) and authors['exceptions']=={}, 'syntax')
    combine = runpy.run_path(str(here/'compare_profiles.py'))['combine']
    flat = read('flat-1d4bfca.json')
    extra = read('nonflat-1d4bfca.json')
    coverage = read('joined-1d4bfca.json')
    require(combine(flat,extra)==coverage and coverage['head']==second and
            coverage['same_machine_bytes']==413 and len(coverage['both_refused'])==26
            and coverage['unresolved']==[] and coverage['assembly_inputs']==439, 'native corpus')
    require(flat['files']==authors['files'] and
            all(flat[k+'_bytes']==authors['accepted_assembly_bytes'][k] for k in ('v1','v2')),
            'syntax totals')
    alternate = read('alternate-1d4bfca.json')
    buffers = read('buffer-1d4bfca.json')
    require(alternate['head']==buffers['head']==second and
            coverage['both_refused']==[r['path'] for r in alternate['rows']], 'refusal set')
    dev = {r['path'] for r in alternate['rows'] if r['development']['exit']==0}
    host = {r['path'] for r in alternate['rows'] if r['hosted']['status']=='emitted'}
    residual = {r['path']:r for r in alternate['rows'] if r['hosted']['status']=='refused'}
    require(len(dev)==7 and len(host)==18 and dev<=host and len(residual)==8 and
            alternate['counts']==dict(development_emitted=7,development_refused=19,
                hosted_emitted=18,hosted_refused=8,neither_emitted=8), 'alternative routes')
    require(set(residual)=={r['path'] for r in buffers['rows']} and
            [r['original_control_count'] for r in buffers['rows']]==[16,16,16,16,1068,29,8,22],
            'buffer cases')
    for row in buffers['rows']:
        require(row['core_sha256']==residual[row['path']]['core_sha256'] and
                row['foreign_buffer_exports'] and all(len(row[k])==64 for k in
                ['object_sha256','shared_sha256']), 'buffer identities')
    ex=root/'examples/hia_block_arguments'
    profiles=read(ex/'evidence.json')
    require(profiles['head']==second and profiles['plan_sha256']==digest(ex/'plans.json') and
            all(pin==digest(ex/key) for key,pin in profiles['drivers'].items()), 'explicit plan input')
    original={x['path']:x['core_sha256'] for x in alternate['rows'] if x['development']['exit']}
    require({x['path']:x['original'] for x in profiles['rows']}==original and
            len(profiles['rows'])==19 and not dev.intersection(original), 'adapted programs')
    objects=[p for r in profiles['rows'] for p in r['outputs']]
    counts={'explicit v6 to v8':32896,'explicit scalar exports':341,
            'borrowed entry':902,'block plan':18}
    require(len(objects)==24 and all(o['cases']>0 and o['profile'] in counts for o in objects)
            and all(sum(o['cases'] for o in objects if o['profile']==k)==n for k,n in counts.items()),
            'execution controls')
    blocks=[r['block_plan'] for r in profiles['rows'] if 'block_plan' in r]
    require([x['before'] for x in blocks]==[18,18,17] and all(x['after']==16 and
            x['rejected']==['offset','body','scope','incoming'] for x in blocks)
            and [x['unsat'] for x in blocks]==[['flag','state'],['flag','state'],[]], 'block plan')
    author=root/'examples/hia_renderer_author'
    renderer=read(author/'evidence.json')
    require(renderer['head']==retry['head'] and renderer['shared_helper_count']==39 and
            renderer['cold_report_sha256']==retry['private_report_sha256'] and
            renderer['rounds']['first']==renderer['rounds']['replay'] and
            len(renderer['native_round_trips'])==4 and not renderer['default_changed'] and
            not renderer['native_author_part_of_cold_contract'] and
            all(v['sha256']==digest(author/k) for k,v in renderer['author_inputs'].items()),
            'native renderer')
    component=root/'examples/hia_function_author'
    native=read(component/'evidence.json')
    leaf=native['leaf']
    require(native['head']==retry['head'] and native['cold_report_sha256']==retry['private_report_sha256']
            and not native['default_changed'] and not native['native_author_part_of_cold_contract']
            and all(v['sha256']==digest(component/k) for k,v in native['inputs'].items()) and
            len(native['paired_products'])==17 and native['replay_compiler']=='first/keyword.elf' and
            len(native['refused_exit_2_empty_stdout'])==8 and leaf['v1_header_refused'] and
            leaf['obligations']==['sat']+['unsat']*4 and leaf['native_u8_matches']==256,'function author')
    lex=root/'examples/hia_keyword_author'
    table=read(lex/'evidence.json')
    require(table['head']==retry['head'] and table['cold_report_sha256']==retry['private_report_sha256']
            and len(table['refused_exit_2_empty_stdout'])==10 and len(table['layouts'])==4
            and table['keyword_compiler']==native['paired_products']['keyword.elf']
            and table['initializer_image']['bytes']==68165 and not table['default_changed']
            and not table['native_author_part_of_cold_contract'] and
            all(v['sha256']==digest(lex/k) for k,v in table['inputs'].items()),'native keyword table')
    kit=root/'examples/hia_author_kit'
    package=read(kit/'evidence.json')
    ctrl=package['controls']
    require(package['head']==retry['head'] and package['cold_report_sha256']==retry['private_report_sha256']
            and package['copied_inputs_full_regeneration'] and package['copied_kit_repack_and_build']
            and not package['default_release_changed'] and not package['native_authors_part_of_cold_contract']
            and package['observer']['sha256']==digest(kit/'observe.py') and package['kit_files_except_sums']==33
            and len(package['direct_B3_comparisons'])==17 and len(package['bootstrap_donors'])==8
            and len(ctrl['framer_exit_2'])==8 and ctrl['image_mismatch_exit']==19
            and ctrl['other_roles_exit']==16 and ctrl['all_empty_stdout'], 'author kit regeneration')
    pins=(kit/'input.sha256').read_text().splitlines()
    require(len(pins)==25,'kit pins')
    for row in pins:
        pin,path=row.split('  ')
        f=root/'examples'/path
        if path.startswith('source/'):
            f=(kit if path=='source/framer.hepta' else root/'examples/hia_bootstrap')/f.name
        elif path.startswith('kit/'):
            f=kit/f.name
        require(pin==digest(f),'kit input '+path)
    profiles=root/'examples/hia_profile_author'
    spec=read(profiles/'evidence.json')
    require(spec['head']==package['head'] and spec['cold_report_sha256']==package['cold_report_sha256']
            and all(digest(profiles/k)==v['sha256'] for k,v in spec['inputs'].items())
            and len(spec['profiles'])==8 and sum(v['source']['bytes'] for v in spec['profiles'].values())==708260
            and sum(v['flat']['bytes'] for v in spec['profiles'].values())==950236
            and all(digest(root/'examples/hia_bootstrap'/(k+'.hepta'))==v['source']['sha256']
                for k,v in spec['profiles'].items()) and len(spec['refused_exit_2_empty_stdout'])==9
            and len(spec['filters'])==4 and all(f['echo_matches']==65794 for f in spec['filters'].values())
            and set(spec['borrowed'])=={'write','cfg'} and all(r['linked']['bytes']==4352
                and r['wrong_schema_refused'] and r['wrong_packet_refused'] and r['wrong_object_refused']
                for r in spec['borrowed'].values()) and not spec['borrowed_elf_executed']
            and not spec['default_release_changed'],'native profile author')
    command=root/'examples/hia_assembler'
    trace=read(command/'trace.json')
    build=trace['rebuild']
    products={name:key for key,name in (line.split('  ') for line in
              (command/'standalone-products.sha256').read_text().splitlines())}
    require(len(products)==11 and products['hia-as-native']==trace['executable']['sha256'] and
            build['identical_to_traced_image'] and build['stages_equal']==3
            and build['builder']['sha256']==digest(command/'standalone.sh')
            and build['inputs']['sha256']==digest(command/'standalone.sha256')
            and build['products_sha256']==digest(command/'standalone-products.sha256')
            and build['seed']==package['kit']['compiler'] and set(trace['cases'])=={'core','frame','adjust.o'},
            'single program rebuild')
    for name,event in trace['cases'].items():
        require(event['one_pid'] and event['exit_code']==event['stderr_bytes']==event['unparsed_lines']==0
            and event['stdin_stdout_only'] and event['syscalls']==dict(execve=1,exit=1,mmap=1,read=2,write=1)
            and event['input']['sha256']==digest(root/trace['inputs'][name])
            and event['output']['sha256']==products[name],'direct Linux trace '+name)
    comparison=read(command/'pipeline-corpus.json')
    require(comparison['head']=='ea8a43a32dd2efe44be18a7e7822403a7045f0a4'
            and comparison['driver']==digest(command/'corpus.py') and comparison['command']==digest(command/'hia-as')
            and comparison['skipped_json']==56 and comparison['programs']==445
            and len(comparison['differences'])==28 and not comparison['executed_outputs']
            and sum(v['identical'] for v in comparison['counts'].values())==417 and
            all(r['outcome']=='both_refuse' for r in comparison['differences']),'paired command corpus')
    single=read(command/'standalone-corpus.json')
    current=read('inventory-a4fa30d.json')
    extension=read(command/'extension.json')
    require(single['driver']==digest(command/'compare.py') and single['command']==products['hia-as-native']
            and single['head']==comparison['head']==extension['parent_trial']
            and single['programs']==extension['unchanged_assembly']==445 and
            single['counts']==dict(identical=417,all_refused=28,json_separate=56) and
            {r['path']:r['source'] for r in single['differences']}==
            {r['path']:r['source'] for r in comparison['differences']} and not single['outputs_executed'],
            'single native assembler against paired filter')
    require(current['head']==extension['head']=='a4fa30da68a84adeef24993d37732f6de91d10c2'
            and current['tracked_paths']==6525 and current['tracked_bytes']==214419631 and
            current['hia_paths']==current['hia_dialects']['Core JSON']+extension['identical']+extension['all_refused']
            and current['author_pins']==220 and current['support_pins']==2197
            and not current['author_mismatches'] and not current['support_mismatches']
            and extension['driver']==digest(command/'extend.py') and len(extension['added'])==6
            and all(digest(root/r['path'])==r['source'] for r in extension['added']) and
            [r['path'] for r in extension['added'] if r['output']['code']]==['examples/hia_profile_author/slot.hepta']
            and extension['identical']==422 and extension['all_refused']==29 and
            not extension['generated_outputs_executed'],'six additional inputs')
    edit=read(command/'change.json')
    after=read(command/'proof.json')
    require(edit['after']==after and edit['driver']==digest(command/'change.py')
            and edit['control']=='rejected' and edit['control_result']=='sat'
            and after['source']==digest(command/'adjust.hepta') and after['object_sha256']==products['adjust.o']
            and {r['source'] for r in comparison['differences'] if 'hia_optimized_leaf' in r['path']}==set(edit['inputs'])
            and not edit['unmodified_sources_admitted'] and edit['unchanged_public_abi'],
            'checked export edit')
    for evidence in [after,edit['before']]:
        require(evidence['captured']=='sealed-memfd-exec' and evidence['driver']==digest(command/'prove.py')
                and evidence['assembler']==products['hia-as-native'] and not evidence['adoption_authorized']
                and not evidence['generated_program_executed'] and
                [r['result'] for r in evidence['obligations']]==['sat']+4*['unsat'] and
                all(r['expected']==r['result'] for r in evidence['obligations']),'fresh ELF proof scope')
    x64=root/'examples/hia_machine_author'
    encoder=read(x64/'evidence.json')
    matrix=encoder['matrix']
    require(encoder['standalone_assembler']==trace['executable'] and encoder['B3']==trace['cases']['core']['output']
            and encoder['head']==package['head'] and encoder['cold_report_sha256']==package['cold_report_sha256']
            and all(digest(x64/k)==v['sha256'] for k,v in encoder['inputs'].items())
            and digest(root/'examples/hia_bootstrap/machine_encoding.hepta')==
                encoder['products']['machine_encoding.hepta']['sha256']
            and matrix['all_reference_observations_matched'] and matrix['reference_encoding_methods_disabled']
            and matrix['valid']==147 and matrix['refused']==12 and matrix['cases']==159
            and len(matrix['calls_by_name'])==37 and sum(matrix['calls_by_name'].values())==matrix['calls_per_route']==194
            and not encoder['default_release_changed'],'ordinary encoding author')
    tc=read(command/'tool-check.json')
    success=tc['positive']
    require(all(digest(command/k)==v for k,v in tc['sources'].items()) and
            success['status']=='verified' and success['core_queries']==[edit['proof']] and
            success['proofs']==dict(original=edit['before'],candidate=after) and
            success['object_byte_delta']==-24 and success['shared_byte_delta']==0
            and len(tc['controls'])==13 and all(r['status']=='rejected' for r in tc['controls'].values())
            and tc['controls']['syntax']['line']==7 and tc['controls']['ssa']['line']==9 and
            all(all(r[k] is False for k in ('adoption_authorized','mcp_registered','net_benefit_proved',
                'generated_program_executed')) for r in [success,*tc['controls'].values()]),'Agent edit tool')
    faster=root/'examples/hia_machine_word_candidate'
    word=read(faster/'evidence.json')
    require(word['head']==package['head'] and word['cold_report_sha256']==package['cold_report_sha256'] and
            all(digest(faster/k)==v['sha256'] for k,v in word['inputs'].items())
            and not word['production_activated'] and not word['cross_language_claim']
            and word['v8_unchanged_in_v9_control'] and word['raw_abi']['accepted']==9655
            and word['raw_abi']['refused']==134 and word['repetitions_in_HIA']==2048 and
            word['variants']['control']['flat']==encoder['products']['machine_encoding.flat'] and
            word['variants']['inline']['flat']['bytes']==34407 and word['proof']['distinct_buffers'],
            'word encoder scope')
    for variant in ('inline','word'):
        helpers=word['proof']['helpers'][variant]
        require(set(helpers)=={'f8','f10','f11','f12','f13'} and
                all(r['obligations']==dict(domain='sat',bounds_or_shift_violation='unsat',
                    return_or_buffer_difference='unsat') for r in helpers.values()),'word semantics')
    for label,n in [('per_command',37),('public_calls',194)]:
        m=word['measurements'][label]
        require(m['packet_count']==n and m['encodings_per_sample']==n*2048 and len(m['samples'])==18,
                'word timing design')
        for clock in ('wall_ns','cpu_ns'):
            center={k:median(r[clock] for r in m['samples'] if r['variant']==k)
                    for k in ('control','inline','word')}
            for key,elapsed in center.items():
                require(m['median'][clock][key]==dict(per_encoding=round(elapsed/(2048*n),3),
                        control_over_variant=round(center['control']/elapsed,3)), 'timing '+label)
    mixed=root/'examples/hia_machine_mixed'
    raw=read(mixed/'mixed.json')
    original=read(mixed/'review.json')
    measures=raw['summary']
    require(original['head']==package['head'] and original['status']=='PASS'
            and original['cold_report_sha256']==raw['cold_report_sha256']==package['cold_report_sha256']
            and original['worker_calls']==264 and original['owned_execution_children']==27
            and original['script_sha256']==digest(mixed/'review.py') and raw['script_sha256']==digest(mixed/'observe.py')
            and not original['system_default_changed'] and not original['v9_release_qualified']
            and not raw['measured_end_to_end_v9_build'] and raw['development_render_only']
            and len(raw['cases'])==7 and measures['default_packets']==0 and measures['distinct_commands']==28
            and sum(measures['checked_counts'].values())==measures['checked_packets']==423310
            and len(raw['v9_checked_refusals'])==3 and all(not r['object_published']
                for r in raw['v9_checked_refusals'].values()),'mixed build timing scope')
    final_cold=read('cold-30bb6d5.json')
    require(final_cold['head']=='30bb6d51984163766fe60c6ddc5995e78367e529' and
            final_cold['status']=='COLD_SELFHOST_REPLAY_PASS' and final_cold['source_inputs']==2198
            and final_cold['outer_checks']==11 and final_cold['inner_checks']==5157
            and final_cold['wall_elapsed_ns']<=final_cold['limit_seconds']*10**9
            and final_cold['limit_seconds']==180 and final_cold['base']==retry['base']
            and final_cold['modified']==retry['modified'],'new source index cold qualification')
    latest=read('cold-12e3f4f.json')
    require(latest['head']=='12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992' and
            latest['tree']=='8c170f382396d5a1554ec7036ef238e06c2c7716' and
            latest['wall_elapsed_ns']<=latest['limit_seconds']*10**9 and
            all(latest[k]==final_cold[k] for k in ('status','outer_checks','inner_checks','base','modified',
                                                    'seed_sha256','limit_seconds','source_inputs')),
            'multi-input checker cold replay')
    leaf_cold=read('cold-269f06c.json')
    pair=read('attempts-269f06c.json')
    a,b=pair['attempt'],pair['retry']
    require(leaf_cold['head']=='269f06c1a0bd8696c2e185d2f86da27bd615cfd4' and
            leaf_cold['tree']=='c708a13e1f15c3b861d71cd12cfa8aa77619f232' and
            pair['inputs']==leaf_cold['source_inputs'] and a['limit']==b['limit']==180 and
            a['owner']=='QUALIFICATION_TIMEOUT' and a['returncode']==-9 and a['timed_out'] and
            a['status']=='FAIL' and a['passed_checks']==6 and a['completed']==32 and
            b['sha256']==leaf_cold['private_report_sha256'] and b['status']==leaf_cold['status'] and
            b['elapsed_ns']==leaf_cold['wall_elapsed_ns']<=180000000000<a['elapsed_ns'] and
            b['completed']==len(b['phase_wall_ns'])==38 and b['passed_checks']==11 and
            a['phase_wall_ns'].keys()==b['phase_wall_ns'].keys() and
            sum(v is None for v in a['phase_wall_ns'].values())==6 and not b['timed_out'] and
            all(leaf_cold[k]==latest[k] for k in ('status','outer_checks','inner_checks','base','modified',
                                                   'seed_sha256','limit_seconds','source_inputs')),
            'cold attempt and retry within the original contract')
    strict=root/'examples/hia_leaf_cost'
    refusal=read(strict/'evidence.json')
    require(refusal['head']==retry['head'] and refusal['cold']==retry['private_report_sha256'] and
            refusal['driver']==digest(strict/'observe.py') and
            refusal['planner']==digest(root/'examples/hia_optimized_leaf/propose.py') and
            len(refusal['rows'])==2 and len({a for r in refusal['rows'] for a in r['artifacts']})==4,
            'register preferences')
    for r in refusal['rows']:
        require(r['decision']=='E_HIA_COST_INCOMPLETE' and r['replay_equal'] and r['planned_cases']==256
            and r['probes_per_side']==1024 and all(v is None for v in r['external_costs'].values())
            and r['bytes']==['13168','13168'] and r['outcome']=='unchanged' and
            r['status_before']==r['status_after']==dict(generation='0',epoch='0'),'strict cost')
    formal = read('lean-d458514.json')
    require(formal['source']['head']==first and len(formal['formal_inventory']['models'])==9
            and formal['formal_inventory']['theorem_count']==126, 'Lean models')
    release = read('encoder-d458514.json')
    calls = read('encoder-callers-d458514.json')
    require(release['source_checkout']['head']==calls['source_checkout']==first and
            release['source_stable'] and calls['source_stable'] and
            release['encoding_manifest_sha256']==calls['manifest_sha256'], 'encoder')
    require(release['query_replay']['script_sha256']==digest(here/'replay_encoder_queries.py') and
            release['query_replay']['counts']==dict(core=9,machine=45,execution=405), 'queries')
    require([s['encoder'] for s in release['stages']]==['reference','pinned HIA','reference'] and
            release['same_native_images_after_selection_and_rollback'] and
            all(s['cases']['inline']['inputs']==256 for s in release['stages']), 'release stages')
    rebuild = root/'examples/hia_native_rebuild'
    p = read(rebuild/'evidence.json')
    require(p['revision']==second and digest(rebuild/'run.py')==p['script']['sha256'] and
            p['cold_report']['sha256']==read('cold-1d4bfca.json')['private_report_sha256'], 'native rebuild')
    require(p['B3']==p['B4'] and len(p['rounds'])==2 and
            all(r['direct_matches']==16 and r['selfhost']==p['B3'] and
                r['encoder']['sha256']==calls['native_image_sha256'] for r in p['rounds']), 'images')
    proposal = read('leaf-proposal-1d4bfca-summary.json')
    require(proposal['compiler_revision']==second and all(digest(root/path)==pin for path,pin in
            proposal['inputs'].items()), 'proposal source')
    wide = read('wide-1d4bfca.json')
    trial = root/'experiments/hia_wide_direct'
    require(wide['head']==second and wide['native_driver']==digest(trial/'native.sh') and
            wide['reference']==digest(trial/'direct.json') and wide['native_inventory']==digest(trial/'native.list')
            and wide['seed']==p['direct_reference']['selfhost.exec']['sha256'] and
            wide['roles']==64 and wide['unique_sources']==wide['sums']['text_equal']==wide['linked_reference_matches']==62
            and len(wide['metered'])==3, 'wide developer compiler')
    failures = read('local-timeouts.json')
    require(len(failures)==7 and failures[0]['manifest_sha256']==failures[1]['manifest_sha256']
            and [x['timeout_seconds'] for x in failures]==[45,45,45,180,180,45,45] and
            all(x['cleanup_complete'] and x['status']=='QUALIFICATION_TIMEOUT' for x in failures),
            'local timing scope')
    current = read('cold-1d4bfca.json')
    require([(r['head'],r['stage'],r['worker_index']) for r in failures[5:]]==
            [(second,'core-worker',35),(second,'json-worker',37)], 'local worker timeouts')
    for failure in failures[3:5]:
        require(failure['partial_original_images']==[r['sha256'] for r in current['base']+current['modified']]
                and not failure['qualification_passed'], 'partial images')
    probe = root/'examples/hia_worker_cost'
    costs = read(probe/'evidence.json')
    runpy.run_path(str(here/'context/check.py'))['check']()
    bench = costs['measurements']
    require(bench['description']['description_script_sha256']==digest(probe/'description.py')
            and bench['read-snapshots']['candidate_sha256']==digest(root/'hepta/hia_program_selfhost.py'),
            'cost probe inputs')
    for model in bench.values():
        require(model['head']==second and model['harness_sha256']==digest(probe/'read_snapshots.py')
                and model['cold_report_sha256']==p['cold_report']['sha256']
                and model['b3_sha256']==p['B3']['sha256'], 'cost probe compiler')
        times = model['timings']
        for route, rows in times['wall_process_ns'].items():
            for index, key in enumerate(('median_wall_ms','median_process_ms')):
                require(round(median(r[index] for r in rows)/1e6,3)==times[key][route], 'median')
    rt = read('runtime-48532f5-verified.json')
    require(rt['runtime']=='48532f57f92e9ea1b30174df2f2efdd168a1ee92' and rt['hepta']==first and
            rt['source_pair']['hepta_source_sha']==first and rt['source_pair']['tool_count']==12 and
            rt['clean_before_after'] and not rt['release_build_attestation'] and
            sum(rt['tests'].values())==rt['passed']==545, 'runtime gates')
    binding = read('runtime-48532f5-binding.json')
    ledger, choice = binding['ledger'],binding['selection']
    require(binding['hepta']==first and binding['runtime']==rt['runtime'] and
            ledger['journal_checks']['passed']==18 and ledger['helper_checks']['passed']==9 and
            ledger['fixture_only'] and not ledger['production_activated'] and
            choice['historical_test_catalog_sha256']!=choice['current_catalog_sha256'] and
            not choice['current_ab_qualification'], 'runtime selection scope')
    hist=read('runtime-33c3a026-hiaset.json')
    src,controls=hist['public_make_source'],hist['source_controls']
    require(hist['catalog']==dict(sha256=choice['historical_test_catalog_sha256'],tools=11)
            and hist['commit']=='33c3a026adbe7e2c163dce1897e73e898da5aade'
            and not hist['activated'] and not src['qualified_full_cold']
            and src['status']=='HIATBOK1' and src['source_files']==1888 and src['products']==51
            and src['stage_count']==len(src['stages'])==7 and src['nodes']==sum(
                r['nodes'] for r in src['stages'])==5394 and
            {k for k,v in controls.items() if v['success']}=={
                'test_hia_native_collection_readback','test_hia_worker_release_subject'},
            'historical release source only')
    old=read('runtime-33c3a026-cold.json')
    gen=old['generation']
    require(old['hepta']==hist['commit'] and old['tree']==hist['tree'] and old['catalog']==hist['catalog']
            and old['source']==src['receipt'] and old['public_manifest']==src['source_manifest']
            and old['status']=='NATIVE_COLD_SELFHOST_REPLAY_PASS' and not old['trace_qualified']
            and len(old['checks'])==14 and all(old['checks'].values()) and old['families']==19
            and old['phase_count']==old['phase_pairs']==60 and old['nodes']==479890 and old['post_tools']==9
            and gen['B1']==gen['B2']==gen['B3'] and gen['M1']!=gen['M2']==gen['M3']!=gen['B3'],
            'historical cold selfhost')
    shipment=read('runtime-33c3a026-release.json')
    receipt,profile=shipment['receipt'],shipment['profile']
    delta=shipment['archived_member_comparison']
    require(shipment['hepta']==old['hepta'] and not shipment['production_activated'] and
            shipment['release']['code']==0 and receipt['source_attested'] and receipt['published'] and
            receipt['volumes']==2 and receipt['files']==shipment['members_verified']==373 and
            set(shipment['actions'])=={'install','verify'} and delta['changed']==8 and
            not delta['old_only'] and not delta['new_only'] and
            receipt['bytes']-shipment['archived_fixture']['collection']['bytes']==372 and
            all(profile[k]==old[k] for k in ('catalog','source','cold','post')) and
            profile['compiler']['sha256']==gen['B3']['sha256'],'historical installed collection')
    census=read('runtime-d458514-branch-matrix.json')
    actual=read('runtime-d458514-native-ledger.json')
    groups=census['current_catalog_or_subject_groups']
    match=groups[census['current_catalog_git_blob']]
    require(census['current_commit']==actual['hepta']==first and census['heads']==1641
            and census['unique_commits']==1638 and match['heads']==match['presence']['ledger']==80
            and match['tools']==len(census['current_tools'])==12
            and match['sha256']==actual['catalog']['sha256']==choice['current_catalog_sha256']
            and match['full_markers_count']==0 and all(match['presence'][k]==0 for k in
                ('release','release_install','worker_install','worker_subject'))
            and sum(g['full_markers_count'] for g in groups.values())==19,'source branch census')
    require(actual['archived_catalog']==hist['catalog']['sha256'] and
            actual['journal_expected']==actual['journal_tests']==18 and
            actual['archived_helper_expected']==actual['archived_helper_tests']==9 and
            actual['matching_cold_source_admitted'] and actual['journal_synthetic_subject_only']
            and not actual['worker_business_executed'] and not actual['production_activated'],
            'source-built ledger coverage')
    schemas=read('runtime-d458514-controllers.json')
    bridge26=read('runtime-d458514-controller-v26.json')
    wheel=read('runtime-d458514-worker-wheel.json')
    run42=read('runtime-d458514-wheel-42.json')
    require(schemas['hepta']==bridge26['source']==wheel['source']==run42['source']==first and
            schemas['tree']==bridge26['tree']==wheel['tree']==run42['tree'] and
            schemas['catalog']['sha256']==actual['catalog']['sha256'] and
            schemas['controllers']==3 and schemas['controller_calls']==282 and schemas['adapter_calls']==270
            and schemas['controls_passed'] and schemas['products_equal'] and not schemas['installed']
            and schemas['additional_non_schema']['native_calls']==681 and
            schemas['additional_non_schema']['tests']==26 and bridge26['private_tmpfs'] and
            bridge26['controller']['controller_roles']==19 and bridge26['controller']['exec_count']==87 and
            bridge26['controller']['published_on_refusal']==0 and not bridge26['controller']['production_activated']
            and bridge26['entry_qualification']['passed']==66 and bridge26['prior_refusal']['exit_code']==65,
            'current schema and job entry')
    require(wheel['wheel']==run42['wheel'] and wheel['sealed_children']==119 and wheel['bounds']==191
            and run42['helper_sha256_bound_on_every_request'] and run42['helpers']==12 and
            run42['tools']==len(run42['counts'])==12 and run42['requests']==sum(run42['counts'].values())==42
            and run42['current']==dict(epoch='2',generation='0') and run42['baseline_restored'] and
            run42['outcome']=='improved' and run42['stale_adoption']=='E_HIA_GENERATION_STALE'
            and not run42['production_activated'],'fresh wheel and twelve-helper lifecycle')
    installed=read('runtime-33c3a026-worker-subject.json')
    boundary=read('runtime-d458514-subject-boundary.json')
    off=boundary['controls']['fresh-offline']
    require(installed['hepta']==boundary['subject_hepta']==hist['commit'] and installed['twice_exact']
            and installed['collection']['sha256']==boundary['collection_sha256']
            and installed['subject']==boundary['subject'] and installed['files']==672
            and installed['directories']==130 and installed['installer_terminal']
            and installed['identity']['catalog_sha256']==boundary['subject_catalog']==hist['catalog']['sha256']
            and boundary['helper_catalog']==actual['catalog']['sha256'] and boundary['helper_hepta']==first
            and boundary['original_cli_refusal']['refused_before_output'] and not installed['runtime_config_published']
            and not installed['production_activated'] and not boundary['production_activated']
            and not boundary['full_worker_lifecycle_qualified'] and
            all(boundary['controls'][k]['no_journal'] and boundary['controls'][k]['no_selection_directory']
                and boundary['controls'][k]['code']==1 for k in ('current-catalog','overlap'))
            and off['status']=='INITIALIZED_NOT_WORKER_QUALIFIED' and off['code']==0 and off['modules']==7
            and off['sequence']==1 and off['retained_lease'] is None and not off['process_launch_authorized']
            and not off['worker_dispatched'],'fresh private Worker identity and cross-version refusal')
    release=read('runtime-d458514-hiaset-components.json')
    coll=release['components']
    payload=release['current_payload']
    fresh,slow=coll['private_tmpfs'],coll['home_filesystem']
    require(fresh['compiler_source']==first and fresh['component_source']==hist['commit'] and
            not coll['unadapted_flat']['passed'] and not slow['passed'] and
            fresh['compiler']==slow['compiler']==release['compiler']['output'] and
            fresh['B3']==release['compiler']['B3']==p['B3'] and
            fresh['products']==slow['products'] and fresh['passed'] and fresh['observations']==753 and
            fresh['tests']==dict(errors=0,failures=0,skipped=0,run=17) and fresh['compilations']==13 and
            len(fresh['products'])==4 and all(v['complete_elf_comparison'] for v in fresh['products'].values())
            and not fresh['whole_release_qualified'],'current B3 and historical collection components')
    catalog=payload['materials']['HIA_AGENT_NATIVE_TOOL_CATALOG.json']
    admission=release['direct_source_tests']
    require(catalog['sha256']==actual['catalog']['sha256'] and payload['catalog_tools']==12 and
            all(v['source']==payload['materials'][k+'.hepta'] and v['code']==(2 if 'schema' in k else 0)
                for k,v in admission.items()) and len(admission)==5 and
            len(payload['materials'])==10 and payload['attestation']['source_attested'] and
            all(payload[k]['files']==10 and payload[k]['bytes']==3518426 and
                payload[k]['sha256']==payload['installation']['sha256']
                for k in ('installation','verification','attestation')) and
            payload['altered_inventory_rejected']==11 and payload['installed_bytes_unchanged']
            and payload['repacked_equal'] and not payload['production_activated'] and
            not payload['full_worker'],'private component payload')
    modular=read('runtime-d458514-current-g3.json')
    require(modular['hepta']==first and modular['compiler']==p['B3'] and modular['cold']==fresh['cold'] and
            modular['stages']==[13,16] and modular['baseline_calls']==124 and modular['generation_calls']==160 and
            not modular['target_execution'] and len(modular['prerequisites'])==2 and
            all(v['completed_native_calls']==10 for v in modular['prerequisites'].values()) and
            set(modular['consumers'])=={k for k,v in admission.items() if v['code']==2} and
            all(v['code']==0 and v['completed_native_calls']==10 and v['source']==admission[k]['source']
                and v['source_sha256']==v['source']['sha256'] and not v['target_image_executed']
                and not v['target_image_loaded'] for k,v in modular['consumers'].items()),
            'G3 recompile of the three directly refused schemas')
    candidates=root/'examples/hia_selfhost_emit_candidates'
    proof=read(candidates/'evidence.json')
    bounded=read(candidates/'proofs/evidence.json')
    require(bounded['script_sha256']==digest(candidates/'proofs/prove.py') and
            bounded['input_domains_satisfiable'] and bounded['all_branches_and_bounds_forced'] and
            bounded['capacity_partitions_cover_domain'] and bounded['trap_return_or_buffer_disagreement']=='unsat'
            and not bounded['compiler_or_machine_code_proved'] and
            set(bounded['variants'])==set(proof['variants'])=={'control','emit','state'} and
            all(r['partitions']['bounds']==73 and r['partitions']['returned']==48 and
                all(r[k]==proof['variants'][label][k] for k in ('source_sha256','core_sha256'))
                for label,r in bounded['variants'].items()),'bounded emitter helper proofs')
    times=read(candidates/'timing.json')
    require(proof['compiler_sha256']==p['B3']['sha256']==proof['variants']['control']['flat_sha256'] and
            not proof['candidate_cold_qualified'] and not proof['production_default_changed'] and
            all(digest(candidates/k)==v for k,v in proof['scripts'].items()) and
            times['pins_sha256']==digest(candidates/'output.sha256') and
            times['script_sha256']==digest(candidates/'time_builds.py') and
            len(times['samples_ns_child_cpu_wall'])==len(times['orders'])==18,'B3 alternatives')
    for label,changed,n,won in [('control',[],628108,0),('emit',[26,45],628179,9),
                                ('state',[26,38,39,45],628585,11)]:
        candidate=proof['variants'][label]
        require(candidate['changed_ordinals']==changed and candidate['flat_bytes']==n and
                candidate['functions']==126 and candidate['chain_result']==127 and
                candidate['candidate_fixed_point'] and candidate['rebuilds_B3'] and
                len(candidate['refusals'])==9 and candidate['vm']['checks']['bounds']==1335 and
                candidate['vm']['checks']['returned']==4005,'B3 alternative '+label)
        def total(sample,arm):
            return sum(row[1] for row in sample[arm].values())
        samples=times['samples_ns_child_cpu_wall']
        gains=[1-total(row,label)/total(row,'control') for row in samples]
        mix=times['summary']['wall']['full_mix'][label]
        require(sum(g>0 for g in gains)==mix['faster_rounds']==won and
                abs(median(gains)-mix['median_paired_saving_fraction'])<1e-12,'B3 timings '+label)
    ctrl=read('runtime-48532f5-cross-host.json')
    extra=read('runtime-48532f5-controls.json')
    image=read('runtime-48532f5-build.json')
    require(ctrl['build_sha256']==extra['build_sha256']==digest(here/'runtime-48532f5-build.json')
            and ctrl['receipt']==image and image['image_sha256']==extra['image_sha256']
            and image['runtime_commit']==extra['runtime']==rt['runtime']
            and image['source_clean_before_after'] and not image['activation']
            and ctrl['hepta']==extra['hepta']==first and ctrl['rust_cases_all_features']['passed']==216
            and ctrl['rust_cases_minimal']['passed']==216,'real controller source')
    for label,n in [('default',42),('m3-json-core',16)]:
        result=ctrl['summaries'][label]
        require(result['status']=='PASSED' and result['cross_host_identity_verified'] and
                result['workers']==result['replays']==sum(result['counts'].values())==n
                and result['controller_sessions']==2,label)
    start=ctrl['summaries']['default']
    require(start['responses']==dict(completed=41,rejected=1) and start['stale']=='E_HIA_GENERATION_STALE'
            and start['slot']==dict(generation='0',epoch='2') and result['object_bytes']==7496
            and not result['object_executed'],'actual paired results')
    require(set(extra['summaries'])=={'inflight','cancelled','timed_out','failed'} and
            all(r['terminal']==('succeeded' if k=='inflight' else k) and r['status']=='PASSED'
                and len(r['checks'])==6 and all(r['checks'].values()) for k,r in extra['summaries'].items()),
            'cross-host controls')
    suite=read('runtime-7c1ec65-verified.json')
    data=read('runtime-48532f5-scalar-leaf.json')
    leaf=data['summaries']['scalar-leaf']
    require(suite['runtime']=='7c1ec65e09a8a77b6af1792561be7046f13dbbc1' and
            suite['clean_before_after'] and len(suite['tests'])==22 and
            suite['passed']==sum(suite['tests'].values())==548 and
            suite['hepta']==data['hepta']==first and data['runtime']==rt['runtime'] and
            data['build_sha256']==ctrl['build_sha256'] and data['image_sha256']==image['image_sha256']
            and suite['source_pair']['catalog_sha256']==leaf['pins']['catalog_sha256']
            and leaf['cross_host_identity_verified'] and leaf['status']=='PASSED'
            and leaf['workers']==leaf['replays']==sum(leaf['counts'].values())==49
            and len(leaf['counts'])==12 and leaf['controller_sessions']==2 and
            leaf['responses']==dict(completed=48,rejected=1) and leaf['stale']==start['stale']
            and leaf['slot']==start['slot'] and leaf['outcome']=='unchanged' and
            not leaf['costs']['net_optimization_benefit_proved'] and
            [leaf['baseline_sha256'],leaf['candidate_sha256']]==refusal['rows'][0]['artifacts'],
            'paired controller leaf scene')
    require(set(leaf['trials'])=={'baseline','candidate'} and all(
            t['abi_probe_calls']==1024 and t['completed_cases']==256 and
            t['recorded_execution_queries']==5 and t['validation']=='smt_validated'
            and t['exact_live_executable_bytes_observed'] and t['full_rax_observed']
            and leaf['measurements'][name+'_value']=='13168' for name,t in leaf['trials'].items()),
            'cross-host leaf measurements')
    registry=read('runtime-48532f5-coverage.json')
    require(registry['current_declaration_count']==138 and registry['current_registered_route_count']==39
            and registry['current_unregistered_route_count']==99 and not registry['source_registration_complete']
            and 'hia_slot_status' in registry['current_tools_missing_from_registry'],'registry coverage')
    held=read('hia-m3-hold-c53a47f-attempt1.json')
    require(held['head']==retry['head'] and held['chain_status']=='HOLD' and held['steps']==1
            and held['wall_elapsed_ns']>held['limit_seconds']*10**9 and
            held['cold_status']=='COLD_SELFHOST_REPLAY_PASS','outer cold limit')
    devices = read('hia-platform-observation.json')
    other = read('hia-linux-aarch64-observation.json')
    apple = read('hia-ios-xcode-observation.json')
    require(devices['source_commit']==other['source_commit']==apple['source_commit']==first and
            digest(here/'hia-platform-observation.json')==other['same_source_platform_observation_sha256'],
            'platform observation')
    require(devices['object_count']==55 and len(devices['common_programs'])==11 and
            sum(v['logical_calls'] for v in devices['common_programs'])==868 and
            apple['test_count']==4 and not devices['ios_execution'], 'device coverage')
    require(len(other['scalar_programs'])==2 and all(r['all_expected_results'] and r['cases']==868 for r in
            [devices['linux_x86_64'],devices['apple']['stdout']['macos'],*other['scalar_programs']]),
            'scalar coverage')
    require(len(other['emulated_suites'])==2 and all(x['passed'] and x['case_count']==933
            and not x['physical_device_execution'] for x in other['emulated_suites']), 'emulation')
    sim=read('hia-ios-simulator-sdk-8eea349.json')
    require(sim['patched_tree']=='688a94c7b0b9ceb2aa74189c94ae1bbc0cf6baa3' and
            sim['cli_assembly_api_and_direct_emitter_byte_identical'] and
            not sim['device_execution'] and not sim['simulator_execution'] and
            not sim['application_signed_or_installed'] and sim['executables_launched']==0 and
            len(sim['fixtures'])==11 and len(sim['links'])==2 and
            {(r['platform'],r['wrong_platform_object']) for r in sim['links']}=={(2,7),(7,2)}
            and all(r['linked_functions_byte_identical']==11 and r['cross_platform_link_rejected']
                    and not r['code_signature'] for r in sim['links']), 'Apple SDK linkage')
    for program in devices['common_programs']:
        row=sim['fixtures'][program['name']]
        key='ios-arm64-scalar-object-hosted'
        require(program['source_sha256']==row['assembly_sha256'] and
                program['objects'][key]==row['ios_object_sha256']!=row['sim_object_sha256'] and
                program['text_sha256_by_backend'][key]==row['text_sha256'] and
                program['text_bytes_by_backend'][key]==row['bytes'], 'same mobile input and text')
    win=read('hia-windows-scalar.json')
    require(win['linked_functions_byte_identical']==win['linux_loaded_function_bytes_checked']==11
            and win['linux_ms_abi_calls_passed']==dict(gcc=868,clang=868) and win['fixture_cases']==868
            and win['pe32_plus_bytes']==60928 and not win['windows_execution'] and not win['public_backend']
            and not win['backend_refinement_proved'] and not win['self_hosted']
            and not win['emitter_used_external_assembler'] and win['mismatched_instruction_claim_rejected']
            and [(r['name'],r['core_sha256']) for r in win['cases']]==[
                (r['name'],r['core_sha256']) for r in devices['common_programs']],
            'Windows linkage and Linux ABI scope')
    for name,pin in win['selected_source_sha256'].items():
        folder=root if '/' in name else here.parent/'hia_scalar_windows'
        require(digest(folder/name)==pin,'Windows source '+name)
    selector=read('hia-device-selector-observation.json')
    require(selector['base_commit']=='eb32a42e35062f8bc9613a6fd85ef0c083b00c2d'
            and not any(selector['policy'].values()) and selector['replayed_objects']==77
            and selector['fixture_count']==11 and selector['cases_per_fixture_set']==868
            and len(selector['profiles'])==7 and selector['malformed_unknown_or_stale_cli_queries_refused']==12
            and selector['target_program_executions_this_check']==0
            and {r['name'] for r in selector['profiles'] if r['native_only_request']=='matched'}==
                 {'linux-x64','macos-arm64','android-arm64'}
            and all(digest(root/name)==pin for name,pin in selector['source_sha256'].items())
            and all(digest(here/name)==pin for name,pin in selector['observation_sha256'].items()),
            'device selector')
    mobile=here.parent/'hia_assembler_android'
    cross=read(mobile/'observation.json')
    arm,linux=cross['android'],cross['linux']
    require(arm['status']=='PASS' and arm['host_isa']=='AArch64' and arm['target_isa']=='x86-64'
            and not arm['app_installed'] and not arm['qualified_for_deployment']
            and all(arm[k]['api']==36 and arm[k]['cleanup_confirmed'] and arm[k]['pin_rechecked']
                    for k in ('compiler_session','standalone_session'))
            and arm['cases']==cross['qemu']['cases'] and len(arm['cases'])==14
            and [r['status'] for r in arm['cases']]==[0]*6+[64]+[2]*6+[3]
            and arm['stages']['hia-as-android']==dict(bytes=720896,sha256=linux['assembler_sha256'])
            and linux['sum_pairs']==65536 and linux['adjust_cases']==512 and linux['toggle_calls']==6
            and linux['identical_artifacts']==7 and cross['linux_assembler_sha256']==products['hia-as-native']
            and all(digest(mobile/k)==v for k,v in cross['new_experiment_files_sha256'].items()),
            'Android-hosted cross assembly')
    corpus=read(mobile/'cross-corpus.json')
    require(corpus['driver_sha256']==digest(mobile/'corpus.py') and
            corpus['arm_assembler_sha256']==linux['assembler_sha256'] and
            corpus['x86_assembler_sha256']==products['hia-as-native'] and
            corpus['tracked_hepta']==510 and corpus['json_separate']==56 and corpus['matched']==454 and
            corpus['status_counts']=={'0':425,'2':29} and not corpus['android_device_execution'] and
            not corpus['outputs_executed'] and corpus['arm_host']=='qemu-aarch64' and
            corpus['refused']==sorted([r['path'] for r in single['differences']]+
                                      [r['path'] for r in extension['added'] if r['output']['code']]),
            'ARM64 emulator vs Linux assembly corpus')
    bridge=read(mobile/'bridge.json')
    require(bridge['driver_sha256']==digest(mobile/'rebuild_x86.py') and
            bridge['arm_assembler_sha256']==linux['assembler_sha256'] and
            bridge['arm_executed_under_qemu'] and not bridge['new_device_execution'] and
            bridge['source_manifest_sha256']==build['inputs']['sha256'] and
            bridge['products_manifest_sha256']==build['products_sha256'] and
            bridge['products']==products and bridge['checked_products_per_stage']==11
            and bridge['all_stages_byte_identical'] and bridge['stages']==3
            and bridge['arm_compiler_calls']==6,'Android artifact to x86 assembler')
    output={r['name']:r['output_sha256'] for r in arm['cases'] if not r['status']}
    require(output['adjust']==after['object_sha256'] and output['compiler']==products['core']
            and output['frame']==products['frame'],'same emitted objects across hosts')
    multi=read(mobile/'multi-u8.json')
    multi_rows=multi['rows']
    require(multi['driver']==digest(mobile/'multi_u8.py') and multi['assembler']==products['hia-as-native']
            and multi['compared_device_copy'] and not multi['production_adopted']
            and not multi['checker']['producer_reemission_used'] and multi['calls']==170072
            and multi_rows[0]['subject']['object_sha256']==output['sum']
            and multi_rows[0]['source']==digest(mobile/'sum.hepta')
            and [r['live']['calls'] for r in multi_rows]==[131072,250,1250,6250,31250]
            and [r['subject']['u8_argument_count'] for r in multi_rows]==[2,3,4,5,6] and
            all(r['live']['before_after_equal'] and r['unary_refused'] and r['subtraction_refuted'] and
                r['subject']['artifact_layout']==multi['layout'] and
                [x['result'] for x in r['queries']]==['sat']+['unsat']*4 for r in multi_rows),
            'two to six input sealed validation')
    folds=here.parent/'hia_multi_leaf'
    summary=read(folds/'summary.json')
    require(summary==runpy.run_path(str(folds/'validate.py'))['summarize']() and summary['samples']==1920
            and summary['pairs']==480 and summary['measured_calls']==2013265920 and
            [sum(r['fold_vs'][mode]['paired_wins'] for group in summary['rows'].values() for r in group)
             for mode in ('ordinary','rust','cpp')]==[480,246,255],'direct register folds')
    agent_dir=command/'agent_bridge'
    rpc=read(agent_dir/'observation.json')
    session=rpc['session']
    edit=session['comparison']
    require(rpc['independent_processes']==2 and rpc['same_results'] and len(session['calls'])==18 and
            not rpc['runtime_catalog_modified'] and not rpc['generated_code_invoked'] and
            all(digest(agent_dir/name)==pin for name,pin in rpc['scripts'].items()) and
            session['tools']==['hia_asm_guide','hia_asm_build','hia_asm_compare'] and
            [r['result'] for r in session['calls']]==['available']+['verified']*5+[
                'unproved_change','E_HIA_OPCODE','E_HIA_ASSEMBLY','unproved_change',
                'stale_source','stale_source']+['protocol']*4+['changed_profile','explicit_v8_export'] and
            edit['candidate']['subject']==multi_rows[0]['subject'] and edit['candidate']['text_bytes']==173
            and edit['original']['text_bytes']==199 and edit['max_text_bytes']==192 and
            edit['decision']=='candidate' and edit['text_byte_delta']==-26 and
            not edit['adoption_authorized'] and not edit['performance_improvement_proved'],
            'local stdio assembly bridge')
    capacity=root/'examples/hia_selfhost_capacity'
    combined=read(capacity/'evidence.json')
    fused=combined['products']['hia-as']
    info=combined['source']['fused']
    ordinary=read(capacity/'corpus.json')
    extra=read(capacity/'delta.json')
    json_trial=read(capacity/'json.json')
    require(combined['cold_sha256']==latest['private_report_sha256'] and
            combined['B3_sha256']==p['B3']['sha256'] and combined['generations_equal'] and
            combined['driver_sha256']==digest(capacity/'verify.py') and
            combined['cases_sha256']==digest(capacity/'cases.py') and
            all(digest((root/'examples/hia_bootstrap' if k in ('selfhost.hepta','assembly_v2_frontend.hepta')
                        else capacity)/k)==pin for k,pin in combined['inputs'].items()) and
            not combined['release_default_changed'] and not combined['candidate_cold_qualified'] and
            combined['stock_fused_error']==2 and len(combined['shared_refusals'])==9 and
            [info[k] for k in ('functions','blocks','operations')]==[149,1949,9310] and
            [r['candidate_accepted'] for r in combined['boundary']]==[True,True,True,False]*3 and
            [r['stock_accepted'] for r in combined['boundary']]==[True,False,False,False]*3,
            'single-Core frontend and backend')
    require(fused==ordinary['fused_sha256']==extra['fused_sha256']==read(folds/'proof.json')['fused']
            and ordinary['stock_sha256']==extra['stock_sha256']==release['compiler']['output']['sha256'] and ordinary['tracked']==510
            and ordinary['head']==json_trial['head']==extra['parser_head']==latest['head'] and
            ordinary['counts']==dict(both_refused=26,identical=425,json_separate=56,newly_accepted=3)
            and json_trial['counts']==dict(core_verified=56,identical=16,outside_assembly_profile=14,refused=26)
            and len(extra['added'])==2 and all(r['driver_sha256']==digest(capacity/f) and
                not r['outputs_executed'] for r,f in ((ordinary,'corpus.py'),(extra,'delta.py'),
                                                        (json_trial,'check_json.py'))),
            'fused assembly and Core JSON controls')
    larger=read(capacity/'wide/observation.json')
    built=larger['outputs']
    require(larger['driver_sha256']==digest(capacity/'wide/check.py') and
            larger['replay_sha256']==digest(capacity/'wide/replay.sh') and
            [larger[k] for k in ('functions','blocks','operations')]==[150,1986,9432] and
            larger['matched']=={'HBR1.o':3,'HBR1.raw':3,'ordinary.o':59,'ordinary.raw':59} and
            built['first']==built['second']==built['third'] and built['recovered']==fused and
            built['B3.flat']==p['B3']['sha256'] and not larger['mcp_outputs_executed'] and
            not larger['candidate_cold_qualified'] and not larger['release_default_changed'],
            'single wide assembly route')
    adapted=capacity/'residual'
    cases=read(adapted/'audit.json')
    runs=read(adapted/'execution.json')
    require(cases['head']==latest['head'] and cases['compact_sha256']==fused and
            cases['compiler_sha256']==built['second'] and len(cases['rows'])==52 and
            len(cases['preserved_refusals'])==61 and cases['plans_sha256']==digest(adapted/'plans.json')
            and all(digest(adapted/k)==v for k,v in cases['drivers'].items()) and
            runs['driver_sha256']==digest(adapted/'exercise.py') and runs['audit_sha256']==digest(adapted/'audit.json')
            and cases['counts']==dict(assembly_accepted=1,assembly_refused=25,json_refused=26,
                explicit_HBR1=3,historical_sources=19,new_objects=29,new_sources=29,ordinary_flat=1,
                replayed_objects=24) and len(runs['trials'])==53 and
            runs['counts']==dict(historical_calls=34157,new_calls=1754,new_scalar_entries=51,
                new_traps=87,read_calls=15,scalar_calls=692,shared_calls=894,slot_calls=2,update_calls=151)
            and not runs['mcp_products_executed'] and not runs['release_default_changed'] and
            not cases['products_executed'] and not cases['release_default_changed'], 'residual plans')
    interactive=read(agent_dir/'fold-observation.json')
    require(interactive['independent_processes']==4 and not interactive['outputs_executed'] and
            interactive['evidence_sha256']==digest(folds/'proof.json') and
            all(digest(agent_dir/k)==v for k,v in interactive['scripts'].items()) and
            [r['assembler'] for r in interactive['pairs_observed_twice']]==[products['hia-as-native'],fused]
            and all(r['requests']==20 and r['tools']==session['tools']+['hia_asm_fold'] and
                    [c['outcome'] for c in r['fold_calls']]==['candidate','neither_fits','unproved_fold']*5+
                    ['candidate','stale_source','fold_arguments'] for r in interactive['pairs_observed_twice']),
            'explicit MCP register plans')
    a64=here.parent/'hia_a64_assembler'
    native_arm=read(a64/'observation.json')
    delta=native_arm['sensitivity']
    require(native_arm['status']=='PASS' and native_arm['tools']['android-assembler']==linux['assembler_sha256']
            and native_arm['tools']['linux-assembler']==products['hia-as-native'] and native_arm['b3']==p['B3']
            and native_arm['source_v2']['sha256']==digest(a64/'assembler.hepta') and
            all(digest(a64/name)==pin for name,pin in native_arm['sources'].items()) and
            native_arm['functions']==62 and len(native_arm['trials'])==52 and native_arm['arm_refusals']==10
            and native_arm['app_calls_per_isa']==10 and native_arm['generations']==[native_arm['initial']]*3
            and delta['restored']==native_arm['initial'] and
            len({d['sha256'] for d in (delta['first'],delta['second_and_third'],delta['restored'])})==3
            and not any(native_arm[k] for k in ('android_device_run','deployable','general_core_verification_on_arm',
                                                 'default_abi_changed')), 'private ARM64 fixed point')
    inventory_arm=read(a64/'corpus.json')
    require(inventory_arm['assembler_sha256']==native_arm['initial']['sha256']
            and inventory_arm['driver_sha256']==digest(a64/'corpus.py') and inventory_arm['tracked']==512
            and inventory_arm['assembly']==456 and inventory_arm['json_separate']==56 and
            inventory_arm['status_counts']==dict(arm_refused=2,identical=368,outside_profile=86)
            and inventory_arm['explicit_selfhost_exec']==dict(identical=57,outside_profile=28)
            and len(inventory_arm['rows'])==88 and inventory_arm['equal_elf_bytes']==70909952 and
            all(digest(root/r['path'])==r['source']['sha256'] for r in inventory_arm['rows']) and
            not inventory_arm['device_execution'] and not inventory_arm['outputs_executed'],
            'ARM64 private encoding corpus')
    usb=read(a64/'usb.json')
    require(usb['status']=='PASS' and usb['driver_sha256']==digest(a64/'usb_replay.py') and
            usb['same_previous_binding'] and usb['session_directories_removed'] and
            usb['qemu_receipt_sha256']==digest(a64/'observation.json') and
            usb['source_sha256']==native_arm['source_v2']['sha256'] and
            usb['toggle_source_sha256']==digest(a64/'toggle.hepta') and
            usb['seed_sha256']==native_arm['initial']['sha256'] and
            usb['generations_sha256']==[usb['seed_sha256']]*3 and len(usb['sessions'])==5 and
            all(r['cleanup_confirmed'] and r['pin_rechecked'] and r['api']==36 and
                r['abi']=='arm64-v8a' for r in usb['sessions']) and
            usb['same_toggle_as_qemu_and_x86'] and len(usb['calls'])==14 and
            all(r['status']==0 for r in usb['calls']) and
            usb['calls'][3]['output_sha256']==native_arm['arm_app']['sha256'] and
            not any(usb[k] for k in ('full_core_checked_on_device','production_backend_changed',
                                     'device_app_installed','deployment_qualified')), 'physical ARM64 self build')
    mixed=read(a64/'mixed-case.json')
    require(mixed['driver_sha256']==digest(a64/'mixed_case.py') and mixed['baseline_sha256']==digest(a64/'corpus.json')
            and mixed['original_assembler']==usb['seed_sha256']!=mixed['candidate_assembler']['sha256'] and
            mixed['assembly']==456 and mixed['identical']==370 and mixed['outside_profile']==86 and
            mixed['generations_matched']==3 and mixed['invalid_names_refused']==4 and
            mixed['identical_bytes']==71237632 and not mixed['device_execution'] and
            not mixed['corpus_products_executed'] and
            {r['path'] for r in mixed['restored_original_inputs']}==
            {r['path'] for r in inventory_arm['rows'] if r['status']=='arm_refused'},'ARM module names')
    real=read(a64/'selection-usb.json')
    simulated=read(a64/'selection-qemu.json')
    require(real['device_execution'] and real['transport_rechecked'] and real['directory_removed'] and
            not simulated['device_execution'] and real['events']==simulated['events'] and
            [r['status'] for r in real['events']]==[0,2,2,67,0,0,0,0,0,0,0,65,66,0,0,2,2] and
            real['prior_device_receipt_sha256']==digest(a64/'usb.json') and
            real['candidate_receipt_sha256']==digest(a64/'mixed-case.json') and
            real['candidate_sha256']==mixed['candidate_assembler']['sha256'] and
            real['stable_sha256']==usb['seed_sha256'] and
            all(r['driver_sha256']==digest(a64/'usb_slots.py') and r['script_sha256']==digest(a64/'slots.sh')
                and r['final_choice']=='A' and r['launches']==16 and not any(r[k] for k in
                ('network_disconnection_tested','app_installation','crash_durability_tested','device_reboot',
                 'package_signature','release_authority')) for r in (real,simulated)), 'ARM64 staged selection')
    archive=read(a64/'archive-observation.json')
    apple=read(a64/'apple-readiness.json')
    require(archive['driver_sha256']==digest(a64/'replay_archives.py') and
            archive['object_sha256']==output['sum'] and archive['identical_products'] and
            archive['linux_trial']=='65536/65536 byte pairs passed' and not archive['device_execution']
            and not apple['signature_created'] and not apple['device_execution'] and
            not apple['simulator_execution'] and not apple['new_installation_confirmed'],
            'archive reproduction and Apple observation scope')
    for mode,tool,ok in [('stable',usb['seed_sha256'],22),('mixed',real['candidate_sha256'],23)]:
        viewed=read(a64/('numbered-'+mode+'.json'))
        rows=viewed['rows']
        require(viewed['assembler_sha256']==tool and viewed['driver_sha256']==digest(a64/'numbered.py')
                and viewed['original_corpus_sha256']==digest(a64/'corpus.json')
                and len(rows)==viewed['original_profile_excluded']==86
                and {r['path'] for r in rows}=={r['path'] for r in inventory_arm['rows']
                                               if r['status']=='outside_profile'}
                and sum(r['status']=='numbered_identical' for r in rows)==ok
                and sum(r['status']=='unsupported' for r in rows)==63
                and viewed['counts']['numbered_identical']==ok and not viewed['products_executed']
                and not viewed['direct_source_acceptance'], 'reversible ARM64 view '+mode)
    body=read(a64/'toggle-proof.json')
    io=read(a64/'toggle-io.json')
    ce=body['counterexample']
    require(body['image_sha256']==io['image_sha256']==usb['calls'][3]['output_sha256'] and
            body['source_sha256']==digest(a64/'toggle.hepta') and body['assembler_sha256']==usb['seed_sha256'] and
            body['device_receipt_sha256']==digest(a64/'usb.json') and
            body['verifier_sha256']==io['function_checker_sha256']==digest(a64/'toggle_proof.py') and
            body['replay_sha256']==digest(a64/'replay_toggle.py') and len(body['checks'])==6 and
            all(r['assumptions']=='sat' and r['violation']=='unsat' for r in body['checks']) and
            body['length_interval']==[0,1048576] and body['stack_bytes']==32784 and
            body['decoded_reachable_body_words']==199 and len(body['negative_controls'])==10 and
            body['different_byte_offsets']==[8696] and ce['input_hex']=='00' and ce['observed']==33 and
            ce['expected']==32 and body['counterexample_reproduced'] and not body['full_program_proved']
            and not body['arbitrary_source_proved'], 'ARM64 toggle body and negative witness')
    require(io['model_sha256']==digest(a64/'toggle_io.py') and io['function_check']==body['status'] and
            io['reached_words']==106 and io['paths']==17 and io['retry_budget_per_phase']==8 and
            {k:len(v['paths']) for k,v in io['stages'].items()}==dict(argc=2,read=6,write=6,**{'return':3})
            and all(v['all_preconditions']=='sat' and v['uncovered']==v['violations']=='unsat'
                    for v in io['stages'].values()) and io['external_io_progress_assumed']
            and not io['actual_kernel_verified'] and not io['rollback_partial_writes'],
            'ARM64 toggle startup and syscall control')
    kit=here/'kit'
    entries=(kit/'SHA256SUMS').read_text().splitlines()
    require(len(entries)==12 and {line[66:]:line[:64] for line in entries}=={
            'README.md':digest(kit/'README.md'), 'replay.sh':digest(kit/'replay.sh'),
            'assembler.hepta':digest(a64/'assembler.hepta'), 'toggle.hepta':body['source_sha256'],
            'mixed.hepta':mixed['candidate_source']['sha256'], 'emit.hepta':digest(folds/'emit.hepta'),
            'fused.hepta':larger['inputs']['fused.hepta'], 'wide.hepta':built['wide.hepta'],
            'hia-as-arm64':usb['seed_sha256'], 'hia-mixed-arm64':real['candidate_sha256'],
            'hia-as-x86_64':fused, 'hia-wide-x86_64':built['third']}, 'selfhost development kit')
    phone = read('hia-android-physical-c075072.json')
    obs = phone['observation']
    require(phone['head']=='c075072bad3ac3f5d8034fe82f4987a2dbe0c660' and
            phone['source_tree']=='61d7f53ca49fe5ec27176ee6eb66f211fb6f5bfe' and
            phone['status']=='PASS' and phone['cleanup_status']=='CONFIRMED' and
            phone['device_cleanup_confirmed'] and phone['post_cleanup_device_path_absent'] and
            not phone['device']['emulator_detected'] and phone['device']['usb'] and
            phone['device']['api']==36 and phone['device']['abi']=='arm64-v8a', 'physical Android')
    require(obs['cases']==868 and obs['all_expected_results'] and obs['android_integer_abi_observed']
            and obs['actual_loaded_bytes_equal_before_after'] and obs['loaded_mapping_permissions_observed']
            and not phone['bionic_jni_or_app_delivery_qualified'], 'Android scope')
    backend = 'android-arm64-scalar-object-hosted'
    require(set(phone['programs'])=={x['name'] for x in devices['common_programs']}, 'Android inventory')
    for r in devices['common_programs']:
        item = phone['programs'][r['name']]
        require(item['core_sha256']==r['core_sha256'] and item['assembly_sha256']==r['source_sha256'] and
                item['cases_sha256']==r['cases_sha256'] and item['calls']==r['logical_calls'] and
                item['object_sha256']==r['objects'][backend] and
                item['text_sha256']==r['text_sha256_by_backend'][backend], 'Android program '+r['name'])
    mobile = root/'experiments/hia_scalar_android_runtime'
    jni = read(mobile/'result.json')
    require(jni['source_commit']==phone['head'] and jni['source_tree']==phone['source_tree'] and
            jni['calls']==3472 and jni['phases']==4 and jni['jni_invocations_of_scalar_cases']==1736 and
            jni['cases_per_phase']==868 and jni['programs']==11 and not jni['app_installed'] and
            not jni['app_lifecycle_tested'] and jni['observations']['cleanup_confirmed'] and
            jni['objects']=={k:v['object_sha256'] for k,v in phone['programs'].items()} and
            digest(mobile/'observed.stdout')==jni['oracle_sha256'], 'Android runtime evidence')
    arm=read('android/observed.json')
    cross=read('android/cross.json')
    require(arm['status']==cross['status']=='PASS' and arm['head']==cross['head']==retry['head']
            and arm['tree']==cross['tree']==retry['tree'] and arm['smoke_sha256']==digest(here/'android/smoke.py')
            and cross['driver_sha256']==digest(here/'android/cross.py')
            and cross['smoke_sha256']==digest(here/'android/observed.json') and
            cross['cold_sha256']==read('hia-m3-chain-c53a47f.json')['steps'][0]['sha256'],'Android identity')
    for obs,n in [(arm,16),(cross,51)]:
        dev=obs['device']
        require(dev['api']==36 and dev['abi']=='arm64-v8a' and dev['cleanup_confirmed'] and
                dev['pin_rechecked'] and sum(len(r['rows']) for r in dev['runs'])==n and
                all(r['status']==0 and r['loaded_before']==r['loaded_after'] for r in dev['runs']),
                'Android runs')
    require(len(arm['successors'])==3 and all(r['executable_sha256']==arm['initial_elf_sha256']
            and r['file_bytes']==327680 for r in arm['successors']) and not arm['compiler_build_executed']
            and arm['compiler_build']['executable_sha256']==cross['arm64_elf_sha256'] and
            cross['valid']==12 and cross['refused']==39 and cross['comparison_bytes']==628108
            and cross['x86_b3_sha256']==retry['base'][-1]['sha256']
            and cross['edited_sha256']==retry['modified'][0]['sha256']
            and all(cross[k] for k in ('b3_equal','edited_equal','object_text_equal','bytesum_equal',
                'restarted_equal')) and not cross['x86_outputs_executed'],'Android fixed point')
    pair = read('local-pair-d458514.json')['local_result']
    require(len(pair['tool_calls'])==12 and sum(pair['tool_calls'].values())==42
            and pair['bytes']==[17816,13720] and not pair['formal_endpoint_qualified'], 'local pair')
    require(read('scalar/leaf-proof.json')['head']==first and
            read('scalar/explicit-proof.json')['head']==second, 'timing source')
    subprocess.run([sys.executable,'-IB',str(here/'scalar/validate.py')],check=True)
    print('The retained projections agree within their stated scope.')

if __name__ == '__main__':
    main()
